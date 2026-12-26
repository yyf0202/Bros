"""CLI for per-user macOS services."""

import argparse
import json
import os
import socket
import subprocess
import sys

from .agents import ROLES, Agent, home_for
from .installer import health, install, require_idle


def arguments():
    parser = argparse.ArgumentParser(prog="bros", description="Bros · 安装和管理这台 Mac 的登录服务")
    commands = parser.add_subparsers(dest="command", required=True)
    for action, title in (
        ("install", "安装主机和本机 Worker"),
        ("join", "接入已有主机"),
        ("status", "服务状态"),
        ("start", "启动"),
        ("stop", "停止"),
        ("restart", "重启"),
        ("uninstall", "移除登录项，保留数据和配对"),
    ):
        sub = commands.add_parser(action, help=title)
        sub.add_argument("--profile", default="main", help="独立配置名")
        if action == "install":
            sub.add_argument("--port", type=int, default=48742)
            sub.add_argument("--node-port", type=int, default=48743)
            sub.add_argument(
                "--lan",
                nargs="?",
                const="en0",
                help="启用限定地址的 HTTPS 节点入口，可指定内网 IPv4 或 en0 等网卡",
            )
            sub.add_argument("--tls-port", type=int, default=48745)
            sub.add_argument(
                "--ssh", action="store_true", help="使用已有 SSH 服务，在 UI 中提供自动隧道命令"
            )
        if action == "join":
            sub.add_argument("--server", required=True, help="主机节点地址")
            sub.add_argument("--fingerprint", help="主机证书指纹")
            sub.add_argument("--ssh", help="指定已能用密钥登录的 user@mac.local")
            sub.add_argument("--host-key", help="SSH 主机 Ed25519 公钥")
            sub.add_argument("--remote-port", type=int, default=48745)
        if action in ("install", "join"):
            sub.add_argument("--name", default=socket.gethostname().split(".")[0][:64] or "Mac")
            sub.add_argument("--providers", default="local,codex,agy,kimi")
            sub.add_argument("--allow-model", action="append", default=[])
            sub.add_argument("--no-update", action="store_true")
        elif action == "status":
            sub.add_argument("--json", action="store_true")
        else:
            sub.add_argument("--only", choices=ROLES)
    return parser.parse_args()


def manage(args):
    home = home_for(args.profile)
    jobs = [Agent(args.profile, r) for r in ROLES if not getattr(args, "only", None) or r == args.only]
    jobs = [j for j in jobs if j.read()]
    if args.command == "status":
        status = {j.role: j.info() for j in jobs}
        if "worker" in status:
            status["worker"]["connection"] = health(home, status["worker"]["pid"])
        if args.json:
            print(json.dumps(status))
        elif not jobs:
            print("未安装此配置")
        else:
            for role, job in status.items():
                data = job.get("connection", {})
                print(
                    role,
                    job["state"],
                    job["pid"] or "—",
                    data.get("state", ""),
                    data.get("version", ""),
                    ",".join(data.get("providers", [])),
                )
        return
    if args.command in ("stop", "restart", "uninstall"):
        require_idle(args.profile)
        for job in reversed(jobs):
            if args.command == "uninstall":
                job.remove()
            else:
                job.stop()
    if args.command in ("restart", "start"):
        for job in jobs:
            job.start()
    print(args.command, "·", ", ".join(job.role for job in jobs) or "未安装此配置")


def main():
    os.umask(0o077)
    args = arguments()
    if sys.platform != "darwin" or os.getuid() == 0:
        sys.exit("请在 Mac 上由已登录的普通用户运行，其他平台可使用 python -m worker")
    try:
        if args.command in ("install", "join"):
            install(args)
        else:
            manage(args)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as exc:
        sys.exit(f"Bros · {exc}")


if __name__ == "__main__":
    main()
