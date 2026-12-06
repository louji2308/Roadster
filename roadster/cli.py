"""`roadster` command-line entry point (P0 stub)."""

from __future__ import annotations

import argparse
import platform
import sys

from roadster import CONTRACTS_VERSION, REPO_ROOT, __version__

PROG = "roadster"


def _doctor() -> int:
    """Print environment facts; exit non-zero when a hard requirement fails."""
    print(f"python      {platform.python_version()}")
    print(f"roadster    {__version__}")
    print(f"contracts   {CONTRACTS_VERSION}")
    print(f"repo        {REPO_ROOT}")

    problems: list[str] = []
    for module in ("fastapi", "pydantic", "yaml", "jsonschema"):
        try:
            __import__(module)
        except ImportError:
            problems.append(f"missing dependency: {module}")

    for name in ("contracts/models.py", "contracts/openapi.yaml"):
        if not (REPO_ROOT / name).is_file():
            problems.append(f"missing contract file: {name}")

    if problems:
        for problem in problems:
            print(f"FAIL {problem}", file=sys.stderr)
        return 1
    print("OK")
    return 0


def _serve(host: str, port: int) -> int:
    import uvicorn

    uvicorn.run("roadster.api.app:app", host=host, port=port, log_level="info")
    return 0


def _demo(host: str, port: int) -> int:
    """Boot the API, print `/api/meta`, then stay up until interrupted."""
    import json
    import threading
    import time
    import urllib.request

    import uvicorn

    server = uvicorn.Server(
        uvicorn.Config("roadster.api.app:app", host=host, port=port, log_level="warning")
    )
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()

    url = f"http://{host}:{port}/api/meta"
    for _ in range(50):
        try:
            with urllib.request.urlopen(url, timeout=1) as response:
                payload = json.load(response)
        except OSError:
            time.sleep(0.2)
            continue
        print(f"mode {payload['mode']} · contracts {payload['contract_version']}")
        print(f"api  {url}")
        break
    else:
        print("demo: API did not become ready", file=sys.stderr)
        return 1

    print("demo running — Ctrl-C to stop")
    try:
        while thread.is_alive():
            time.sleep(0.5)
    except KeyboardInterrupt:
        server.should_exit = True
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=PROG, description="Roadster officer-review tooling")
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("doctor", help="check the local environment")
    serve = sub.add_parser("serve", help="run the local API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)
    demo = sub.add_parser("demo", help="boot the API and print /api/meta")
    demo.add_argument("--host", default="127.0.0.1")
    demo.add_argument("--port", type=int, default=8000)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command == "doctor":
        return _doctor()
    if args.command == "serve":
        return _serve(args.host, args.port)
    if args.command == "demo":
        return _demo(args.host, args.port)
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
