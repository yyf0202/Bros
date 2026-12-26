"""One job at a time. Lost contact stops work. Only result delivery is retried."""

import json
import os
import random
import re
import selectors
import signal
import subprocess
import tempfile
import threading
import time
from pathlib import Path

from . import VERSION
from .providers import AdapterError, decode_output, environment, local_reply
from .transport import Rejected, Unavailable, report_node

HEARTBEAT = 4
OFFLINE_LIMIT = 14
MAX_STDOUT = 4 * 1024 * 1024
MAX_REPLY = 48000


def _stop_group(child):
    """Only signal the process group that this invocation created."""
    try:
        os.killpg(child.pid, signal.SIGTERM)
        try:
            child.wait(timeout=0.6)
        except subprocess.TimeoutExpired:
            pass
        os.killpg(child.pid, signal.SIGKILL)
    except ProcessLookupError:
        pass
    child.wait()


def _communicate(cmd, payload, cwd, tmp, check):
    # Write stdin and drain stdout concurrently. Stderr never reaches our logs,
    # outbox or HTTP protocol. A silent child still gets lease checks.
    output = bytearray()
    check()
    child = subprocess.Popen(
        cmd,
        cwd=cwd,
        env=environment(tmp),
        start_new_session=True,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        bufsize=0,
        close_fds=True,
    )
    try:
        with selectors.DefaultSelector() as selector:
            for pipe, event in (
                (child.stdin, selectors.EVENT_WRITE),
                (child.stdout, selectors.EVENT_READ),
            ):
                os.set_blocking(pipe.fileno(), False)
                selector.register(pipe, event)
            view = memoryview(payload)
            while selector.get_map():
                check()
                for key, _ in selector.select(0.15):
                    try:
                        if key.fileobj is child.stdin:
                            view = view[os.write(key.fd, view[:16384]) :]
                            if view:
                                continue
                        else:
                            chunk = os.read(key.fd, 65536)
                            if chunk:
                                if len(output) + len(chunk) > MAX_STDOUT:
                                    raise AdapterError("output_too_large")
                                output.extend(chunk)
                                continue
                    except BlockingIOError:
                        continue
                    except BrokenPipeError:
                        pass
                    selector.unregister(key.fileobj)
                    key.fileobj.close()
            while child.poll() is None:
                check()
                time.sleep(0.1)
            if child.returncode:
                raise AdapterError("provider_failed")
            return bytes(output)
    finally:
        child.stdin.close()
        child.stdout.close()
        _stop_group(child)


def run_provider(providers, job, check):
    providers.check(job)
    check()
    if job["provider"] == "local":
        return local_reply(job["prompt"])
    with tempfile.TemporaryDirectory(prefix="bros-run-") as tmp:
        cwd = Path(tmp) / "work"
        cwd.mkdir(mode=0o700)
        cmd, payload = providers.command(job, tmp)
        raw = _communicate(cmd, payload, cwd, tmp, check)
        return decode_output(job["provider"], raw, job.get("model", ""))


class Lease:
    def __init__(self, server, ref, stop):
        self.server, self.ref, self.stop = server, ref, stop
        self.last = time.monotonic()
        self.error = None
        self.deadline = float("inf")
        self.done = threading.Event()

    def check(self):
        if self.error:
            raise self.error
        if self.stop.is_set():
            raise AdapterError("worker_stopped")
        now = time.monotonic()
        if now - self.last >= OFFLINE_LIMIT:
            raise AdapterError("connection_lost")
        if now >= self.deadline:
            raise AdapterError("timeout")

    def beat(self, stage):
        sent = time.monotonic()
        data = self.server.call("beat", {**self.ref, "stage": stage})
        if type(data.get("cancel")) is not bool:
            raise Unavailable
        if data["cancel"]:
            raise AdapterError("cancelled")
        # Count from send time rather than rewarding a late response.
        self.last = sent

    def watch(self):
        while not self.done.wait(max(0, self.last + HEARTBEAT - time.monotonic())):
            try:
                self.check()
                self.beat("running")
            except Unavailable:
                self.done.wait(0.75)
            except (Rejected, AdapterError) as err:
                self.error = err
                return
            except Exception:
                self.error = AdapterError("connection_lost")
                return

    def execute(self, providers, job):
        self.check()
        self.beat("started")
        providers.check(job)
        self.deadline = time.monotonic() + job["timeout_s"]
        monitor = threading.Thread(target=self.watch, daemon=True)
        monitor.start()
        try:
            result = run_provider(providers, job, self.check)
        finally:
            self.done.set()
            monitor.join(timeout=3.1)
        self.check()
        try:
            self.beat("responding")
        except Unavailable:
            # The server checks the lease and pending cancellation again at finish.
            pass
        if not result:
            raise AdapterError("missing_result")
        if len(result) > MAX_REPLY or len(result.encode()) > 180000:
            raise AdapterError("output_too_large")
        secrets = (self.server.token, self.ref["lease"], providers.api.get("key", ""))
        if any(value and len(value) >= 8 and value in result for value in secrets):
            raise AdapterError("sensitive_output")
        if re.search(r"(?i)(?:\bBearer\s+\S{12,}|\bsk-[\w-]{18,}|-----BEGIN .*PRIVATE KEY-{5})", result):
            raise AdapterError("sensitive_output")
        return result


class Worker:
    def __init__(self, server, journal, providers, stop, *, auto_update=False):
        self.server, self.journal, self.providers = server, journal, providers
        self.stop, self.auto_update = stop, auto_update
        self.next_update = 0
        self.last_report = None

    def deliver(self):
        while report := self.journal.pending():
            try:
                if self.server.call("finish", report).get("ok") is not True:
                    raise Unavailable
            except Rejected as err:
                if err.status not in (401, 403, 409):
                    raise
                self.journal.clear(report["run_id"])
                if err.status != 409:
                    raise
            else:
                self.journal.clear(report["run_id"])

    def process(self, job):
        if not isinstance(job, dict) or any(
            not isinstance(job.get(key), str) or not re.fullmatch(r"[!-~]{1,512}", job[key])
            for key in ("run_id", "lease")
        ):
            raise Unavailable
        ref = {"run_id": job["run_id"], "lease": job["lease"]}
        report = {**ref, "status": "failed", "output": "", "error": "worker_interrupted"}
        if not self.journal.reserve(report):
            return False
        try:
            output = Lease(self.server, ref, self.stop).execute(self.providers, job)
            report.update(status="succeeded", output=output, error="")
        except Rejected as err:
            if err.status in (401, 403, 409):
                self.journal.clear(job["run_id"])
            if err.status != 409:
                raise
            return False
        except Unavailable:
            report["error"] = "connection_lost"
        except AdapterError as err:
            if str(err) == "cancelled":
                report.update(status="cancelled", error="")
            else:
                report["error"] = str(err)
        except Exception:
            report["error"] = "provider_failed"
        self.journal.stage(report)
        self.deliver()
        return True

    def idle_update(self, info):
        if not self.auto_update or not isinstance(info, dict) or not info:
            return
        if time.monotonic() < self.next_update:
            return
        self.next_update = time.monotonic() + 60
        try:
            from updater import maybe_update_worker

            maybe_update_worker(info)
        except Exception:
            print("worker: update_unavailable", flush=True)

    def health(self, state):
        target = os.environ.get("BROS_READY_FILE")
        if not target or os.environ.get("BROS_MANAGED") != "1":
            return
        now = time.monotonic()
        if self.last_report and self.last_report[0] == state and now - self.last_report[1] < 12:
            return
        try:
            status = dict(
                pid=os.getpid(),
                version=VERSION,
                providers=list(self.providers.paths),
                state=state,
                at=time.time(),
                auto_update=self.auto_update,
            )
            with tempfile.NamedTemporaryFile(dir=Path(target).parent, delete=False) as fh:
                fh.write(json.dumps(status).encode())
            os.replace(fh.name, target)
            self.last_report = (state, now)
        except OSError:
            pass  # Never lose a lease because local status reporting failed.

    def poll(self):
        self.deliver()
        response = report_node(
            self.server,
            "poll",
            {"providers": list(self.providers.paths), "version": VERSION},
            auto_update=self.auto_update,
        )
        if "job" not in response:
            raise Unavailable
        self.health("idle" if response["job"] is None else "busy")
        if response["job"] is None:
            if response.get("quota_ticket"):
                from .quota import read_quota

                allowed = [k for k in self.providers.paths if k in ("codex", "agy")]
                try:
                    self.server.call(
                        "quota", dict(ticket=response["quota_ticket"], **read_quota(allowed))
                    )
                except Rejected as e:
                    if e.status != 409:
                        raise
                return True
            self.idle_update(response.get("update"))
            return False
        return self.process(response["job"])

    def serve(self, *, once=False):
        delay = 2
        while not self.stop.is_set():
            try:
                busy = self.poll()
                if once:
                    return
                delay = 2
                if not busy:
                    self.stop.wait(random.uniform(2, 4))
            except Unavailable:
                self.health("offline")
                if once:
                    raise
                if delay == 2:
                    print("worker: reconnecting", flush=True)
                self.stop.wait(delay + random.random())
                delay = min(30, delay * 2)
