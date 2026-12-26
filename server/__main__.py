import argparse
import os
from pathlib import Path

import uvicorn

from .app import create_app


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description="Bros personal server")
    parser.add_argument("--state", type=Path, default=Path.home() / ".bros/server")
    parser.add_argument("--port", type=int, default=48742)
    parser.add_argument(
        "--worker-only", action="store_true", help="Only expose authenticated node ingress and pairing"
    )
    parser.add_argument(
        "--auto-update",
        action="store_true",
        help="Install signed client releases and advertise worker updates",
    )
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("invalid port")
    app = create_app(args.state.expanduser(), worker_only=args.worker_only, updates=args.auto_update)
    uvicorn.run(
        app, host="127.0.0.1", port=args.port, access_log=False, proxy_headers=False, server_header=False
    )


if __name__ == "__main__":
    main()
