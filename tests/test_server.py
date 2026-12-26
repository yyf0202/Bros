"""In-process HTTP tests. Workers are simulated and only temp SQLite state is used."""

from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from server.app import create_app

URL = "http://127.0.0.1:48742"
CAPS = ["local", "codex"]


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    with TestClient(create_app(tmp_path), base_url=URL, headers={"x-bros": "1"}) as api:
        yield api


def post(api, path, data=None, *, node=None, status=200):
    headers = {"Authorization": "Bearer " + node["token"]} if node else {}
    res = api.post("/api/" + path, json=data, headers=headers)
    assert res.status_code == status, res.text
    return res.json()


def pair(api, providers=CAPS):
    body = dict(name="Test node", providers=providers, code=post(api, "nodes/pair")["code"])
    return post(api, "worker/pair", body)


def thread(api, pid=None, bot="he"):
    return post(api, "threads", dict(title="test", bot_id=bot, project_id=pid))["id"]


def send(api, node, tid, *, status=200, **extra):
    body = dict(
        text="question", node_id=node["node_id"], bot_id="he", provider="local", request_id=uuid4().hex
    )
    return post(api, f"threads/{tid}/send", body | extra, status=status).get("id")


def poll(api, node, providers=CAPS, status=200):
    return post(api, "worker/poll", {"providers": providers}, node=node, status=status)


def ticket(job):
    return {k: job[k] for k in ("run_id", "lease")}


def finish(api, node, job, output="answer", *, status=200, kind="succeeded", error=""):
    body = dict(**ticket(job), status=kind, output=output, error=error)
    return post(api, "worker/finish", body, node=node, status=status)


def beat(api, node, job, stage="started", status=200):
    return post(api, "worker/beat", dict(**ticket(job), stage=stage), node=node, status=status)


def state(api):
    return api.get("/api/state").json()


def detail(api, tid):
    return api.get(f"/api/threads/{tid}").json()


def sql(api, query):
    with api.app.state.store.tx() as c:
        c.execute(query)


def test_owner_boundary(client):
    for headers in (
        {"x-bros": ""},
        {"host": "relay.invalid"},
        {"origin": "http://localhost:9999"},
        {"sec-fetch-site": "cross-site"},
    ):
        assert client.get("/api/state", headers=headers).status_code == 403
    res = client.get("/api/state", headers={"origin": URL})
    assert res.status_code == 200
    assert res.headers["cache-control"] == "no-store"
    assert res.headers["x-frame-options"] == "DENY"
    assert client.get("/api/state", params={"since": res.json()["revision"]}).json()["unchanged"]
    assert client.post("/api/nodes/pair", content=b"bad").status_code == 415
    assert client.post("/api/nodes/pair", content=b"x" * 1048577).status_code == 413
    assert "secret" not in str(post(client, "worker/pair", {"invalid": "secret"}, status=422))
    post(client, "worker/poll", {"providers": CAPS}, status=401)


def test_worker_only(client, tmp_path):
    with TestClient(create_app(tmp_path, worker_only=True), base_url="https://relay.invalid") as remote:
        for path in ("/", "/app.js", "/api/state", "/api/threads/other"):
            assert remote.get(path, headers={"x-bros": "1"}).status_code == 404
        post(remote, "nodes/pair", status=404)
        code = post(client, "nodes/pair")["code"]
        node = post(remote, "worker/pair", dict(code=code, name="remote", providers=CAPS))
        rid = send(client, node, thread(client))
        assert poll(remote, node)["job"]["run_id"] == rid


def test_pair_once_expiry_and_revocation(client):
    body = dict(code=post(client, "nodes/pair")["code"], name="first", providers=CAPS)
    sql(client, "UPDATE codes SET expires_at=0")
    post(client, "worker/pair", body, status=401)
    body["code"] = post(client, "nodes/pair")["code"]
    with client.app.state.store.tx() as c:
        assert c.execute("SELECT digest FROM codes").fetchone()[0] != body["code"]
    node = post(client, "worker/pair", body)
    post(client, "worker/pair", body, status=401)
    with client.app.state.store.tx() as c:
        assert c.execute("SELECT credential FROM nodes").fetchone()[0] != node["token"]
    running = send(client, node, thread(client))
    job = poll(client, node)["job"]
    queued = send(client, node, thread(client))
    post(client, f"nodes/{node['node_id']}/revoke")
    poll(client, node, status=401)
    beat(client, node, job, status=401)
    finish(client, node, job, status=401)
    data = state(client)
    assert data["nodes"][0]["revoked"] and not data["nodes"][0]["online"]
    assert {r["id"]: r["status"] for r in data["runs"]} == {running: "uncertain", queued: "cancelled"}
    for secret in (node["token"], body["code"], job["lease"], "credential", "request_digest"):
        assert secret not in str(data)


def test_claim_and_receipt_isolation(client):
    node, other = pair(client), pair(client)
    tid = thread(client)
    rid = send(client, node, tid)
    assert poll(client, other)["job"] is None
    with ThreadPoolExecutor(max_workers=2) as pool:
        jobs = [r["job"] for r in pool.map(lambda _: poll(client, node), range(2))]
    assert jobs.count(None) == 1
    job = next(j for j in jobs if j)
    assert job["run_id"] == rid
    for attacker, claim in ((other, job), (node, dict(job, lease="other"))):
        beat(client, attacker, claim, status=409)
        finish(client, attacker, claim, status=409)
    for stage in ("started", "running", "running", "started", "responding"):
        assert not beat(client, node, job, stage)["cancel"]
    assert [e["kind"] for e in detail(client, tid)["events"]].count("started") == 1
    finish(client, node, job)
    assert beat(client, node, job)["cancel"]


def test_send_and_review_exactly_once(client):
    node, tid = pair(client), thread(client)
    kwargs = dict(request_id="stable", reviewer_id="lan")
    rid = send(client, node, tid, **kwargs)
    assert send(client, node, tid, **kwargs) == rid
    send(client, node, tid, text="conflict", status=409, **kwargs)
    send(client, node, tid, status=409)
    job = poll(client, node)["job"]
    for _ in range(2):
        finish(client, node, job, "first answer")
    finish(client, node, job, "altered answer", status=409)
    child = poll(client, node)["job"]
    assert "[待复核答复]\nfirst answer" in child["prompt"]
    for _ in range(2):
        finish(client, node, child, "review")
    assert send(client, node, tid, **kwargs) == rid
    assert poll(client, node)["job"] is None
    runs = state(client)["runs"]
    assert len(runs) == 2
    review = next(r for r in runs if r["kind"] == "review")
    assert review["parent_id"] == rid and review["bot_id"] == "lan"
    assert [m["text"] for m in detail(client, tid)["messages"]] == ["question", "first answer", "review"]


@pytest.mark.parametrize("cancel", [True, False])
def test_expired_lease_and_late_receipt(client, tmp_path, cancel):
    node, tid = pair(client), thread(client)
    rid = send(client, node, tid, reviewer_id="lan")
    job = poll(client, node)["job"]
    sql(client, "UPDATE runs SET deadline=0")
    with TestClient(create_app(tmp_path), base_url=URL, headers={"x-bros": "1"}) as restarted:
        assert poll(restarted, node)["job"] is None
        run = state(restarted)["runs"][0]
        assert run["status"] == "uncertain" and run["error"] == "lease_expired"
        assert beat(restarted, node, job)["cancel"]
        if cancel:
            post(restarted, f"runs/{rid}/cancel")
        for _ in range(2):
            finish(restarted, node, job)
        assert poll(restarted, node)["job"] is None
    assert [r["status"] for r in state(client)["runs"]] == ["cancelled" if cancel else "succeeded"]
    assert len(detail(client, tid)["messages"]) == (1 if cancel else 2)


def test_cancel_queued_and_running(client):
    node, tid = pair(client), thread(client)
    for running in (False, True):
        rid = send(client, node, tid, reviewer_id="lan")
        if running:
            job = poll(client, node)["job"]
        for _ in range(2):
            post(client, f"runs/{rid}/cancel")
        if running:
            assert state(client)["runs"][0]["status"] == "cancelling"
            assert beat(client, node, job)["cancel"]
            finish(client, node, job, "racing answer")
        assert poll(client, node)["job"] is None
    assert [r["status"] for r in state(client)["runs"]] == ["cancelled"] * 2
    assert all(m["role"] == "user" for m in detail(client, tid)["messages"])


def test_queue_expiry_provider_loss_and_paid_opt_in(client):
    node = pair(client, CAPS + ["api"])
    tid = thread(client)
    send(client, node, tid, provider="api", status=403)
    send(client, node, tid, provider="api", allow_paid=True)
    assert poll(client, node)["job"] is None
    assert state(client)["runs"][0]["error"] == "provider_unavailable"
    send(client, node, tid)
    sql(client, "UPDATE runs SET created_at=0 WHERE status='queued'")
    assert poll(client, node)["job"] is None
    assert {r["error"] for r in state(client)["runs"]} == {"queue_expired", "provider_unavailable"}
    sql(client, "UPDATE nodes SET last_seen=0")
    assert not state(client)["nodes"][0]["online"]
    send(client, node, tid, status=409)
    poll(client, node)
    assert state(client)["nodes"][0]["online"]


def test_project_permissions(client):
    node = pair(client)
    pid = post(client, "projects", dict(name="A", team=["he", "lan"]))["id"]
    tid = thread(client, pid)
    post(client, "threads", dict(title="invalid", bot_id="zhou", project_id=pid), status=403)
    send(client, node, tid, bot_id="zhou", status=403)
    send(client, node, tid, reviewer_id="zhou", status=403)
    send(client, node, tid, reviewer_id="he", status=422)
    post(
        client,
        "memories",
        dict(scope="project_bot", bot_id="zhou", project_id=pid, text="invalid"),
        status=403,
    )
    post(client, "memories", dict(scope="global", project_id=pid, text="invalid"), status=422)
    rid = send(client, node, tid, reviewer_id="lan")
    for member in ("he", "lan"):
        post(client, f"projects/{pid}", {"team": [member]}, status=409)
    post(client, f"runs/{rid}/cancel")
    post(client, f"projects/{pid}", {"team": ["lan"]})
    send(client, node, tid, status=403)
    assert state(client)["threads"][0]["bot_id"] == "lan"


def test_memory_scope_review_and_forget_before_claim(client):
    node = pair(client)
    a, b = [post(client, "projects", dict(name=name, team=["he", "lan"]))["id"] for name in "AB"]
    ids = {}
    for tag, scope, pid, bid in [
        ("M_ALL", "global", None, None),
        ("M_BOT", "bot", None, "he"),
        ("M_PRIVATE", "private", None, "he"),
        ("M_A", "project", a, None),
        ("M_B", "project", b, None),
        ("M_ONLY", "project_bot", a, "he"),
        ("M_REVIEW", "project_bot", a, "lan"),
    ]:
        body = dict(text=f"<{tag}>", scope=scope, project_id=pid, bot_id=bid)
        ids[tag] = post(client, "memories", body)["id"]

    def check(*expected):
        job = poll(client, node)["job"]
        assert {tag for tag in ids if f"<{tag}>" in job["prompt"]} == set(expected)
        finish(client, node, job)
        return job["prompt"]

    send(client, node, thread(client))
    check()
    send(client, node, thread(client), use_memory=True)
    check("M_ALL", "M_BOT", "M_PRIVATE")
    tid = thread(client, a)
    send(client, node, tid, use_memory=True, text="old question")
    check("M_ALL", "M_BOT", "M_A", "M_ONLY")
    send(client, node, tid, use_memory=True, reviewer_id="lan")
    assert "old question" in check("M_ALL", "M_BOT", "M_A", "M_ONLY")
    assert "old question" not in check("M_ALL", "M_A", "M_REVIEW")
    send(client, node, thread(client, b), use_memory=True)
    post(client, f"memories/{ids['M_BOT']}/forget")
    check("M_ALL", "M_B")
    assert ids["M_BOT"] not in {m["id"] for m in state(client)["memories"]}


def test_failure_redaction(client):
    node, tid = pair(client), thread(client)
    send(client, node, tid, reviewer_id="lan")
    job = poll(client, node)["job"]
    finish(client, node, job, "raw-secret-output", kind="failed", error="raw-secret-stderr")
    data = state(client)
    assert data["runs"][0]["error"] == "provider_error"
    assert "raw-secret" not in str((data, detail(client, tid)))
    assert poll(client, node)["job"] is None


def test_quota_single_use_and_unknown(client):
    node, other = pair(client), pair(client)
    path = f"nodes/{node['node_id']}/quota"
    send(client, node, thread(client))
    post(client, path)
    post(client, path, status=429)
    busy = poll(client, node)
    assert "quota_ticket" not in busy and "quota_ticket" not in poll(client, node)
    finish(client, node, busy["job"])
    assert "quota_ticket" not in poll(client, other)
    key = poll(client, node)["quota_ticket"]
    assert "quota_ticket" not in poll(client, node)
    assert key not in str(state(client))
    windows = [dict(label="unknown", remaining=None), dict(label="empty", remaining=0)]
    report = dict(ticket=key, at=1, providers={"codex": windows})
    post(client, "worker/quota", report, node=other, status=409)
    post(client, "worker/quota", dict(report, providers={"agy": windows}), node=node, status=409)
    post(
        client,
        "worker/quota",
        dict(report, providers={"codex": [dict(label="bad", remaining=101)]}),
        node=node,
        status=422,
    )
    post(client, "worker/quota", report, node=node)
    post(client, "worker/quota", report, node=node, status=409)
    post(client, path, status=429)
    item = next(n for n in state(client)["nodes"] if n["id"] == node["node_id"])
    assert not item["quota_pending"] and key not in str(item)
    snap = item["quota"]
    assert snap["at"] > 1
    assert [w["remaining"] for w in snap["providers"]["codex"]] == [None, 0]
    assert snap["providers"]["codex"][0]["reset"] is None
    sql(client, "UPDATE node_quota SET requested=0")
    assert all(n["quota"] is None for n in state(client)["nodes"])


def test_quota_expired_ticket_and_unsupported(client):
    node = pair(client, ["local"])
    path = f"nodes/{node['node_id']}/quota"
    post(client, path, status=409)
    poll(client, node)
    post(client, path)
    key = poll(client, node)["quota_ticket"]
    sql(client, "UPDATE node_quota SET requested=0")
    report = dict(ticket=key, at=1, providers={"codex": []})
    post(client, "worker/quota", report, node=node, status=409)
    assert not state(client)["nodes"][0]["quota_pending"]
