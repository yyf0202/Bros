"""Run this package with python3 -m worker. No imports start inference."""

import argparse
import getpass
import os
import signal
import socket
import sys
import threading
from pathlib import Path

from . import VERSION
from .providers import Providers
from .runtime import Worker
from .state import existing_auth, open_state, private_json, validate_auth, write_auth
from .transport import Rejected, Server, Unavailable, report_node


def parse_args(argv):
    parser = argparse.ArgumentParser(prog="python3 -m worker", allow_abbrev=False)
    parser.add_argument("--version", action="version", version=VERSION)
    parser.add_argument(
        "--server", default="http://127.0.0.1:48742", help="HTTPS origin or loopback HTTP"
    )
    parser.add_argument("--ca-file", type=Path, help="Trusted PEM for this HTTPS server only")
    parser.add_argument(
        "--state",
        type=Path,
        default=Path.home() / ".bros" / "worker",
        help="Private 0700 state directory",
    )
    parser.add_argument("--name", default=socket.gethostname().split(".")[0] or "Worker")
    parser.add_argument("--providers", default="local", help="Comma-separated local,codex,agy,kimi,api")
    parser.add_argument("--api-config", type=Path, help="0600 JSON with endpoint, model and key")
    parser.add_argument("--allow-model", action="append", default=[], metavar="PROVIDER=MODEL")
    parser.add_argument("--pair-stdin", action="store_true", help="Read one code only if not paired yet")
    parser.add_argument(
        "--auto-update", action="store_true", help="Check the trusted updater while idle"
    )
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument(
        "--pair-only",
        action="store_true",
        help="Pair or verify the existing pairing, then exit without polling",
    )
    mode.add_argument("--check", action="store_true", help="Only check local CLI flags. No model calls")
    parser.add_argument("--once", action="store_true", help="Poll once, then exit")
    return parser.parse_args(argv)


def check_pairing(server, auth):
    server.token = auth["token"]
    try:
        reply = server.call("check", {})
    except Rejected as exc:
        if exc.status != 404:
            raise
        print("worker: pairing_check_unsupported", file=sys.stderr)
        return
    if reply.get("ok") is not True or reply.get("node_id") != auth["node_id"]:
        raise ValueError("invalid_credentials")


def pair(server, auth_path, args, providers):
    if auth_path.exists():
        auth = validate_auth(private_json(auth_path), server.url)
        if args.pair_only:
            check_pairing(server, auth)
            return
    else:
        if not args.pair_stdin:
            raise ValueError("pair_stdin_required")
        if sys.stdin.isatty():
            code = getpass.getpass("Pairing code: ").strip()
        else:
            code = sys.stdin.readline(1025).strip()
        if not code or len(code) > 512:
            raise ValueError("invalid_pairing_code")
        if not 1 <= len(args.name.strip()) <= 64 or not args.name.isprintable():
            raise ValueError("invalid_name")
        data = report_node(
            server,
            "pair",
            {
                "code": code,
                "name": args.name.strip(),
                "providers": list(providers.paths),
                "version": VERSION,
            },
            auto_update=args.auto_update,
        )
        auth = validate_auth(
            {"server": server.url, "node_id": data.get("node_id"), "token": data.get("token")},
            server.url,
        )
        write_auth(auth_path, auth)
    server.token = auth["token"]


def configure_file_limit():
    # macOS launchd defaults to 256. Native CLIs may exhaust that while opening
    # their project watchers and IPC sockets. Raise only this process's soft limit.
    if sys.platform != "darwin" or os.getenv("BROS_MANAGED") != "1":
        return
    import resource

    soft, hard = resource.getrlimit(resource.RLIMIT_NOFILE)
    desired = 8192 if hard == resource.RLIM_INFINITY else min(8192, hard)
    if soft != resource.RLIM_INFINITY and soft < desired:
        try:
            resource.setrlimit(resource.RLIMIT_NOFILE, (desired, hard))
        except (OSError, ValueError):
            print("worker: low_file_limit", file=sys.stderr)


def main(argv=None):
    os.umask(0o077)
    configure_file_limit()
    argv = sys.argv[1:] if argv is None else argv
    if "--auto-update" in argv and "--pair-only" not in argv:
        try:
            from updater import resume_worker

            resume_worker()
        except Exception:
            print("worker: update_unavailable", file=sys.stderr)
    args = parse_args(argv)
    try:
        server = Server(args.server, ca_file=args.ca_file)
        if args.pair_only:
            auth = existing_auth(args.state, server.url)
            if auth is not None:
                check_pairing(server, auth)
                return 0
        requested = [name.strip() for name in args.providers.split(",")]
        providers = Providers.discover(requested, args.allow_model, args.api_config)
        print(f"Bros worker {VERSION} | adapters: {','.join(providers.paths) or 'none'}", flush=True)
        for name in dict.fromkeys(requested):
            if name not in providers.paths:
                print(
                    f"worker: {name} unavailable (binary or required CLI flags missing)", file=sys.stderr
                )
        if not providers.paths:
            return 2
        if args.check:
            return 0
        stop = threading.Event()
        for sig in (signal.SIGTERM, signal.SIGINT):
            signal.signal(sig, lambda *_: stop.set())
        with open_state(args.state) as (auth_path, journal):
            pair(server, auth_path, args, providers)
            if args.pair_only:
                return 0
            Worker(server, journal, providers, stop, auto_update=args.auto_update).serve(once=args.once)
        return 0
    except Rejected as err:
        print(f"worker: server_rejected ({err.status})", file=sys.stderr)
    except Unavailable:
        print("worker: connection_unavailable", file=sys.stderr)
    except BlockingIOError:
        print("worker: state_in_use", file=sys.stderr)
    except ValueError as err:
        known = {
            "invalid_url",
            "tls_required",
            "invalid_ca_file",
            "unsafe_permissions",
            "wrong_server",
            "invalid_credentials",
            "pair_stdin_required",
            "invalid_pairing_code",
            "invalid_name",
            "bad_provider",
            "bad_allow_model",
            "missing_api_config",
            "api_endpoint",
            "api_model",
            "missing_api_key",
            "api_key",
        }
        print("worker:", str(err) if str(err) in known else "invalid_configuration", file=sys.stderr)
    except Exception:
        print("worker: local_error", file=sys.stderr)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
