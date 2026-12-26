"""Optional, supervised loopback SSH tunnel. Identity comes from the trusted hub UI."""

import base64
import getpass
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

from .tls import join_info, local_address, save


def check_ssh(target, host_key):
    if not re.fullmatch(r"[a-zA-Z_][a-zA-Z0-9._-]{0,62}@[a-zA-Z0-9][a-zA-Z0-9.-]{0,245}", target):
        raise ValueError("无效的 SSH 目标")
    name = target.split("@")[1]
    if not name.lower().endswith(".local"):
        local_address(name)
    if not re.fullmatch(r"[a-zA-Z0-9+/]{68}", host_key):
        raise ValueError("无效的 SSH 主机公钥")
    decoded = base64.b64decode(host_key, validate=True)
    if not decoded.startswith(b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20"):
        raise ValueError("SSH 主机公钥应为 Ed25519")
    return name


def ssh_info(cert, remote_port):
    hostname = subprocess.check_output(["/usr/sbin/scutil", "--get", "LocalHostName"], text=True).strip()
    target = getpass.getuser() + "@" + hostname + ".local"
    key = Path("/etc/ssh/ssh_host_ed25519_key.pub").read_text().split()[1]
    check_ssh(target, key)
    info = join_info("127.0.0.1", 48744, cert)
    info.update(mode="ssh", address=target)
    info["command"] += f" --ssh {target} --host-key {key} --remote-port {remote_port}"
    return info


def tunnel_args(home, target, key, server, remote_port):
    host = check_ssh(target, key)
    url = urlsplit(server)
    if (
        url.scheme != "https"
        or url.hostname != "127.0.0.1"
        or not url.port
        or not 1 <= remote_port <= 65535
    ):
        raise ValueError("SSH 仅转发本地 HTTPS 入口")
    known = home / "worker/known_hosts"
    content = f"{host} ssh-ed25519 {key}\n".encode("ascii")
    if known.exists() and known.read_bytes() != content:
        raise ValueError("已登记的 SSH 主机身份与当前指令不同")
    save(known, content)
    return [
        "/usr/bin/ssh",
        "-F",
        "/dev/null",
        "-N",
        "-T",
        "-o",
        "BatchMode=yes",
        "-o",
        "ExitOnForwardFailure=yes",
        "-o",
        "StrictHostKeyChecking=yes",
        "-o",
        "UpdateHostKeys=no",
        "-o",
        "HostKeyAlgorithms=ssh-ed25519",
        "-o",
        "ForwardAgent=no",
        "-o",
        "ConnectTimeout=8",
        "-o",
        "ServerAliveInterval=15",
        "-o",
        "ServerAliveCountMax=3",
        "-o",
        f'UserKnownHostsFile="{known}"',
        "-L",
        f"127.0.0.1:{url.port}:127.0.0.1:{remote_port}",
        target,
    ]
