"""Trust a private hub per worker, without editing the OS keychain."""

import hashlib
import hmac
import ipaddress
import re
import ssl
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import urlsplit

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import ExtendedKeyUsageOID, NameOID

import updater

NETWORKS = tuple(
    ipaddress.ip_network(n) for n in ("10.0.0.0/8", "192.168.0.0/16", "172.16.0.0/12", "127.0.0.0/8")
)


def local_address(host):
    ip = ipaddress.IPv4Address(host)
    if not any(ip in net for net in NETWORKS):
        raise ValueError("仅接受局域网或回环 IPv4 地址")
    return str(ip)


def save(path: Path, data: bytes):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as handle:
        tmp = Path(handle.name)
        handle.write(data)
    try:
        tmp.replace(path)
    finally:
        tmp.unlink(missing_ok=True)


def identity(directory, host):
    """Generate once. Never silently change an already distributed identity."""
    addr = ipaddress.ip_address(local_address(host))
    cert = directory / "hub.pem"
    key = directory / "hub.key"
    if cert.exists() or key.exists():
        if (
            not cert.is_file()
            or not key.is_file()
            or key.is_symlink()
            or cert.is_symlink()
            or key.stat().st_mode & 0o077
        ):
            raise ValueError("节点证书不完整或权限异常")
        current = x509.load_pem_x509_certificate(cert.read_bytes())
        names = current.extensions.get_extension_for_class(x509.SubjectAlternativeName).value
        if addr not in names.get_values_for_type(x509.IPAddress):
            raise ValueError("地址已变化，请核对原地址并重新配置证书")
        if current.not_valid_after_utc <= datetime.now(timezone.utc):
            raise ValueError("节点证书已过期")
        ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER).load_cert_chain(cert, key)
        return cert
    private = ec.generate_private_key(ec.SECP256R1())
    subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Bros worker ingress")])
    now = datetime.now(timezone.utc)
    issued = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(subject)
        .public_key(private.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(now - timedelta(minutes=10))
        .not_valid_after(now + timedelta(days=730))
        .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        .add_extension(x509.ExtendedKeyUsage([ExtendedKeyUsageOID.SERVER_AUTH]), critical=False)
        .add_extension(x509.SubjectAlternativeName([x509.IPAddress(addr)]), critical=False)
        .sign(private, hashes.SHA256())
    )
    save(
        key,
        private.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()
        ),
    )
    save(cert, issued.public_bytes(serialization.Encoding.PEM))
    return cert


def fingerprint(pem):
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(pem)).hexdigest()


def trust(url, expected, dest):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not re.fullmatch("[0-9a-f]{64}", expected):
        raise ValueError("加密接入地址或证书指纹无效")
    host = local_address(parsed.hostname)
    # Fetch the public leaf only. No token or pairing data travels on this connection.
    pem = ssl.get_server_certificate((host, parsed.port or 443), timeout=5)
    if not hmac.compare_digest(fingerprint(pem), expected):
        raise ValueError("证书指纹不一致，未发送配对码。请从控制台重新复制命令。")
    if dest.exists() and fingerprint(dest.read_text()) != expected:
        raise ValueError("此节点已信任另一台主机，请改用独立配置")
    save(dest, pem.encode("ascii"))


def join_info(host, port, cert):
    if not 1 <= port <= 65535:
        raise ValueError("无效端口")
    url = f"https://{local_address(host)}:{port}"
    pin = fingerprint(cert.read_text())
    version = updater.VERSION
    updater.version_key(version)
    folder = f'"$HOME/.bros/setup-{version}"'
    command = (
        'mkdir -p -m 700 "$HOME/.bros" && '
        f"(test -f {folder}/bros || git clone -q --depth 1 --branch v{version} "
        f"https://github.com/{updater.REPO}.git {folder}) && "
        f"{folder}/bros join --server {url} --fingerprint {pin}"
    )
    return {"mode": "lan", "address": url, "command": command}
