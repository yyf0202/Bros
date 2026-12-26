"""Offline tests using ephemeral keys, fake workers and synthetic release responses."""

import base64
import hashlib
import io
import json
import stat
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

import updater as u
from scripts import release


class UpdaterTests(unittest.TestCase):
    def setUp(self):
        self.tmp = TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.home = Path(self.tmp.name)
        self.src, self.base = self.home / "source", self.home / "versions"
        self.dist, self.pem = self.home / "output", self.home / "test-key"
        self.key = Ed25519PrivateKey.generate()
        self.pem.write_bytes(
            self.key.private_bytes(
                serialization.Encoding.PEM,
                serialization.PrivateFormat.PKCS8,
                serialization.NoEncryption(),
            )
        )
        self.pem.chmod(0o600)
        self.files = {
            "VERSION": b"0.2.0\n",
            "release.pub": self.key.public_key().public_bytes(
                serialization.Encoding.PEM, serialization.PublicFormat.SubjectPublicKeyInfo
            ),
            "updater.py": b"VERSION='0.2.0'\n",
            "client/index.html": b"<title>Synthetic</title>",
            "client/app.js": b"console.log('synthetic');",
            "worker/__init__.py": b"",
            "worker/__main__.py": (
                b"import os,sys,json\nprint(json.dumps([os.getcwd(),__file__,sys.argv[1:]]))\n"
            ),
        }
        for name, data in self.files.items():
            path = self.src / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)
        for name in (
            "server/db.py",
            "worker/.env",
            "worker/state.json",
            "client/.secret.js",
            "worker/__pycache__/module.pyc",
        ):
            path = self.src / name
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(b"not in bundle")
        self.enterContext(patch.object(u, "ROOT", self.src))
        self.enterContext(patch.object(u, "VERSION", "0.2.0"))
        self.enterContext(
            patch.object(
                u.urllib.request, "build_opener", side_effect=AssertionError("network disallowed")
            )
        )
        self.info = release.build(self.pem, self.dist)
        self.blob = (self.dist / "bros-0.2.0.zip").read_bytes()
        self.download = self.enterContext(patch.object(u, "_download", return_value=self.blob))
        self.enterContext(patch.object(u, "_worker_base", return_value=self.base))

    def test_production_payload_and_private_key_filter(self):
        root = Path(__file__).resolve().parents[1]
        with zipfile.ZipFile(io.BytesIO(release.bundle(root))) as archive:
            self.assertTrue({"LICENSE", "client/app.js", "worker/runtime.py"} <= set(archive.namelist()))
            self.assertFalse(any(name.startswith("server/") for name in archive.namelist()))
        (self.src / "client" / "leak.js").write_bytes(self.pem.read_bytes())
        with self.assertRaisesRegex(ValueError, "private key"):
            release.bundle(self.src)

    def sign(self, **updates):
        info = self.info | updates
        info.pop("signature")
        info["signature"] = base64.b64encode(self.key.sign(u.canonical(info))).decode()
        return info

    def bad_bundle(self, extra=None, replace=None):
        content = self.files | (replace or {})
        out = io.BytesIO()
        with zipfile.ZipFile(out, "w") as archive:
            for name, data in content.items():
                if data is not None:
                    archive.writestr(name, data)
            if extra is not None:
                archive.writestr(extra, b"bad")
        body = out.getvalue()
        self.download.return_value = body
        return self.sign(sha256=hashlib.sha256(body).hexdigest(), size=len(body))

    def test_packaging_and_latest(self):
        with zipfile.ZipFile(io.BytesIO(self.blob)) as z:
            self.assertEqual(set(z.namelist()), set(self.files))
        self.assertEqual(release.build(self.pem, self.dist), self.info)
        self.download.return_value = (self.dist / "manifest.json").read_bytes()
        self.assertEqual(u.latest(), self.info)
        self.download.assert_called_once_with(u.LATEST, u.MAX_MANIFEST)
        self.assertFalse(u.maybe_update_worker(self.info))
        self.download.return_value = b'{"api":1,' + self.download.return_value[1:]
        with self.assertRaises(ValueError):
            u.latest()

    def test_reject_signed_wrong_repo_api_and_unsigned_tampering(self):
        for invalid in [
            self.info | {"size": self.info["size"] + 1},
            self.info | {"signature": "A" * 88},
            self.info | {"extra": "not signed"},
            self.sign(url="https://github.com.evil.invalid/yyf0202/Bros"),
            self.sign(url=self.info["url"] + "?mirror=1"),
            self.sign(url="file:///tmp/synthetic"),
            self.sign(api=2),
            self.sign(api=True),
            self.sign(size=True),
            self.sign(version="0.3.0-beta"),
            self.sign(version="0.1.9", url=u.asset_url("0.1.9")),
        ]:
            with self.assertRaises(ValueError):
                u.install(invalid, self.base)
        self.download.assert_not_called()

    def test_redirects(self):
        u._check_redirect(u.RELEASES + "/download/v0.2.0/manifest.json")
        u._check_redirect(
            "https://release-assets.githubusercontent.com/github-production-release-asset/12/a-b?sig=synthetic"
        )
        for url in [
            "http://github.com/yyf0202/Bros/releases/download/v0.2.0/manifest.json",
            "https://github.com/other/repo/releases/download/v0.2.0/manifest.json",
            "https://release-assets.githubusercontent.com.evil.invalid/x",
            "https://attacker@release-assets.githubusercontent.com/github-production-release-asset/1/a",
            "https://objects.githubusercontent.com/github-production-release-asset/1/../bad",
        ]:
            with self.assertRaises(ValueError):
                u._check_redirect(url)

    def test_reject_tampered_stream_size_and_digest(self):
        for blob in [self.blob[:-3], self.blob + b"1", bytes([self.blob[0] ^ 1]) + self.blob[1:]]:
            self.download.return_value = blob
            with self.assertRaises(ValueError):
                u.install(self.info, self.base)
            self.assertEqual(list(self.base.iterdir()), [])

    def test_reject_even_signed_path_escapes_and_invalid_modules(self):
        link = zipfile.ZipInfo("client/redirect.js")
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        for entry in (
            "../outside",
            "/outside",
            "client/../../outside",
            "client/a\\b.js",
            "worker/tool.py:stream",
            "client/APP.js",
            "client/CON.js",
            "server/main.py",
            link,
        ):
            with self.assertRaises(ValueError):
                u.install(self.bad_bundle(entry), self.base)
        for replace in (
            {"VERSION": b"0.3.0"},
            {"release.pub": b"not trusted"},
            {"worker/__main__.py": None},
            {"worker/foo.py": b"def broken("},
        ):
            with self.assertRaises(ValueError):
                u.install(self.bad_bundle(replace=replace), self.base)
        self.assertEqual(list(self.base.iterdir()), [])
        self.assertFalse((self.home / "outside").exists())

    def test_offline_reuse_tamper_and_downgrade(self):
        with patch.object(u, "VERSION", "0.1.0"):
            root = u.install(self.info, self.base)
            self.assertEqual(u.install(self.info, self.base), root)
            self.assertEqual(u.latest_installed(self.base), root)
            self.download.assert_called_once_with(self.info["url"], len(self.blob))
            with self.assertRaises(ValueError):
                u.install(self.sign(version="0.1.9", url=u.asset_url("0.1.9")), self.base)
            (root / "worker/extra.py").write_text("print(123)")
            with self.assertRaises(ValueError):
                u.resume_worker()
            (root / "worker/extra.py").unlink()
            (root / "client/index.html").write_text("modified")
            with self.assertRaises(ValueError):
                u.latest_installed(self.base)
            self.assertEqual(self.download.call_count, 1)

    def test_reject_linked_base_version_and_module(self):
        self.base.symlink_to(self.src, target_is_directory=True)
        with self.assertRaises(ValueError):
            u.install(self.info, self.base)
        self.base.unlink()
        self.base.mkdir()
        version = self.base / self.info["version"]
        version.symlink_to(self.src, target_is_directory=True)
        with self.assertRaises(ValueError):
            u.install(self.info, self.base)
        version.unlink()
        module = u.install(self.info, self.base) / "worker/__main__.py"
        module.unlink()
        module.symlink_to(self.src / "worker/__main__.py")
        with self.assertRaises(ValueError):
            u.latest_installed(self.base)

    def test_exec_preserves_cwd_and_args_but_consumes_pair_once(self):
        args = ["--state", "relative path/fake.json", "--pair-stdin"]
        with (
            patch.object(u, "VERSION", "0.1.0"),
            patch.object(sys, "argv", ["worker", *args]),
            patch.object(u.os, "execv") as restart,
        ):
            u.maybe_update_worker(self.info)
            online = restart.call_args.args[1]
            u.resume_worker()
            offline = restart.call_args.args[1]
            self.assertEqual(restart.call_count, 2)
        for command, expected in [(online, args[:-1]), (offline, args)]:
            run = subprocess.run(
                command,
                cwd=self.home,
                check=True,
                stdin=subprocess.DEVNULL,
                capture_output=True,
                timeout=5,
            )
            cwd, file, actual = json.loads(run.stdout)
            self.assertEqual(Path(cwd).resolve(), self.home.resolve())
            self.assertEqual(Path(file).resolve(), (self.base / "0.2.0/worker/__main__.py").resolve())
            self.assertEqual(actual, expected)

    def test_reject_signer_inside_repo(self):
        unsafe = self.src / "fake.pem"
        unsafe.write_bytes(self.pem.read_bytes())
        unsafe.chmod(0o600)
        with self.assertRaises(ValueError):
            release.build(unsafe, self.dist)


if __name__ == "__main__":
    unittest.main()
