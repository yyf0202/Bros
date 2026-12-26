"""One-command local installation. Remote agents run python -m worker separately."""

import argparse
import json
import os
import signal
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def close(child):
    if child and child.poll() is None:
        child.terminate()
        try:
            child.wait(timeout=8)
        except subprocess.TimeoutExpired:
            child.kill()
            child.wait()


def main():
    os.umask(0o077)
    ap = argparse.ArgumentParser(description="Bros · 同伴")
    ap.add_argument("--home", type=Path, default=Path.home() / ".bros")
    ap.add_argument("--port", type=int, default=48742)
    ap.add_argument("--node-port", type=int, help="Additional loopback port for worker-only SSH tunnels")
    ap.add_argument("--name", default="本机")
    ap.add_argument("--providers", default="local,codex,agy,kimi")
    ap.add_argument("--no-update", action="store_true")
    ap.add_argument("--allow-model", action="append", default=[])
    args = ap.parse_args()
    if args.node_port is not None and (args.node_port == args.port or not 1 <= args.node_port <= 65535):
        ap.error("--node-port must be a separate valid port")
    home = args.home.expanduser().resolve()
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    base = f"http://127.0.0.1:{args.port}"
    options = [] if args.no_update else ["--auto-update"]
    client = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def api(path, post=False):
        req = urllib.request.Request(
            base + "/api/" + path,
            headers={"X-Bros": "1", "Content-Type": "application/json"},
            data=b"{}" if post else None,
        )
        with client.open(req, timeout=2) as r:
            return json.load(r)

    def stop(*_):
        raise KeyboardInterrupt

    signal.signal(signal.SIGTERM, stop)
    worker = server = ingress = None
    try:
        server = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "server",
                "--port",
                str(args.port),
                "--state",
                str(home / "server"),
                *options,
            ],
            cwd=ROOT,
        )
        for _ in range(100):
            if server.poll() is not None:
                raise SystemExit("服务未能启动，请检查端口和数据目录。")
            try:
                api("state")
                break
            except OSError:
                time.sleep(0.1)
        else:
            raise SystemExit("等待服务器启动超时")
        if args.node_port:
            ingress = subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "server",
                    "--port",
                    str(args.node_port),
                    "--state",
                    str(home / "server"),
                    "--worker-only",
                    *options,
                ],
                cwd=ROOT,
            )
        directory = home / "worker"
        code = "" if (directory / "auth.json").exists() else api("nodes/pair", True)["code"]
        allowed = [part for item in args.allow_model for part in ["--allow-model", item]]
        worker = subprocess.Popen(
            [
                sys.executable,
                "-m",
                "worker",
                "--server",
                base,
                "--state",
                str(directory),
                "--name",
                args.name,
                "--providers",
                args.providers,
                "--pair-stdin",
                *allowed,
                *options,
            ],
            stdin=subprocess.PIPE,
            cwd=ROOT,
        )
        worker.stdin.write((code + "\n").encode())
        worker.stdin.close()
        print("Bros · " + base + "/", flush=True)
        while (
            server.poll() is None
            and worker.poll() is None
            and (ingress is None or ingress.poll() is None)
        ):
            time.sleep(0.5)
        raise SystemExit("一个进程已退出。检查端口、CLI 和配对状态。")
    except KeyboardInterrupt:
        pass
    finally:
        close(worker)
        close(ingress)
        close(server)


if __name__ == "__main__":
    main()
