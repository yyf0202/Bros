"""Signed, immutable Bros client/worker bundles. The server never replaces itself."""

import base64
import binascii
import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import stat
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
import zipfile
import zlib
from pathlib import Path

from cryptography.exceptions import InvalidSignature, UnsupportedAlgorithm
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ROOT = Path(__file__).resolve().parent
VERSION = (ROOT / "VERSION").read_text("ascii").strip()
API = 1
REPO = "yyf0202/Bros"
RELEASES = f"https://github.com/{REPO}/releases"
LATEST = RELEASES + "/latest/download/manifest.json"
MAX_ZIP = 32 * 1024 * 1024
MAX_TOTAL = 64 * 1024 * 1024
MAX_FILE = 16 * 1024 * 1024
MAX_MANIFEST = 8192
VERSION_RE = re.compile(r"(?:0|[1-9][0-9]{0,8})(?:\.(?:0|[1-9][0-9]{0,8})){2}")
REQUIRED = {
    "VERSION",
    "updater.py",
    "release.pub",
    "client/index.html",
    "worker/__init__.py",
    "worker/__main__.py",
}
CLIENT_EXT = {
    ".css",
    ".js",
    ".mjs",
    ".html",
    ".svg",
    ".png",
    ".jpg",
    ".jpeg",
    ".webp",
    ".woff2",
    ".ico",
    ".webmanifest",
}
CACHED_FILES = {".manifest.json", ".bundle.zip"}


def version_key(version):
    if type(version) is not str or not VERSION_RE.fullmatch(version):
        raise ValueError("Expected a stable x.y.z release")
    return tuple(map(int, version.split(".")))


def asset_url(version):
    version_key(version)
    return f"{RELEASES}/download/v{version}/bros-{version}.zip"


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("ascii")


def _no_duplicates(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("Duplicate manifest field")
    return result


def _file(path, limit):
    st = path.lstat()
    if not stat.S_ISREG(st.st_mode) or st.st_size > limit or st.st_nlink != 1:
        raise ValueError("Unexpected release file")
    with path.open("rb") as stream:
        data = stream.read(limit + 1)
    if len(data) > limit:
        raise ValueError("Oversized release file")
    return data


def verify_update(update):
    """Accept only the six fields of the signed v1 manifest, including the pinned URL."""
    if type(update) is not dict or set(update) != {
        "version",
        "url",
        "api",
        "size",
        "sha256",
        "signature",
    }:
        raise ValueError("Invalid release manifest")
    info = update.copy()
    version = info["version"]
    if version_key(version) < version_key(VERSION):
        raise ValueError("Release downgrade refused")
    if type(info["api"]) is not int or info["api"] != API:
        raise ValueError("Incompatible release API")
    if info["url"] != asset_url(version) or type(info["url"]) is not str:
        raise ValueError("Unexpected release URL")
    if type(info["size"]) is not int or not 0 < info["size"] <= MAX_ZIP:
        raise ValueError("Invalid bundle size")
    if type(info["sha256"]) is not str or not re.fullmatch("[a-f0-9]{64}", info["sha256"]):
        raise ValueError("Invalid bundle digest")
    signature = info.pop("signature")
    if type(signature) is not str or len(signature) != 88:
        raise ValueError("Invalid signature encoding")
    try:
        key = serialization.load_pem_public_key(_file(ROOT / "release.pub", 4096))
        if not isinstance(key, Ed25519PublicKey):
            raise ValueError
        raw = base64.b64decode(signature, validate=True)
        if base64.b64encode(raw).decode("ascii") != signature:
            raise ValueError
        key.verify(raw, canonical(info))
    except (OSError, InvalidSignature, UnsupportedAlgorithm, ValueError, binascii.Error):
        raise ValueError("Release signature verification failed") from None
    return {**info, "signature": signature}


def _check_redirect(url):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme == "https" and not parsed.fragment:
        if parsed.netloc == "github.com" and not parsed.query:
            prefix = f"/{REPO}/releases/download/v"
            if parsed.path.startswith(prefix) and parsed.path.endswith("/manifest.json"):
                version_key(parsed.path[len(prefix) : -len("/manifest.json")])
                return
        if parsed.netloc in {"release-assets.githubusercontent.com", "objects.githubusercontent.com"}:
            if re.fullmatch(r"/github-production-release-asset/[0-9]+/[a-zA-Z0-9_-]+", parsed.path):
                return
    raise ValueError("Untrusted GitHub redirect")


class _GitHubRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        _check_redirect(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def _download(url, limit):
    if url != LATEST:
        match = re.fullmatch(re.escape(RELEASES) + r"/download/v([0-9.]+)/bros-\1\.zip", url)
        if not match or url != asset_url(match[1]):
            raise ValueError("Untrusted release source")
    request = urllib.request.Request(
        url, headers={"User-Agent": "Bros-Updater/1", "Accept-Encoding": "identity"}
    )
    deadline = time.monotonic() + 90
    try:
        with urllib.request.build_opener(_GitHubRedirect()).open(request, timeout=15) as response:
            if response.status != 200 or int(response.headers.get("Content-Length", 0)) > limit:
                raise ValueError("Invalid release response")
            blob = bytearray()
            while time.monotonic() < deadline:
                chunk = response.read1(min(65536, limit + 1 - len(blob)))
                if not chunk:
                    return bytes(blob)
                blob.extend(chunk)
                if len(blob) > limit:
                    raise ValueError("Release exceeds size limit")
    except (OSError, urllib.error.URLError):
        raise ValueError("GitHub release download failed") from None
    raise ValueError("Release download timed out")


def _manifest(blob):
    if len(blob) > MAX_MANIFEST:
        raise ValueError("Oversized manifest")
    try:
        update = json.loads(blob.decode("utf-8"), object_pairs_hook=_no_duplicates)
    except (ValueError, RecursionError):
        raise ValueError("Invalid manifest JSON") from None
    return verify_update(update)


def latest():
    """Return the verified latest stable release, including when already up to date."""
    return _manifest(_download(LATEST, MAX_MANIFEST))


def allowed_path(name):
    if name in {"VERSION", "updater.py", "release.pub", "LICENSE"}:
        return True
    parts = name.split("/")
    if len(name) > 230 or len(parts) < 2 or parts[0] not in {"worker", "client"}:
        return False
    for part in parts:
        if (
            not re.fullmatch(r"[a-zA-Z0-9_][a-zA-Z0-9_.-]{0,99}", part)
            or part.endswith(".")
            or part in {"__pycache__", "node_modules"}
            or re.fullmatch(r"(?i)(?:con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\..*)?", part)
        ):
            return False
    return Path(parts[-1]).suffix in ({".py"} if parts[0] == "worker" else CLIENT_EXT)


def _check_zip(info, blob, root, *, extract):
    if len(blob) != info["size"] or hashlib.sha256(blob).hexdigest() != info["sha256"]:
        raise ValueError("Release size or digest mismatch")
    public_pem = _file(ROOT / "release.pub", 4096)
    try:
        with zipfile.ZipFile(io.BytesIO(blob)) as archive:
            entries = archive.infolist()
            if len(entries) > 2048 or sum(e.file_size for e in entries) > MAX_TOTAL:
                raise ValueError("Release expands beyond limit")
            names = {e.filename for e in entries}
            if not REQUIRED <= names or len({n.casefold() for n in names}) != len(entries):
                raise ValueError("Missing or duplicate release files")
            for e in entries:
                kind = stat.S_IFMT(e.external_attr >> 16)
                if (
                    not allowed_path(e.filename)
                    or e.orig_filename != e.filename
                    or kind not in (0, stat.S_IFREG)
                    or e.external_attr & 16
                    or e.flag_bits & 1
                    or e.file_size > MAX_FILE
                    or e.compress_type not in (zipfile.ZIP_STORED, zipfile.ZIP_DEFLATED)
                ):
                    raise ValueError("Unsafe ZIP entry")
            if not extract:
                _check_tree(root, names)
            for e in entries:
                content = archive.read(e)
                if len(content) != e.file_size:
                    raise ValueError("Truncated ZIP entry")
                if e.filename == "VERSION" and content.decode("ascii").strip() != info["version"]:
                    raise ValueError("Release version mismatch")
                if e.filename == "release.pub" and content != public_pem:
                    raise ValueError("Bundle cannot change the pinned public key")
                if e.filename.endswith(".py"):
                    compile(content, e.filename, "exec", dont_inherit=True)
                target = root / e.filename
                if extract:
                    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
                    with target.open("xb") as out:
                        out.write(content)
                elif _file(target, MAX_FILE) != content:
                    raise ValueError("Installed release was modified")
    except (zipfile.BadZipFile, SyntaxError, EOFError, zlib.error, NotImplementedError, OSError):
        raise ValueError("Invalid release bundle or local files") from None


def _check_tree(root, names):
    expected = names | CACHED_FILES
    folders = {str(p) for n in names for p in Path(n).parents}
    actual = set()
    for folder, dirs, files in os.walk(root, onerror=lambda exc: _raise(exc)):
        rel = Path(folder).relative_to(root)
        for name in dirs:
            path = rel / name
            if str(path) not in folders or (root / path).is_symlink():
                raise ValueError("Unexpected directory or symbolic link")
        actual.update((rel / name).as_posix() for name in files)
    if actual != expected:
        raise ValueError("Installed release contains missing or untracked files")


def _raise(exc):
    raise exc


def _private_dir(path):
    if path.is_symlink() or path.parent.is_symlink():
        raise ValueError("Refusing symbolic link for release directory")
    path.mkdir(parents=True, mode=0o700, exist_ok=True)
    st = path.lstat()
    if not stat.S_ISDIR(st.st_mode) or (
        os.name == "posix" and (st.st_uid != os.geteuid() or st.st_mode & 0o022)
    ):
        raise ValueError("Unsafe release directory permissions")


def _newest(base):
    choices = [
        p
        for p in base.iterdir()
        if VERSION_RE.fullmatch(p.name) and version_key(p.name) >= version_key(VERSION)
    ]
    return max(choices, key=lambda p: version_key(p.name), default=None)


def _cached(root, expected=None):
    _private_dir(root)
    info = _manifest(_file(root / ".manifest.json", MAX_MANIFEST))
    if info["version"] != root.name or (expected is not None and info != expected):
        raise ValueError("Cached release differs from signed manifest")
    _check_zip(info, _file(root / ".bundle.zip", MAX_ZIP), root, extract=False)
    return root


def latest_installed(base: Path) -> Path | None:
    """Revalidate the highest cached version offline. Never fall back after tampering."""
    base = Path(base).expanduser().absolute()
    if not base.exists() and not base.is_symlink():
        return None
    _private_dir(base)
    newest = _newest(base)
    return _cached(newest) if newest else None


@contextlib.contextmanager
def _publish_lock(base):
    # Serialize version checks and publication across concurrent worker starts.
    if os.name == "posix":
        import fcntl

        fd = os.open(base, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            fcntl.flock(fd, fcntl.LOCK_EX)
            yield
        finally:
            os.close(fd)
    else:
        lock = base / ".publishing"
        lock.mkdir()
        try:
            yield
        finally:
            lock.rmdir()


def _existing(base, info):
    newest = _newest(base)
    if newest is not None:
        if version_key(newest.name) > version_key(info["version"]):
            raise ValueError("Installed release downgrade refused")
        if newest.name == info["version"]:
            return _cached(newest, info)
    return None


def install(update, base: Path) -> Path:
    """Verify before extraction and atomically publish a private, versioned directory."""
    info = verify_update(update)
    base = Path(base).expanduser().absolute()
    _private_dir(base)
    cached = _existing(base, info)
    if cached:
        return cached
    blob = _download(info["url"], info["size"])
    stage = Path(tempfile.mkdtemp(prefix=".stage-", dir=base))
    try:
        _check_zip(info, blob, stage, extract=True)
        (stage / ".bundle.zip").write_bytes(blob)
        (stage / ".manifest.json").write_bytes(canonical(info))
        with _publish_lock(base):
            cached = _existing(base, info)
            if cached:
                return cached
            target = base / info["version"]
            stage.rename(target)
            return target
    finally:
        if stage.exists():
            shutil.rmtree(stage)


def _worker_base():
    return Path(os.environ.get("BROS_WORKER_CACHE", Path.home() / ".bros" / "versions"))


def _exec_worker(root, *, paired):
    args = sys.argv[1:]
    if paired:
        args = [arg for arg in args if arg != "--pair-stdin"]
    # Keep cwd and relative --state intact. -I keeps the old checkout out of imports.
    code = (
        "import runpy,sys;sys.path.insert(0,sys.argv.pop(1));"
        "runpy.run_module('worker',run_name='__main__',alter_sys=True)"
    )
    os.execv(sys.executable, [sys.executable, "-I", "-B", "-c", code, str(root), *args])


def resume_worker():
    """Called once from worker startup, before reading a possible pairing code."""
    root = latest_installed(_worker_base())
    if root and version_key(root.name) > version_key(VERSION):
        _exec_worker(root, paired=False)
    return False


def maybe_update_worker(update):
    """At an idle, paired worker boundary only. A successful upgrade replaces this process."""
    info = verify_update(update)
    if version_key(info["version"]) == version_key(VERSION):
        return False
    root = install(info, _worker_base())
    _exec_worker(root, paired=True)
