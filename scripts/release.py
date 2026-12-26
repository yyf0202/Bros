"""Assemble and sign a Bros bundle locally. Does not contact GitHub."""

import argparse
import base64
import hashlib
import io
import os
import stat
import sys
import tempfile
import tomllib
import zipfile
from pathlib import Path

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import updater  # noqa: E402


def bundle(root):
    sources = {name: root / name for name in ("VERSION", "release.pub", "updater.py")}
    if (root / "LICENSE").is_file():
        sources["LICENSE"] = root / "LICENSE"
    for folder in ("client", "worker"):
        tree = root / folder
        if tree.is_symlink() or not tree.is_dir():
            raise ValueError("Missing or linked release tree")
        for file in tree.rglob("*"):
            rel = file.relative_to(root)
            if file.is_symlink():
                raise ValueError("Symlink in release tree")
            if any(
                part.startswith(".") or part in {"__pycache__", "node_modules"} for part in rel.parts
            ):
                continue
            if file.is_file() and updater.allowed_path(rel.as_posix()):
                sources[rel.as_posix()] = file
    if not updater.REQUIRED <= sources.keys():
        raise ValueError("Missing required client or worker entry point")
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w") as archive:
        for name, file in sorted(sources.items()):
            contents = updater._file(file, updater.MAX_FILE)
            if b"PRIVATE KEY-----" in contents:
                raise ValueError("Refusing to bundle a private key")
            item = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            item.create_system = 3
            item.external_attr = (stat.S_IFREG | 0o600) << 16
            archive.writestr(item, contents, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return data.getvalue()


def build(private_key, output):
    root = updater.ROOT.resolve()
    output = output.expanduser().resolve()
    private_key = private_key.expanduser()
    resolved_key = private_key.resolve(strict=True)
    if (
        private_key.is_symlink()
        or resolved_key.is_relative_to(root)
        or resolved_key.is_relative_to(output)
    ):
        raise ValueError("Keep the signing key outside the repository and output folder")
    if any(output.is_relative_to(root / part) for part in ("client", "worker")):
        raise ValueError("Do not place output under client or worker")
    if os.name == "posix" and resolved_key.stat().st_mode & 0o077:
        raise ValueError("Signing key permissions must be owner-only")
    version = updater.VERSION
    blob = bundle(root)
    info = {
        "version": version,
        "api": updater.API,
        "url": updater.asset_url(version),
        "size": len(blob),
        "sha256": hashlib.sha256(blob).hexdigest(),
    }
    with tempfile.TemporaryDirectory() as check:
        updater._check_zip(info, blob, Path(check), extract=True)
    key = serialization.load_pem_private_key(updater._file(resolved_key, 16384), password=None)
    if not isinstance(key, Ed25519PrivateKey):
        raise ValueError("An Ed25519 private key is required")
    info["signature"] = base64.b64encode(key.sign(updater.canonical(info))).decode("ascii")
    updater.verify_update(info)
    output.mkdir(mode=0o700, parents=True, exist_ok=True)
    for name, body in [
        (f"bros-{version}.zip", blob),
        ("manifest.json", updater.canonical(info) + b"\n"),
    ]:
        # Write the manifest last. A partial build cannot silently replace a signed pair.
        with tempfile.NamedTemporaryFile(dir=output, delete=False) as tmp:
            temp_path = Path(tmp.name)
            tmp.write(body)
        try:
            temp_path.replace(output / name)
        finally:
            temp_path.unlink(missing_ok=True)
    return info


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--private-key", required=True, type=Path)
    parser.add_argument("--output", type=Path, default=ROOT / "dist")
    args = parser.parse_args()
    try:
        version = updater.VERSION
        project = tomllib.loads((ROOT / "pyproject.toml").read_text())
        js = (ROOT / "client" / "app.js").read_text()
        if (
            project["project"]["version"] != version
            or f"const CURRENT_VERSION = '{version}'" not in js
            or not (ROOT / "LICENSE").is_file()
        ):
            parser.error("Check VERSION, client version, project metadata and LICENSE")
        info = build(args.private_key, args.output)
    except (OSError, ValueError, TypeError) as error:
        parser.exit(
            1, f"Build failed ({type(error).__name__}). Check the release files and signing key.\n"
        )
    print(f"v{info['version']}  bros-{info['version']}.zip  manifest.json  SHA-256 {info['sha256']}")


if __name__ == "__main__":
    main()
