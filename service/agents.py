"""Install user-owned login jobs. No shell, inherited secrets or pairing codes in plists."""

import os
import plistlib
import re
import subprocess
import time
from pathlib import Path

from .tls import save

ROLES = ("hub", "ingress", "lan", "tunnel", "worker")


def home_for(profile):
    if not re.fullmatch("[a-z][a-z0-9-]{0,24}", profile):
        raise ValueError("配置名请使用小写字母、数字或短横线")
    base = Path.home() / ".bros"
    return base if profile == "main" else base / "profiles" / profile


def label(profile, role):
    home_for(profile)
    if role not in ROLES:
        raise ValueError("未知服务")
    return f"io.github.yyf0202.bros.{profile}.{role}"


def env_for(home):
    # Avoid importing the interactive shell environment, especially ambient API keys.
    paths = [
        str(Path.home() / ".local/bin"),
        "/opt/homebrew/bin",
        "/usr/local/bin",
        str(Path.home() / ".bun/bin"),
        "/usr/bin",
        "/bin",
        "/usr/sbin",
        "/sbin",
    ]
    return {
        "PATH": ":".join(paths),
        "HOME": str(Path.home()),
        "LANG": "en_US.UTF-8",
        "BROS_MANAGED": "1",
        "BROS_READY_FILE": str(home / "worker/status.json"),
        "BROS_WORKER_CACHE": str(home / "versions"),
    }


def spec(profile, role, root, args):
    home = home_for(profile)
    log = str(home / "logs" / f"{role}.log")
    return dict(
        Label=label(profile, role),
        ProgramArguments=[str(root / ".venv/bin/python"), "-E", "-s", "-B", "-u", "-m", *args],
        WorkingDirectory=str(root),
        EnvironmentVariables=env_for(home),
        RunAtLoad=True,
        KeepAlive=True,
        ProcessType="Background",
        ThrottleInterval=12,
        ExitTimeOut=22,
        Umask=0o077,
        StandardOutPath=log,
        StandardErrorPath=log,
    )


def wait_for(fn, seconds=25):
    end = time.monotonic() + seconds
    while True:
        try:
            result = fn()
            if result:
                return result
        except OSError:
            pass
        if time.monotonic() > end:
            raise RuntimeError("等待服务超时，请检查 bros status 和对应服务日志")
        time.sleep(0.3)


class Agent:
    def __init__(self, profile, role):
        self.label = label(profile, role)
        self.domain = f"gui/{os.getuid()}"
        self.target = self.domain + "/" + self.label
        self.path = Path.home() / "Library/LaunchAgents" / f"{self.label}.plist"
        self.home = home_for(profile)
        self.role = role

    def command(self, *args):
        return subprocess.run(["/bin/launchctl", *args], capture_output=True, text=True, timeout=35)

    def info(self):
        proc = self.command("print", self.target)
        match = re.search(r"(?m)^\s*pid = (\d+)", proc.stdout)
        state = re.search(r"(?m)^\s*state = (.+)$", proc.stdout)
        return {
            "registered": proc.returncode == 0,
            "installed": self.path.exists(),
            "pid": int(match[1]) if match else None,
            "state": state[1].strip() if state else "stopped",
        }

    def read(self):
        if self.path.is_symlink():
            raise ValueError("拒绝覆盖链接形式的登录项")
        if not self.path.exists():
            return None
        data = plistlib.loads(self.path.read_bytes())
        if (
            data.get("Label") != self.label
            or data.get("EnvironmentVariables", {}).get("BROS_MANAGED") != "1"
        ):
            raise ValueError("同名登录项不属于 Bros")
        return data

    def start(self):
        if not self.read():
            raise ValueError("找不到服务配置")
        if not self.info()["registered"]:
            if self.command("bootstrap", self.domain, str(self.path)).returncode:
                raise RuntimeError(f"{self.role} 注册失败，请检查 macOS 登录项设置")
        wait_for(lambda: self.info()["pid"])

    def stop(self):
        if not self.info()["registered"]:
            return
        if not self.read():
            raise ValueError("缺少已注册服务的配置，无法判断归属")
        if self.command("bootout", self.target).returncode and self.info()["registered"]:
            raise RuntimeError(f"无法停止 {self.role}")
        wait_for(lambda: not self.info()["registered"])

    def remove(self):
        if self.read():
            self.stop()
            self.path.unlink()

    def put(self, data):
        if self.read() == data and self.info()["registered"]:
            return
        self.stop()
        logdir = self.home / "logs"
        logdir.mkdir(parents=True, exist_ok=True, mode=0o700)
        logfile = Path(data["StandardErrorPath"])
        if logfile.is_symlink():
            raise ValueError("日志文件不能为符号链接")
        if logfile.exists() and logfile.stat().st_size > 2_000_000:
            logfile.replace(logfile.with_suffix(".old"))
        logfile.touch(mode=0o600, exist_ok=True)
        save(self.path, plistlib.dumps(data))
        self.start()
