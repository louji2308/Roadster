"""`roadster` command-line entry point: environment check, local API, and a real run on a folder."""

from __future__ import annotations

import argparse
import platform
import sys
from pathlib import Path

from roadster import CONTRACTS_VERSION, REPO_ROOT, __version__
from roadster.sample_cli import SAMPLE_COMMANDS, add_sample_commands, run_sample_command

PROG = "roadster"
DEFAULT_WORKSPACE = REPO_ROOT / ".private" / "cli-workspaces"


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


def _run(args: argparse.Namespace) -> int:
    """Stage a folder as a workspace package and run the pipeline on it, as the API does."""
    from contracts.models import Mode, Project

    from roadster.workspace.errors import WorkspaceError
    from roadster.workspace.limits import limits_from_env
    from roadster.workspace.packages import store_folder
    from roadster.workspace.run import run_workspace

    source = Path(args.package).expanduser().resolve()
    if not source.is_dir():
        print(f"run: {source} is not a folder", file=sys.stderr)
        return 2
    workspace = Path(args.workspace).expanduser().resolve() / args.project
    project = Project(id=args.project, code=args.project, mode=Mode.REAL)
    try:
        store_folder(workspace, source, args.project, limits_from_env(), source_kind="LOCAL_FOLDER")
        counts = run_workspace(
            workspace, project, lambda step, percent: print(f"  {step} {percent:.0f}%")
        )
    except WorkspaceError as exc:
        print(f"run: {exc.code}: {exc.message}", file=sys.stderr)
        return 2
    print(f"run {args.project} -> {workspace}")
    for key in sorted(counts):
        print(f"  {key} {counts[key]}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog=PROG, description="Roadster officer-review tooling")
    parser.add_argument("--version", action="version", version=f"{PROG} {__version__}")
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("doctor", help="check the local environment")
    serve = sub.add_parser("serve", help="run the local API")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=8000)

    run = sub.add_parser("run", help="run the pipeline on a folder of a real DPR package")
    run.add_argument("--package", required=True, help="folder with the package's documents")
    run.add_argument("--project", required=True, help="project id for the workspace")
    run.add_argument(
        "--workspace",
        default=str(DEFAULT_WORKSPACE),
        help="folder that holds the workspaces (default: .private/cli-workspaces)",
    )

    add_sample_commands(sub)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.command in SAMPLE_COMMANDS:
        return run_sample_command(args.command)
    if args.command == "doctor":
        return _doctor()
    if args.command == "serve":
        return _serve(args.host, args.port)
    if args.command == "run":
        return _run(args)
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
