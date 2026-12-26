"""Run end to end in a private temporary store. No model requests unless explicitly selected."""

import argparse
import contextlib
import json
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[1]


@contextlib.contextmanager
def process(*args):
    child = subprocess.Popen([sys.executable, "-m", *args], cwd=ROOT, stdin=subprocess.PIPE)
    try:
        yield child
    finally:
        if child.poll() is None:
            child.terminate()
            try:
                child.wait(timeout=10)
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


def wait_for(fn, seconds=20):
    until = time.monotonic() + seconds
    while time.monotonic() < until:
        try:
            value = fn()
            if value:
                return value
        except HTTPError:
            raise
        except URLError:
            pass
        time.sleep(0.25)
    raise TimeoutError("No response before deadline")


def run(live):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]

    client = build_opener(ProxyHandler({}))

    def api(route="state", data=None):
        req = Request(
            f"http://127.0.0.1:{port}/api/" + route,
            data=None if data is None else json.dumps(data).encode(),
            headers={"X-Bros": "1", "Content-Type": "application/json"},
        )
        with client.open(req, timeout=5) as r:
            return json.load(r)

    with tempfile.TemporaryDirectory(prefix="bros-check-") as tmp, contextlib.ExitStack() as stack:
        base = Path(tmp)
        server = stack.enter_context(
            process("server", "--port", str(port), "--state", str(base / "hub"))
        )
        wait_for(api)
        with socket.socket() as listener:
            listener.bind(("127.0.0.1", 0))
            node_port = listener.getsockname()[1]
        ingress = stack.enter_context(
            process("server", "--port", str(node_port), "--state", str(base / "hub"), "--worker-only")
        )

        def ready():
            try:
                with client.open(f"http://127.0.0.1:{node_port}/api/state", timeout=3):
                    raise AssertionError("Owner state leaked through ingress")
            except HTTPError as error:
                return error.code == 404 and ingress.poll() is None

        wait_for(ready)
        for label in ("desk", "mobile"):
            code = api("nodes/pair", {})["code"]
            cli = "local" + ("," + live if live and label == "desk" else "")
            w = stack.enter_context(
                process(
                    "worker",
                    "--server",
                    f"http://127.0.0.1:{port if label == 'desk' else node_port}",
                    "--state",
                    str(base / label),
                    "--pair-stdin",
                    "--name",
                    label,
                    "--providers",
                    cli,
                )
            )
            w.stdin.write(code.encode() + b"\n")
            w.stdin.close()
        nodes = wait_for(
            lambda: {n["name"]: n for n in api()["nodes"]} if len(api()["nodes"]) == 2 else None
        )
        assert server.poll() is None
        project = api("projects", {"name": "One", "team": ["he", "zhou"]})["id"]
        api("memories", dict(scope="private", bot_id="he", text="MUST_NOT_LEAK"))
        api("memories", dict(scope="project", project_id=project, text="MINT"))
        thread = api("threads", dict(project_id=project, title="Harness test", bot_id="he"))["id"]

        def post(t, node, p, **extra):
            return api(
                "threads/" + t + "/send",
                dict(
                    node_id=nodes[node]["id"], bot_id="he", provider=p, request_id=uuid4().hex, **extra
                ),
            )["id"]

        rid = post(thread, "mobile", "local", text="PING", use_memory=True, reviewer_id="zhou")

        def done():
            runs = api()["runs"]
            return runs if len(runs) == 2 and all(r["status"] == "succeeded" for r in runs) else None

        runs = wait_for(done, 30)
        assert all(r["node_id"] == nodes["mobile"]["id"] for r in runs)
        assert any(r["parent_id"] == rid and r["bot_id"] == "zhou" for r in runs)
        result = api("threads/" + thread)["messages"]
        assert len(result) == 3 and "MINT" in result[1]["text"] and "MUST_NOT_LEAK" not in str(result)
        print("PASS · 2 workers, selected node, scoped memory, 1 review, 3 messages", flush=True)
        if live:
            if live not in nodes["desk"]["providers"]:
                raise RuntimeError("Adapter not installed")
            tid = api("threads", dict(title="Transport check", bot_id="he"))["id"]
            start = time.monotonic()
            rid = post(tid, "desk", live, text="仅做连通性测试。不要使用工具，仅回复一行 BROSLINK_OK")
            try:
                r = wait_for(
                    lambda: next(
                        (
                            x
                            for x in api()["runs"]
                            if x["id"] == rid and x["status"] not in ("queued", "running")
                        ),
                        None,
                    ),
                    300,
                )
            except TimeoutError:
                api("runs/" + rid + "/cancel", {})
                time.sleep(6)
                raise
            reply = api("threads/" + tid)["messages"][-1]
            ok = (
                r["status"] == "succeeded"
                and reply["role"] == "assistant"
                and "BROSLINK_OK" in reply["text"]
            )
            print(
                "PASS" if ok else "FAIL",
                live,
                r["status"],
                r["error"],
                round(time.monotonic() - start, 1),
                "s",
            )
            if not ok:
                raise SystemExit(1)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--live",
        choices=["agy", "codex", "kimi"],
        help="Use the selected logged-in CLI for one synthetic prompt",
    )
    run(parser.parse_args().live)
