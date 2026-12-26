"""Install a fixed source snapshot and launchd jobs in the current user's home."""

import hashlib
import json
import os
import plistlib
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path
from urllib.parse import urlsplit

import updater
from worker.transport import origin

from .agents import ROLES, Agent, env_for, home_for, spec, wait_for
from .tls import identity, local_address, save, trust
from .tunnel import ssh_info, tunnel_args

ROOT = Path(__file__).resolve().parents[1]


def prepare(home):
    files = {
        n: ROOT / n
        for n in ("VERSION", "release.pub", "updater.py", "pyproject.toml", "uv.lock", "LICENSE")
    }
    if any(f.is_symlink() or not f.is_file() for f in files.values()):
        raise ValueError("安装源必须是普通文件")
    for name in ("server", "service", "client", "worker"):
        if (ROOT / name).is_symlink():
            raise ValueError("安装源含链接目录")
        for path in (ROOT / name).iterdir():
            if path.suffix in (".py", ".html", ".js", ".css", ".sql") and not path.name.startswith("."):
                if path.is_symlink() or not path.is_file():
                    raise ValueError("拒绝安装符号链接")
                files[str(path.relative_to(ROOT))] = path
    h = hashlib.sha256()
    for name, file in sorted(files.items()):
        h.update(name.encode() + b"\0" + hashlib.sha256(file.read_bytes()).digest())
    root = home / "runtime" / f"{updater.VERSION}-{h.hexdigest()[:16]}"
    if not (root / ".ready").exists():
        for name, file in files.items():
            save(root / name, file.read_bytes())
        env = {k: v for k, v in os.environ.items() if k not in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT")}
        subprocess.run(
            ["uv", "sync", "--locked", "--no-dev", "--quiet", "--python", sys._base_executable],
            check=True,
            cwd=root,
            env=env,
        )
        save(root / ".ready", b"ok")
    if not (root / ".venv/bin/python").exists() or any(
        (root / n).is_symlink() or (root / n).read_bytes() != p.read_bytes() for n, p in files.items()
    ):
        raise ValueError("安装目录内容变化，请先核对原安装")
    return root


def api(url, route="state", body=None):
    request = urllib.request.Request(
        url + "/api/" + route,
        headers={"X-Bros": "1", "Content-Type": "application/json"},
        data=json.dumps(body).encode() if body is not None else None,
    )
    with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(request, timeout=3) as reply:
        return json.load(reply)


def available(host, port):
    if not 1 <= port <= 65535:
        raise ValueError("无效端口")
    with socket.socket() as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.bind((host, port))


def private_ip(interface):
    import re

    if not re.fullmatch("en[0-9]{1,3}", interface):
        raise ValueError("请指定 en0 等网卡或局域网地址")
    result = subprocess.run(
        ["/usr/sbin/ipconfig", "getifaddr", interface], text=True, capture_output=True
    )
    if result.returncode:
        raise ValueError("该网卡没有可用地址")
    return local_address(result.stdout.strip())


def health(home, pid):
    try:
        data = json.loads((home / "worker/status.json").read_bytes())
        if pid and data["pid"] == pid:
            if data["state"] == "idle" and time.time() - data["at"] > 30:
                data["state"] = "stale"
            return data
    except (OSError, ValueError, KeyError):
        pass
    return {}


def require_idle(profile):
    home = home_for(profile)
    worker = Agent(profile, "worker")
    if worker.read() and health(home, worker.info()["pid"]).get("state") == "busy":
        raise ValueError("Worker 正在执行，请等任务结束后再操作")
    hub = Agent(profile, "hub")
    entry = hub.read()
    if entry and hub.info()["pid"]:
        args = entry["ProgramArguments"]
        url = "http://127.0.0.1:" + args[args.index("--port") + 1]
        if any(r["status"] in ("queued", "running", "cancelling") for r in api(url)["runs"]):
            raise ValueError("还有未结束的任务，请等任务完成后再操作")


def install(args):
    profile = args.profile
    home = home_for(profile)
    for part in [*reversed(home.parents), home]:
        if part.is_relative_to(Path.home() / ".bros") and part.is_symlink():
            raise ValueError("配置目录不能为链接")
    for sub in ("logs", "server", "server/tls", "worker", "runtime", "versions"):
        if (home / sub).is_symlink():
            raise ValueError("服务子目录不能为链接")
    home.mkdir(mode=0o700, parents=True, exist_ok=True)
    if home.is_symlink() or home.stat().st_mode & 0o077 or home.stat().st_uid != os.getuid():
        raise ValueError("Bros 状态目录必须为当前用户独享")
    host = args.command == "install"
    services = {role: Agent(profile, role) for role in ROLES}
    old = {role: a.read() for role, a in services.items()}
    if not host and any(old[k] for k in ("hub", "ingress", "lan")):
        raise ValueError("该配置已安装服务器，本机已包含 Worker。其他节点请使用独立 --profile")
    require_idle(profile)
    ssh = getattr(args, "ssh", None)
    lan = None
    if host and ssh:
        if args.lan:
            raise ValueError("请选择 SSH 或局域网入口")
        lan = "127.0.0.1"
    if host and args.lan:
        lan = private_ip(args.lan) if args.lan.startswith("en") else local_address(args.lan)
    options = [] if args.no_update else ["--auto-update"]
    root = prepare(home)
    jobs = {}
    directory = home / "server"
    if host:
        if len({args.port, args.node_port, args.tls_port} if lan else {args.port, args.node_port}) != (
            3 if lan else 2
        ):
            raise ValueError("主服务、隧道和局域网入口需使用不同端口")
        base = f"http://127.0.0.1:{args.port}"
        shared = ["server", "--state", str(directory), *options]
        jobs["hub"] = [*shared, "--port", str(args.port)]
        jobs["ingress"] = [*shared, "--port", str(args.node_port), "--worker-only"]
        if lan:
            identity(directory / "tls", lan)
            jobs["hub"] += ["--advertise", lan, "--tls-port", str(args.tls_port)]
            if ssh:
                ssh_info(directory / "tls/hub.pem", args.tls_port)
                jobs["hub"].append("--ssh-info")
            jobs["lan"] = [*shared, "--port", str(args.tls_port), "--worker-only", "--tls-host", lan]
    else:
        base = origin(args.server)
    state = home / "worker"
    state.mkdir(mode=0o700, exist_ok=True)
    if state.is_symlink() or state.stat().st_mode & 0o077:
        raise ValueError("Worker 状态目录权限异常")
    worker = [
        "worker",
        "--state",
        str(state),
        "--server",
        base,
        "--name",
        args.name,
        "--providers",
        args.providers,
        *options,
    ]
    for model in args.allow_model:
        worker.extend(["--allow-model", model])
    if not host and args.fingerprint:
        if ssh:
            if not args.host_key:
                raise ValueError("SSH 连接必须指定主机公钥")
            jobs["tunnel"] = tunnel_args(home, ssh, args.host_key, base, args.remote_port)
        else:
            trust(base, args.fingerprint, state / "hub.pem")
        worker.extend(["--ca-file", str(state / "hub.pem")])
    elif not host and ssh:
        raise ValueError("SSH 连接必须指定 TLS 证书指纹")
    elif (state / "hub.pem").exists():
        raise ValueError("该节点已绑定加密服务器，请附上原指纹或换用新配置")
    jobs["worker"] = worker
    specs = {role: spec(profile, role, root, cmd) for role, cmd in jobs.items()}
    if "tunnel" in jobs:
        specs["tunnel"]["ProgramArguments"] = jobs["tunnel"]
    loaded = {role: a.info()["registered"] for role, a in services.items()}
    changed = {r for r in ROLES if old[r] != specs.get(r) or loaded[r] != (r in jobs)}
    try:
        for role in reversed(ROLES):
            if role in changed and old[role]:
                services[role].stop()
        if host:
            for role in ("hub", "ingress", "lan"):
                if role not in jobs or role not in changed:
                    continue
                port = int(jobs[role][jobs[role].index("--port") + 1])
                available(lan if role == "lan" else "127.0.0.1", port)
                services[role].put(specs[role])
                if role == "hub":
                    wait_for(lambda: api(base).get("server_version") == updater.VERSION)
                elif role == "lan":
                    wait_for(
                        lambda: (
                            ssl.get_server_certificate((lan, port), timeout=2)
                            == (directory / "tls/hub.pem").read_text()
                        )
                    )
                else:

                    def ready():
                        try:
                            api(f"http://127.0.0.1:{port}")
                        except urllib.error.HTTPError as exc:
                            return exc.code == 404
                        return False

                    wait_for(ready)
        if "tunnel" in jobs:
            if "tunnel" in changed:
                available("127.0.0.1", urlsplit(base).port)
            services["tunnel"].put(specs["tunnel"])
            try:
                wait_for(lambda: trust(base, args.fingerprint, state / "hub.pem") or True, 15)
            except RuntimeError:
                raise RuntimeError(
                    "SSH 隧道未就绪。请确认两端在同一局域网，且当前 Mac 已能使用密钥登录主机。"
                ) from None
        paired = (state / "auth.json").exists()
        code = None
        if not paired:
            if host:
                code = api(base, "nodes/pair", {})["code"].encode() + b"\n"
            else:
                print("在主机的「设备与订阅 → 接入设备」取码。请在此处输入，输入时不回显。", flush=True)
        verify = specs["worker"]["ProgramArguments"] + ["--pair-only", "--pair-stdin"]
        attempt = subprocess.run(verify, cwd=root, env=env_for(home), input=code)
        if attempt.returncode:
            raise RuntimeError("配对或凭据检查失败，未清除旧凭据。请核对连接、验证码或换用新配置。")
        services["worker"].put(specs["worker"])

        def ready_worker():
            info = health(home, services["worker"].info()["pid"])
            if info.get("state") in ("idle", "busy"):
                return info

        status = wait_for(ready_worker, 55)
        for role in ROLES:
            if role not in jobs and old[role]:
                services[role].remove()
    except BaseException:
        # Never remove the state or credentials. Restore only the jobs we changed.
        for role in reversed(ROLES):
            if role in changed and services[role].read():
                services[role].remove()
        for role in ROLES:
            if role in changed and old[role]:
                save(services[role].path, plistlib.dumps(old[role]))
                if loaded[role]:
                    services[role].start()
        raise
    if host:
        print(f"Bros · {base}/")
    print(
        ("配对已复用" if paired else "设备已配对")
        + " · Worker "
        + status["version"]
        + " 已联机 · "
        + ", ".join(status["providers"])
    )
    print("已注册 macOS 登录项。关闭终端后继续运行。")
