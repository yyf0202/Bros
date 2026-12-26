"""Offline release integration, using isolated SQLite, ephemeral keys and ASGI requests."""

import asyncio
import contextlib
import io
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Event
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import updater
from scripts.release import build
from server.app import create_app
from worker import runtime

OLD, NEW = "0.1.0", "0.3.0"
NOTIFY = "/api/releases/notify"


class ReleaseFlowTests(unittest.TestCase):
    def setUp(self):
        base = Path(self.enterContext(TemporaryDirectory())).resolve()
        self.source, self.server, self.worker = base / "src", base / "server", base / "worker-cache"
        self.output, self.pem = base / "out", base / "key.pem"
        self.source.mkdir()
        key = Ed25519PrivateKey.generate()
        self.pem.write_bytes(
            key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        self.pem.chmod(0o600)
        (self.source / "release.pub").write_bytes(
            key.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            )
        )
        for name in ("worker/__init__.py", "worker/__main__.py", "updater.py"):
            path = self.source / name
            path.parent.mkdir(exist_ok=True)
            path.write_text("# synthetic module\n")
        (self.source / "client").mkdir()
        self.enterContext(patch.object(updater, "ROOT", self.source))
        self.enterContext(patch.object(updater, "VERSION", OLD))
        self.enterContext(patch.object(runtime, "VERSION", OLD))
        self.enterContext(patch.object(updater, "_worker_base", return_value=self.worker))
        self.restart = self.enterContext(patch.object(updater.os, "execv"))
        self.enterContext(
            patch.object(
                updater.urllib.request,
                "build_opener",
                side_effect=AssertionError("No network in release tests"),
            )
        )
        self.assets = {}
        self.older = self.package("0.2.0")
        self.info = self.package(NEW)
        self.assets[updater.LATEST] = updater.canonical(self.info)
        self.download = self.enterContext(
            patch.object(updater, "_download", side_effect=lambda url, limit: self.assets[url])
        )
        self.app = create_app(self.server, updates=True)

    def package(self, version):
        (self.source / "VERSION").write_text(version + "\n")
        for name in ("index.html", "app.js", "app.css"):
            (self.source / "client" / name).write_text(name + " " + version)
        with patch.object(updater, "VERSION", version):
            info = build(self.pem, self.output)
        self.assets[info["url"]] = (self.output / f"bros-{version}.zip").read_bytes()
        return info

    def request(self, path, data=None, *, auth=None, status=200):
        # ASGITransport deliberately leaves the periodic watcher off for deterministic tests.
        async def call():
            transport = httpx.ASGITransport(app=self.app)
            async with httpx.AsyncClient(transport=transport, base_url="http://127.0.0.1") as client:
                headers = {"x-bros": "1"}
                if auth:
                    headers = {"Authorization": "Bearer " + auth}
                if data is None:
                    return await client.get(path, headers=headers)
                return await client.post(path, json=data, headers=headers)

        response = asyncio.run(call())
        self.assertEqual(response.status_code, status, path)
        return response

    def pair(self):
        code = self.request("/api/nodes/pair", {}).json()["code"]
        receipt = self.request(
            "/api/worker/pair",
            {"name": "synthetic", "code": code, "version": OLD, "providers": ["local"]},
        ).json()
        self.token = receipt["token"]
        return receipt["node_id"]

    def rpc(self, route, body):
        return self.request("/api/worker/" + route, body, auth=self.token).json()

    def poll(self, version=OLD):
        return self.rpc("poll", {"version": version, "providers": ["local"]})

    def idle_worker(self, enabled=True):
        return runtime.Worker(
            SimpleNamespace(call=self.rpc),
            SimpleNamespace(pending=lambda: None),
            SimpleNamespace(paths={"local": None}),
            Event(),
            auto_update=enabled,
        )

    def test_notify_activates_client_and_reloads_it_offline(self):
        before = self.request("/api/state").json()
        self.assertEqual(before["version"], OLD)
        self.request(NOTIFY, self.info)
        after = self.request("/api/state").json()
        self.assertGreater(after["revision"], before["revision"])
        self.assertEqual((after["version"], after["server_version"]), (NEW, OLD))
        for path, name in [("/", "index.html"), ("/app.js", "app.js"), ("/app.css", "app.css")]:
            self.assertEqual(self.request(path).text, name + " " + NEW)
        for path in ("/release.pub", "/.manifest.json", "/.bundle.zip", "/updater.py"):
            self.request(path, status=404)
        self.app = create_app(self.server, updates=True)
        self.assertEqual(self.request("/").text, "index.html " + NEW)
        self.download.assert_called_once_with(self.info["url"], self.info["size"])

    def test_job_first_then_idle_worker_installs_independently(self):
        node = self.pair()
        self.request(NOTIFY, self.info)
        bot = self.request("/api/state").json()["bots"][0]["id"]
        tid = self.request("/api/threads", {"title": "test", "bot_id": bot}).json()["id"]
        self.request(
            f"/api/threads/{tid}/send",
            {
                "request_id": "release-order",
                "node_id": node,
                "bot_id": bot,
                "provider": "local",
                "text": "synthetic",
            },
        )
        response = self.poll()
        self.assertNotIn("update", response)
        job = response["job"]
        self.assertEqual(self.poll(), {"job": None})  # A duplicate poll must still see a busy node.
        self.rpc(
            "finish",
            {
                "run_id": job["run_id"],
                "lease": job["lease"],
                "status": "succeeded",
                "output": "synthetic",
            },
        )
        self.assertEqual(self.poll(), {"job": None, "update": self.info})
        self.assertNotIn("update", self.poll(NEW))
        self.assertNotIn("update", self.poll("0.4.0"))
        self.idle_worker(False).poll()
        self.restart.assert_not_called()
        self.assertFalse(self.worker.exists())
        self.idle_worker().poll()
        self.restart.assert_called_once()
        self.assertIn(str(self.worker / NEW), self.restart.call_args.args[1])
        self.assertEqual(updater.latest_installed(self.worker), self.worker / NEW)
        self.assertEqual(self.download.call_count, 2)

    def test_invalid_signature_and_replays_never_replace_active_release(self):
        self.pair()
        invalid = self.info | {"signature": "A" * 88}
        self.request(NOTIFY, invalid, status=400)
        self.download.assert_not_called()
        self.assertNotIn("update", self.poll())
        self.request(NOTIFY, self.info)
        revision = self.request("/api/state").json()["revision"]
        for candidate in (self.older, self.info):
            self.request(NOTIFY, candidate)
        self.assertEqual(self.request("/api/state").json()["revision"], revision)
        self.assertEqual(self.poll()["update"], self.info)
        self.assertEqual(self.download.call_count, 1)
        with contextlib.redirect_stdout(io.StringIO()):
            self.idle_worker().idle_update(invalid)
        self.restart.assert_not_called()
        self.assertFalse(self.worker.exists())

    def test_failed_asset_download_preserves_previous_client_and_notice(self):
        self.pair()
        self.request(NOTIFY, self.older)
        self.assets[self.info["url"]] = b"not the signed asset"
        with self.assertLogs("uvicorn.error", level="WARNING"):
            self.request(NOTIFY, self.info)
        self.assertEqual(self.request("/").text, "index.html 0.2.0")
        self.assertEqual(self.poll()["update"], self.older)
        self.assertFalse((self.server / "releases" / NEW).exists())
        with contextlib.redirect_stdout(io.StringIO()):
            self.idle_worker().idle_update(self.info)
        self.assertFalse((self.worker / NEW).exists())
        self.restart.assert_not_called()

    def test_worker_ingress_hides_ui_and_rejects_bad_poll_versions(self):
        self.pair()
        self.app = create_app(self.server, updates=True, worker_only=True)
        self.request(NOTIFY, self.info)
        self.assertEqual(self.poll()["update"], self.info)
        self.request("/", status=404)
        self.request("/api/state", status=404)
        self.request(
            "/api/worker/poll",
            {"providers": ["local"], "version": "00.1.0"},
            auth=self.token,
            status=422,
        )
        self.request("/api/worker/poll", {"providers": ["local"], "version": OLD}, status=401)

    def test_separate_owner_process_follows_ingress_via_verified_cache(self):
        owner = self.app
        self.app = create_app(self.server, worker_only=True, updates=True)
        self.request(NOTIFY, self.info)
        self.app = owner
        self.app.state.releases.refresh()
        self.assertEqual(self.request("/").text, "index.html " + NEW)
        current = self.request("/api/state").json()["revision"]
        self.app.state.releases.refresh()
        self.assertEqual(self.request("/api/state").json()["revision"], current)
        self.download.assert_called_once_with(self.info["url"], self.info["size"])

    def test_same_version_server_announces_release_to_older_workers_without_fetching(self):
        self.pair()
        current = self.package(OLD)
        self.request(NOTIFY, current)
        self.assertEqual(self.poll("0.0.9")["update"], current)
        self.assertNotIn("update", self.poll(OLD))
        self.download.assert_not_called()

    def test_disabled_channel_and_periodic_check(self):
        self.app = create_app(self.server, updates=False)
        self.request(NOTIFY, self.info, status=409)
        self.app.state.releases.check()
        self.download.assert_not_called()
        self.app = create_app(self.server, updates=True)
        self.app.state.releases.check()
        self.assertEqual(self.download.call_args_list[0].args, (updater.LATEST, updater.MAX_MANIFEST))
        self.assertEqual(self.request("/").text, "index.html " + NEW)


if __name__ == "__main__":
    unittest.main()
