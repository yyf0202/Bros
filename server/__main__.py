import argparse
import os
from pathlib import Path

import uvicorn

from service.tls import join_info, local_address
from service.tunnel import ssh_info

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
    parser.add_argument(
        "--tls-host", help="Private IPv4 address for a dedicated worker-only TLS listener"
    )
    parser.add_argument("--advertise", help="Advertise a provisioned TLS worker address in the owner UI")
    parser.add_argument("--tls-port", type=int, default=48745)
    parser.add_argument("--ssh-info", action="store_true")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("invalid port")
    directory = args.state.expanduser()
    host = "127.0.0.1"
    tls = {}
    join = None
    if args.tls_host:
        if not args.worker_only:
            parser.error("TLS listener only accepts worker routes")
        host = local_address(args.tls_host)
        tls = dict(
            ssl_certfile=str(directory / "tls/hub.pem"), ssl_keyfile=str(directory / "tls/hub.key")
        )
    if args.advertise and not args.worker_only:
        join = join_info(args.advertise, args.tls_port, directory / "tls/hub.pem")
    if args.ssh_info and not args.worker_only:
        join = ssh_info(directory / "tls/hub.pem", args.tls_port)
    app = create_app(
        directory, worker_only=args.worker_only, updates=args.auto_update, join=join, lan=bool(tls)
    )
    uvicorn.run(
        app, host=host, port=args.port, access_log=False, proxy_headers=False, server_header=False, **tls
    )


if __name__ == "__main__":
    main()
