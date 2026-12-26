"""Subscription routing against ephemeral databases and simulated workers only."""

import json
import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from test_server import URL, detail, finish, pair, poll, post, send, sql, state, thread

from server import store
from server.app import create_app

AUTO = {"node_id": "auto"}


@pytest.fixture
def api(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    with TestClient(create_app(tmp_path), base_url=URL, headers={"x-bros": "1"}) as client:
        yield client


def quota(api, node, provider, *amounts, reset=None):
    post(api, f"nodes/{node['node_id']}/quota")
    key = poll(api, node, [provider])["quota_ticket"]
    windows = [dict(label=f"window {i}", remaining=v, reset=reset) for i, v in enumerate(amounts)]
    report = dict(ticket=key, at=1, providers={provider: windows})
    post(api, "worker/quota", report, node=node)


def test_new_code_correlates_only_one_node_and_round_trips_flags(api):
    a, b = post(api, "nodes/pair"), post(api, "nodes/pair")
    assert a["pairing_id"] != b["pairing_id"]
    body = dict(name="same name", providers=["codex"], auto_update=False, managed=True)
    post(api, "worker/pair", dict(body, code=a["pairing_id"]), status=401)
    for code in (b, a):
        node = post(api, "worker/pair", dict(body, code=code["code"]))
    post(api, "worker/pair", dict(body, code=a["code"]), status=401)
    data = state(api)
    assert [n["pairing_id"] for n in data["nodes"]] == [b["pairing_id"], a["pairing_id"]]
    assert all(n["auto_update"] is False and n["managed"] is True for n in data["nodes"])
    assert a["code"] not in str(data) and b["code"] not in str(data)
    post(api, "worker/poll", dict(providers=["codex"], auto_update=True, managed=False), node=node)
    item = state(api)["nodes"][-1]
    assert item["auto_update"] is True and item["managed"] is False
    assert item["pairing_id"] == a["pairing_id"]
    poll(api, node, ["codex"])
    item = state(api)["nodes"][-1]
    assert item["auto_update"] is item["managed"] is None


def test_migrate_legacy_nodes_codes_and_fixed_request_digest(tmp_path):
    path = tmp_path / "bros.sqlite3"
    conn = sqlite3.connect(path)
    try:
        conn.executescript("""
            CREATE TABLE nodes(id TEXT PRIMARY KEY, name TEXT, credential TEXT UNIQUE, providers TEXT,
              last_seen REAL, online INTEGER, revoked INTEGER DEFAULT 0, version TEXT);
            CREATE TABLE codes(digest TEXT PRIMARY KEY,expires_at REAL);
            """)
        conn.execute(
            "INSERT INTO nodes VALUES(?,?,?,?,?,1,0,'0.1.0')",
            ("old", "legacy", store.digest("old-token"), '["codex"]', time.time()),
        )
        conn.execute(
            "INSERT INTO codes VALUES(?,?)", (store.digest("old-pairing-code"), time.time() + 300)
        )
        conn.commit()
    finally:
        conn.close()
    with TestClient(create_app(tmp_path), base_url=URL, headers={"x-bros": "1"}) as client:
        post(client, "worker/pair", dict(name="migrated", code="old-pairing-code", providers=["kimi"]))
        assert all(
            n["pairing_id"] is n["auto_update"] is n["managed"] is None for n in state(client)["nodes"]
        )
        tid = thread(client)
        payload = dict(
            request_id="prior",
            bot_id="he",
            node_id="old",
            provider="codex",
            model="",
            text="Q",
            use_memory=False,
            reviewer_id=None,
            allow_paid=False,
        )
        rid = post(client, f"threads/{tid}/send", payload)["id"]
        expected = store.digest(tid + "\n" + json.dumps(payload, separators=(",", ":")))
        with client.app.state.store.tx() as c:
            assert store.get(c, "runs", rid)["request_digest"] == expected
    with TestClient(create_app(tmp_path), base_url=URL, headers={"x-bros": "1"}) as client:
        assert post(client, f"threads/{tid}/send", payload)["id"] == rid
        assert poll(client, {"token": "old-token"}, ["codex"])["job"]["run_id"] == rid


@pytest.mark.parametrize("provider", ["agy", "kimi", "codex"])
def test_stale_preview_rolls_back_and_retry_never_reroutes(api, provider):
    a, b = pair(api, [provider]), pair(api, [provider])
    route = state(api)["routing"]
    assert set(route) == {"codex", "agy", "kimi"}
    assert route[provider]["node_id"] == a["node_id"] and "额度未知" in route[provider]["reason"]
    tid = thread(api)
    params = dict(provider=provider, request_id="same", reviewer_id="lan")
    send(api, AUTO, tid, status=409, preview_node_id=b["node_id"], **params)
    assert not detail(api, tid)["messages"] and not state(api)["runs"]
    rid = send(api, AUTO, tid, preview_node_id=a["node_id"], **params)
    assert state(api)["routing"][provider]["node_id"] == b["node_id"]
    assert send(api, AUTO, tid, preview_node_id=b["node_id"], **params) == rid
    assert send(api, AUTO, tid, **params) == rid
    send(api, AUTO, tid, status=409, text="different", **params)
    notes = [e["note"] for e in detail(api, tid)["events"] if e["kind"] == "routed"]
    assert len(notes) == 1 and "Test node" in notes[0] and route[provider]["reason"] in notes[0]
    assert a["node_id"][-6:] in notes[0]
    assert poll(api, b, [provider])["job"] is None
    first = poll(api, a, [provider])["job"]
    assert first["run_id"] == rid and first["provider"] == provider and first["model"] == ""
    finish(api, a, first)
    finish(api, a, first)
    assert poll(api, b, [provider])["job"] is None
    review = poll(api, a, [provider])["job"]
    assert review["provider"] == provider and review["model"] == ""
    assert len(state(api)["runs"]) == 2
    post(api, f"runs/{review['run_id']}/cancel")
    finish(api, a, review)
    assert poll(api, b, [provider])["job"] is None
    assert {r["status"] for r in state(api)["runs"]} == {"cancelled", "succeeded"}


def test_auto_never_falls_back_and_fixed_model_is_preserved(api):
    fixed = pair(api, ["local", "api", "gemini", "agy"])
    tid = thread(api)
    for provider in ("local", "api", "gemini"):
        send(api, AUTO, tid, provider=provider, allow_paid=True, status=422)
    send(api, AUTO, tid, provider="agy", model="custom", status=422)
    send(api, AUTO, tid, provider="codex", status=409)
    assert not detail(api, tid)["messages"]
    send(api, fixed, tid, provider="agy", model="custom")
    job = poll(api, fixed, ["agy"])["job"]
    assert (job["provider"], job["model"]) == ("agy", "custom")
    assert "routed" not in [e["kind"] for e in detail(api, tid)["events"]]


def test_no_dispatch_if_unavailable_and_no_failover_after_commit(api):
    a, b, c = pair(api), pair(api), pair(api)
    sql(api, "UPDATE nodes SET last_seen=0")
    poll(api, b)
    post(api, f"nodes/{b['node_id']}/revoke")
    poll(api, c, ["agy"])
    assert state(api)["routing"]["codex"]["node_id"] is None
    tid = thread(api)
    send(api, AUTO, tid, provider="codex", status=409)
    poll(api, a)
    send(api, AUTO, tid, provider="codex")
    assert poll(api, c)["job"] is None
    assert poll(api, a, ["agy"])["job"] is None
    assert state(api)["runs"][0]["error"] == "provider_unavailable"
    assert poll(api, c)["job"] is None


def test_load_counts_all_channels_and_minimum_window_breaks_ties(api):
    a, b, c = pair(api), pair(api), pair(api)
    quota(api, b, "codex", 90, 20)
    quota(api, c, "codex", 40, 60)
    choice = state(api)["routing"]["codex"]
    assert choice["node_id"] == c["node_id"] and "40%" in choice["reason"]
    poll(api, c)
    rid = send(api, c, thread(api), provider="local")
    assert state(api)["routing"]["codex"]["node_id"] == b["node_id"]
    job = poll(api, c)["job"]
    post(api, f"runs/{rid}/cancel")
    send(api, AUTO, thread(api), provider="codex")
    assert state(api)["routing"]["codex"]["node_id"] == a["node_id"]
    send(api, AUTO, thread(api), provider="codex")
    assert state(api)["routing"]["codex"]["node_id"] == c["node_id"]
    assert "1" in state(api)["routing"]["codex"]["reason"]
    finish(api, c, job)
    assert "空闲" in state(api)["routing"]["codex"]["reason"]


def test_parallel_auto_sends_recalculate_under_write_lock(api):
    a, b = pair(api), pair(api)
    tids = [thread(api), thread(api)]
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda tid: send(api, AUTO, tid, provider="codex"), tids))
    assert {r["node_id"] for r in state(api)["runs"]} == {a["node_id"], b["node_id"]}


@pytest.mark.parametrize("provider", ["agy", "codex"])
def test_exhaustion_survives_refresh_until_the_actual_reset(api, provider):
    node = pair(api, [provider])
    quota(api, node, provider, None, 95, 0, reset=time.time() + 300)
    choice = state(api)["routing"][provider]
    assert choice["node_id"] is None and "已用尽" in choice["reason"]
    send(api, AUTO, thread(api), provider=provider, status=409)
    sql(api, "UPDATE node_quota SET requested=requested-20")
    post(api, f"nodes/{node['node_id']}/quota")
    data = state(api)
    assert data["nodes"][0]["quota_pending"] and data["routing"][provider]["node_id"] is None
    with api.app.state.store.tx() as c:
        snapshot = json.loads(c.execute("SELECT snapshot FROM node_quota").fetchone()[0])
        snapshot["providers"][provider][-1]["reset"] = 1
        c.execute("UPDATE node_quota SET snapshot=?", (json.dumps(snapshot),))
    data = api.get("/api/state", params={"since": data["revision"]}).json()
    assert data["routing"][provider]["node_id"] == node["node_id"]
    assert "额度未知" in data["routing"][provider]["reason"]


def test_stale_quota_is_unknown_not_exhausted(api):
    node = pair(api)
    quota(api, node, "codex", 0)
    sql(api, "UPDATE node_quota SET requested=0")
    choice = state(api)["routing"]["codex"]
    assert choice["node_id"] == node["node_id"] and "额度未知" in choice["reason"]


def test_quota_arrives_while_queued_does_not_retarget_or_override_manual_choice(api):
    selected, other = pair(api), pair(api)
    post(api, f"nodes/{selected['node_id']}/quota")
    key = poll(api, selected)["quota_ticket"]
    rid = send(api, AUTO, thread(api), provider="codex", preview_node_id=selected["node_id"])
    report = dict(ticket=key, at=1, providers={"codex": [dict(label="primary", remaining=0)]})
    post(api, "worker/quota", report, node=selected)
    assert state(api)["routing"]["codex"]["node_id"] == other["node_id"]
    assert poll(api, selected)["job"] is None
    assert poll(api, other)["job"] is None
    run = state(api)["runs"][0]
    assert run["id"] == rid and run["status"] == "failed" and run["error"] == "rate_limit"
    manual = send(api, selected, thread(api), provider="codex")
    assert poll(api, selected)["job"]["run_id"] == manual
    assert (
        post(api, "worker/poll", dict(providers=["codex"], managed=True), node=selected)["job"] is None
    )
    assert state(api)["nodes"][0]["managed"] is True
