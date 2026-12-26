"""Manual, read-only quota snapshots on macOS/Linux. Importing never invokes a CLI.

The caller supplies only providers explicitly enabled on this worker for this request.
CLI output stays in memory. Neither provider is asked to start a model session.
"""

import datetime as dt
import json
import os
import re
import selectors
import signal
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor

TIMEOUT = 18
MAX_SECONDS = 20  # Providers run in parallel, with 0.5 + 1 s for process cleanup.
_COMMANDS = {
    "codex": ("codex", "app-server", "--stdio"),
    "agy": ("agy", "usage", "--json"),
}
MAX_BYTES = 2 * 1024 * 1024
WINDOWS = {"5h": "5 小时", "weekly": "每周", "7d": "每周", "daily": "每日", "monthly": "每月"}


def _timestamp(value):
    if isinstance(value, str) and len(value) <= 48:
        try:
            instant = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
            if instant.tzinfo:
                value = int(instant.timestamp())
        except (ValueError, OverflowError, OSError):
            return None
    return value if type(value) is int and 0 < value < 10**10 else None


def _row(label, amount, reset, *, used=False):
    remaining = None
    if type(amount) in (float, int) and 0 <= amount <= (100 if used else 1):
        percent = 100 - amount if used else amount * 100
        remaining = round(percent, 2)
    return {"label": label, "remaining": remaining, "reset": _timestamp(reset)}


def _family(name, index):
    # Group names and descriptions may contain account-specific information.
    words = set(re.findall(r"[a-z]+", name[:100].lower())) if isinstance(name, str) else set()
    if "gemini" in words:
        return "Gemini"
    if "claude" in words and "gpt" in words:
        return "Claude / GPT"
    if "claude" in words:
        return "Claude"
    if "gpt" in words:
        return "GPT"
    return f"分组 {index}"


def parse_agy(response):
    groups = response["command"]["data"]["groups"]
    rows = []
    if not isinstance(groups, list):
        return []
    for index, group in enumerate(groups[:16], 1):
        if not isinstance(group, dict) or not isinstance(group.get("buckets"), list):
            continue
        family = _family(group.get("name"), index)
        found = {}
        for bucket in group["buckets"]:
            if not isinstance(bucket, dict):
                continue
            window = bucket.get("window")
            label = WINDOWS.get(window) if isinstance(window, str) else None
            if label:
                found[label] = _row(
                    f"{family} · {label}", bucket.get("remaining_fraction"), bucket.get("reset_time")
                )
        rows.extend(found[key] for key in ("5 小时", "每日", "每周", "每月") if key in found)
    return rows


def parse_codex(result):
    # rateLimits is the legacy view of the same Codex pool. Never count it twice.
    pools = result.get("rateLimitsByLimitId") or {}
    pool = pools.get("codex") or result.get("rateLimits") or {}
    rows = []
    for key, fallback in (("primary", "主窗口"), ("secondary", "次窗口")):
        window = pool.get(key)
        if not isinstance(window, dict) or not window:
            continue
        minutes = window.get("windowDurationMins")
        label = fallback
        if type(minutes) is int and 0 < minutes <= 525600:
            if minutes in (1440, 10080):
                label = "每日" if minutes == 1440 else "每周"
            elif minutes % 1440 == 0:
                label = f"{minutes // 1440} 天"
            elif minutes % 60 == 0:
                label = f"{minutes // 60} 小时"
            else:
                label = f"{minutes} 分钟"
        rows.append(_row(label, window.get("usedPercent"), window.get("resetsAt"), used=True))
    return rows


def _chunks(pipe, deadline):
    # Limit total bytes and wall time, including partial lines and notifications.
    total = 0
    with selectors.DefaultSelector() as selector:
        selector.register(pipe, selectors.EVENT_READ)
        while True:
            left = deadline - time.monotonic()
            if left <= 0 or not selector.select(left):
                raise TimeoutError
            chunk = os.read(pipe.fileno(), 65536)
            if not chunk:
                return
            total += len(chunk)
            if total > MAX_BYTES:
                raise ValueError
            yield chunk


def _lines(chunks):
    pending = bytearray()
    for chunk in chunks:
        pending.extend(chunk)
        lines = pending.split(b"\n")
        pending = lines.pop()
        yield from lines
    if pending:
        yield pending


def _rpc(stream, lines, request):
    stream.write(json.dumps(request).encode("ascii") + b"\n")
    stream.flush()
    if "id" not in request:
        return
    for n, line in enumerate(lines):
        if n >= 2048:
            raise ValueError
        try:
            reply = json.loads(line)
        except ValueError:
            continue
        if (
            isinstance(reply, dict)
            and type(reply.get("id")) is int
            and reply.get("id") == request["id"]
            and "method" not in reply
        ):
            if not isinstance(reply.get("result"), dict) or reply.get("error"):
                raise ValueError
            return reply["result"]
    raise EOFError


def _read(provider, timeout=TIMEOUT):
    if provider not in _COMMANDS:
        raise ValueError("Unsupported quota source")
    if os.name != "posix":
        return []
    # No API keys, proxy credentials, worker state or project-specific CLI flags.
    # Keep HOME for the provider's own existing sign-in; we never open its files.
    env = {key: os.environ[key] for key in ("HOME", "LANG", "LC_ALL") if key in os.environ}
    env["PATH"] = (
        os.pathsep.join(
            path for path in os.environ.get("PATH", os.defpath).split(os.pathsep) if os.path.isabs(path)
        )
        or os.defpath
    )
    deadline = time.monotonic() + timeout
    with tempfile.TemporaryDirectory(prefix="bros-quota-") as work:
        env["TMPDIR"] = work
        proc = subprocess.Popen(
            _COMMANDS[provider],
            stdin=subprocess.PIPE if provider == "codex" else subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            bufsize=0,
            env=env,
            cwd=work,
        )
        try:
            return _collect(provider, proc, deadline)
        finally:
            if proc.stdin:
                proc.stdin.close()
            proc.stdout.close()
            try:
                proc.wait(timeout=0.5)
            except subprocess.TimeoutExpired:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait(timeout=1)


def _collect(provider, proc, deadline):
    chunks = _chunks(proc.stdout, deadline)
    if provider == "agy":
        raw = b"".join(chunks)
        if proc.wait(timeout=max(0, deadline - time.monotonic())):
            return []
        return parse_agy(json.loads(raw))
    lines = _lines(chunks)
    client = {"name": "quota_snapshot", "title": "Quota Snapshot", "version": "1.0"}
    _rpc(proc.stdin, lines, {"id": 1, "method": "initialize", "params": {"clientInfo": client}})
    _rpc(proc.stdin, lines, {"method": "initialized"})
    result = _rpc(proc.stdin, lines, {"id": 2, "method": "account/rateLimits/read"})
    return parse_codex(result)


def _safe_read(provider):
    try:
        return _read(provider)
    except (
        OSError,
        ValueError,
        KeyError,
        AttributeError,
        EOFError,
        TypeError,
        RecursionError,
        OverflowError,
        subprocess.SubprocessError,
    ):
        return []


def read_quota(providers: list[str]) -> dict:
    """Query only named sources. Missing or failed readings carry no inferred balance."""
    if type(providers) is not list or any(type(p) is not str or p not in _COMMANDS for p in providers):
        raise ValueError("Unsupported quota source")
    selected = dict.fromkeys(providers)
    readings = {}
    if selected:
        with ThreadPoolExecutor(max_workers=len(selected)) as pool:
            jobs = {p: pool.submit(_safe_read, p) for p in selected}
            readings = {p: job.result() for p, job in jobs.items()}
    return {"at": int(time.time()), "providers": readings}
