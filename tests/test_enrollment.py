"""Enrollment integration with ephemeral identities, loopback TLS and in-memory ASGI calls."""

import hashlib
import json
import ssl
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest
from fastapi.testclient import TestClient

import updater
from server.app import create_app
from service import tls
from worker.transport import Server

LOCAL = "127.0.0.1"
OWNER = "http://127.0.0.1:48742"
CAPS = {"providers": ["local"], "version": updater.VERSION, "auto_update": True, "managed": True}


@pytest.fixture(autouse=True)
def isolated_home(tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))


@pytest.fixture
def hub(tmp_path):
    cert = tls.identity(tmp_path / "tls", LOCAL)
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(cert, cert.with_name("hub.key"))
    calls = []

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def handle(self):
            try:
                super().handle()
            except ConnectionResetError:
                # The pin probe closes TLS immediately without making a request.
                pass

        def do_POST(self):
            self.rfile.read(int(self.headers["Content-Length"]))
            calls.append(self.path)
            body = b'{"ok": true}'
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

    with ThreadingHTTPServer((LOCAL, 0), Handler) as server:
        server.socket = ctx.wrap_socket(server.socket, server_side=True)
        loop = threading.Thread(target=server.serve_forever, args=(0.025,), daemon=True)
        loop.start()
        try:
            yield cert, server.server_port, calls
        finally:
            server.shutdown()
            loop.join(timeout=2)


@pytest.fixture
def apps(tmp_path):
    state = tmp_path / "state"
    join = tls.join_info(LOCAL, 48743, tls.identity(tmp_path / "tls", LOCAL))
    with (
        TestClient(create_app(state, join=join), base_url=OWNER, headers={"x-bros": "1"}) as owner,
        TestClient(create_app(state, worker_only=True, lan=True), base_url=join["address"]) as lan,
    ):
        yield owner, lan, join


def test_join_instruction_contains_public_pin_and_no_pairing_secret(apps, tmp_path):
    owner, _, join = apps
    code = owner.post("/api/nodes/pair", json={}).json()
    state = owner.get("/api/state").json()
    assert state["join"] == join
    assert set(join) == {"mode", "command", "address"}
    assert join["mode"] == "lan"
    der = ssl.PEM_cert_to_DER_cert((tmp_path / "tls/hub.pem").read_text())
    pin = hashlib.sha256(der).hexdigest()
    command = join["command"]
    assert f"--server {join['address']}" in command
    assert f"--fingerprint {pin}" in command
    assert f"--branch v{updater.VERSION}" in command
    assert "https://github.com/yyf0202/Bros.git" in command
    for sensitive in (
        code["code"],
        code["pairing_id"],
        "PRIVATE KEY",
        "hub.key",
        str(tmp_path),
        "BEGIN CERTIFICATE",
        "--token",
        "--code ",
    ):
        assert sensitive not in command
    assert code["code"] not in json.dumps(state)
    with TestClient(create_app(tmp_path / "local"), base_url=OWNER, headers={"x-bros": "1"}) as default:
        assert default.get("/api/state").json()["join"] == {
            "mode": "loopback",
            "address": None,
            "command": None,
        }


def test_identity_is_reused_and_never_silently_replaced(tmp_path):
    root = tmp_path / "private"
    cert = tls.identity(root, LOCAL)
    key = root / "hub.key"
    original = cert.read_bytes()
    key_stamp = key.stat().st_mtime_ns
    assert key.stat().st_mode & 0o077 == 0
    assert tls.identity(root, LOCAL) == cert
    assert key.stat().st_mtime_ns == key_stamp
    assert cert.read_bytes() == original
    with pytest.raises(ValueError):
        tls.identity(root, "127.0.0.2")
    key.chmod(0o644)
    with pytest.raises(ValueError):
        tls.identity(root, LOCAL)
    key.unlink()
    with pytest.raises(ValueError):
        tls.identity(root, LOCAL)
    assert not key.exists()
    assert cert.read_bytes() == original


def test_bad_pin_leaves_no_trust_and_valid_pin_permits_only_local_tls(tmp_path, hub):
    cert, port, calls = hub
    url = f"https://{LOCAL}:{port}"
    pin = tls.fingerprint(cert.read_text())
    wrong = ("1" if pin[0] != "1" else "2") + pin[1:]
    dest = tmp_path / "worker" / "ca.pem"
    with pytest.raises(ValueError):
        tls.trust(url, wrong, dest)
    assert not dest.exists()
    tls.trust(url, pin, dest)
    assert dest.stat().st_mode & 0o077 == 0
    assert tls.fingerprint(dest.read_text()) == pin
    with pytest.raises(ValueError):
        tls.trust(url, wrong, dest)
    assert tls.fingerprint(dest.read_text()) == pin
    assert calls == []  # Only TLS handshakes, never an HTTP request with a secret.
    assert Server(url, ca_file=dest).call("check", {}) == {"ok": True}
    assert calls == ["/api/worker/check"]


def test_trust_does_not_overwrite_other_hub(tmp_path, hub):
    cert, port, calls = hub
    dest = tls.identity(tmp_path / "different", LOCAL)
    original = dest.read_bytes()
    with pytest.raises(ValueError):
        tls.trust(f"https://{LOCAL}:{port}", tls.fingerprint(cert.read_text()), dest)
    assert dest.read_bytes() == original
    assert not calls


@pytest.mark.parametrize(
    "host", ["8.8.8.8", "0.0.0.0", "169.254.1.2", "224.0.0.1", "172.32.1.1", "::1", "public.invalid"]
)
def test_public_and_non_lan_addresses_refused_before_io(tmp_path, monkeypatch, host):
    monkeypatch.setattr(
        ssl, "get_server_certificate", lambda *a, **kw: pytest.fail("unexpected network")
    )
    with pytest.raises(ValueError):
        tls.identity(tmp_path / "tls", host)
    with pytest.raises(ValueError):
        tls.join_info(host, 48743, tmp_path / "missing.pem")
    with pytest.raises(ValueError):
        tls.trust(f"https://{host}:48743", "a" * 64, tmp_path / "ca.pem")
    assert not (tmp_path / "ca.pem").exists()


def test_invalid_transports_and_pins_do_not_probe(tmp_path, monkeypatch):
    monkeypatch.setattr(
        ssl, "get_server_certificate", lambda *a, **kw: pytest.fail("unexpected network")
    )
    for url, pin in ((f"http://{LOCAL}", "1" * 64), (f"https://{LOCAL}", "invalid")):
        with pytest.raises(ValueError):
            tls.trust(url, pin, tmp_path / "ca.pem")
    for port in (0, 65536):
        with pytest.raises(ValueError):
            tls.join_info(LOCAL, port, tmp_path / "missing.pem")
    for host in ("10.1.1.1", "172.16.1.1", "172.31.1.1", "192.168.1.1", LOCAL):
        assert tls.local_address(host) == host


def test_lan_ingress_is_worker_post_only_and_rejects_browser_origin(apps):
    owner, lan, join = apps
    for path in ("/", "/app.js", "/api/state", "/api/worker/check", "/api/worker/pair"):
        assert lan.get(path, headers={"x-bros": "1"}).status_code == 404
    for path in ("/api/releases/notify", "/api/nodes/pair", "/api/threads", "/api/bots"):
        assert lan.post(path, json={}, headers={"x-bros": "1"}).status_code == 404
    ticket = owner.post("/api/nodes/pair", json={}).json()
    body = {**CAPS, "code": ticket["code"], "name": "test"}
    for origin in (join["address"], OWNER, "null"):
        assert lan.post("/api/worker/pair", json=body, headers={"origin": origin}).status_code == 404
    assert (
        lan.post("/api/worker/pair", json=body, headers={"sec-fetch-site": "cross-site"}).status_code
        == 403
    )
    node = lan.post("/api/worker/pair", json=body).json()
    assert "node_id" in node
    assert lan.post("/api/worker/pair", json=body).status_code == 401
    assert lan.post("/api/worker/check", json={}).status_code == 401
    assert owner.get("/api/state", headers={"host": "outside.invalid"}).status_code == 403


def test_existing_pair_check_does_not_heartbeat_claim_jobs_or_reactivate_node(apps):
    owner, lan, _ = apps
    ticket = owner.post("/api/nodes/pair", json={}).json()
    pair = lan.post("/api/worker/pair", json={**CAPS, "code": ticket["code"], "name": "unit"}).json()
    nid = pair["node_id"]
    headers = {"authorization": "Bearer " + pair["token"]}
    state = owner.get("/api/state").json()
    node = state["nodes"][0]
    assert node["pairing_id"] == ticket["pairing_id"]
    assert node["managed"] is True and node["auto_update"] is True
    assert "credential" not in node
    for secret in (ticket["code"], pair["token"]):
        assert secret not in json.dumps(state)
    tid = owner.post("/api/threads", json={"bot_id": "he", "title": "pending"}).json()["id"]
    job = owner.post(
        f"/api/threads/{tid}/send",
        json={
            "request_id": "check-does-not-claim",
            "node_id": nid,
            "bot_id": "he",
            "provider": "local",
            "text": "hello",
        },
    ).json()["id"]
    with owner.app.state.store.tx() as c:
        c.execute("UPDATE nodes SET last_seen=1,online=0 WHERE id=?", (nid,))
    before = owner.get("/api/state").json()
    assert lan.post("/api/worker/check", json={}, headers=headers).json() == {"ok": True, "node_id": nid}
    after = owner.get("/api/state").json()
    assert after["revision"] == before["revision"]
    assert after["nodes"][0]["last_seen"] == 1 and not after["nodes"][0]["online"]
    assert after["runs"][0]["status"] == "queued"
    reply = lan.post(
        "/api/worker/poll", json={**CAPS, "auto_update": False, "managed": False}, headers=headers
    )
    assert reply.json()["job"]["run_id"] == job
    node = owner.get("/api/state").json()["nodes"][0]
    assert node["managed"] is False and node["auto_update"] is False
    assert node["online"] and node["last_seen"] > 1
    assert owner.post(f"/api/nodes/{nid}/revoke", json={}).status_code == 200
    assert lan.post("/api/worker/check", json={}, headers=headers).status_code == 401
