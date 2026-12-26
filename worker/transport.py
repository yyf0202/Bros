"""Small bounded JSON transport. No environment proxies, redirects or automatic retries."""

import http.client
import ipaddress
import json
import os
import re
import ssl
from urllib.parse import urlsplit


class Unavailable(Exception):
    """Transient failure. Do not log the remote response or raw exception."""


class Rejected(Exception):
    def __init__(self, status):
        self.status = status


def origin(url, *, with_path=False):
    if not isinstance(url, str) or not url.isascii() or re.search(r"[\x00-\x20\x7f\\%#?@]", url):
        raise ValueError("invalid_url")
    u = urlsplit(url)
    if (
        u.scheme not in ("http", "https")
        or not u.hostname
        or not re.fullmatch(r"[A-Za-z0-9.-]+(?::[0-9]+)?|\[[0-9a-fA-F:]+\](?::[0-9]+)?", u.netloc)
    ):
        raise ValueError("invalid_url")
    host = u.hostname
    if u.scheme == "http":
        if host == "localhost":
            host = "127.0.0.1"  # Never rely on DNS to select a plaintext peer.
        if not ipaddress.ip_address(host).is_loopback:
            raise ValueError("tls_required")
    if u.port == 0 or (not with_path and u.path not in ("", "/")):
        raise ValueError("invalid_url")
    if ":" in host:
        host = "[" + host + "]"
    return f"{u.scheme}://{host}" + (f":{u.port}" if u.port else "")


def post(base, path, payload, token="", *, timeout=3, limit=1_048_576, tls_context=None):
    endpoint = urlsplit(base)
    headers = {"Content-Type": "application/json", "Accept": "application/json"}
    if token:
        headers["Authorization"] = "Bearer " + token
    if endpoint.scheme == "https":
        conn = http.client.HTTPSConnection(
            endpoint.hostname,
            endpoint.port,
            timeout=timeout,
            context=tls_context if tls_context is not None else ssl.create_default_context(),
        )
    else:
        conn = http.client.HTTPConnection(endpoint.hostname, endpoint.port, timeout=timeout)
    try:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        conn.request("POST", path, body, headers)
        with conn.getresponse() as response:
            if response.status in (408, 425, 429) or response.status >= 500:
                raise Unavailable
            if not 200 <= response.status < 300:
                raise Rejected(response.status)
            data = response.read(limit + 1)
            if len(data) > limit:
                raise Unavailable
            result = json.loads(data.decode("utf-8"))
            if not isinstance(result, dict):
                raise Unavailable
            return result
    except (OSError, http.client.HTTPException, ValueError, RecursionError, OverflowError):
        raise Unavailable from None
    finally:
        conn.close()


class Server:
    def __init__(self, url, *, ca_file=None):
        self.url = origin(url)
        self.token = ""
        self._tls = None
        if ca_file is not None:
            if not self.url.startswith("https://"):
                raise ValueError("tls_required")
            try:
                self._tls = ssl.create_default_context(cafile=os.path.expanduser(ca_file))
            except (OSError, ValueError):
                raise ValueError("invalid_ca_file") from None

    def call(self, action, data):
        if action not in {"pair", "poll", "beat", "finish", "quota", "check"}:
            raise ValueError("bad_action")
        return post(
            self.url,
            "/api/worker/" + action,
            data,
            "" if action == "pair" else self.token,
            tls_context=self._tls,
        )


def report_node(server, action, payload, *, auto_update):
    """v0.1.0 rejects extra fields with 422 before pairing or claiming a job."""
    if action not in {"pair", "poll"}:
        raise ValueError("bad_action")
    extended = dict(
        payload, auto_update=bool(auto_update), managed=os.environ.get("BROS_MANAGED") == "1"
    )
    try:
        return server.call(action, extended)
    except Rejected as exc:
        if exc.status != 422:
            raise
    # Never repeat an uncertain or successful operation, including a lost response.
    return server.call(action, payload)


# Isolated process for *explicitly configured* OpenAI-compatible Chat Completions.
# Its parent controls cancellation with the same deadline and process group as a CLI.
def _api_main():
    import sys

    try:
        req = json.loads(sys.stdin.buffer.read(1_048_576))
        endpoint = req["endpoint"]
        base = origin(endpoint, with_path=True)
        response = post(
            base,
            urlsplit(endpoint).path,
            {
                "model": req["model"],
                "messages": [{"role": "user", "content": req["prompt"]}],
                "stream": False,
            },
            req.get("key", ""),
            timeout=req["timeout_s"],
        )
        message = response["choices"][0]["message"]
        text = message["content"]
        if message.get("tool_calls") or message.get("function_call") or not isinstance(text, str):
            return 1
        sys.stdout.buffer.write(text.encode("utf-8"))
        return 0
    except Exception:
        return 1


if __name__ == "__main__":
    raise SystemExit(_api_main())
