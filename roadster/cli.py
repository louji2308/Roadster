"""`roadster` command-line entry point: environment check, local API, and a real run on a folder."""

from __future__ import annotations

import argparse
import platform
import sys
from datetime import date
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


def _confirmed_types(path: Path) -> dict[str, str] | None:
    """Read a confirmed-type file: a JSON object of package path to document type.

    Returns None when the file cannot be read or a type is not in the contract, so a bad file is
    refused instead of silently running on guessed types (P3-20).
    """
    import json

    from contracts.models import DocType

    try:
        payload = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        print(f"run: cannot read {path}: {exc}", file=sys.stderr)
        return None
    if not isinstance(payload, dict):
        print(f"run: {path} must hold an object of path to type", file=sys.stderr)
        return None
    types: dict[str, str] = {}
    for relative, value in payload.items():
        try:
            types[str(relative)] = DocType(value).value
        except ValueError:
            allowed = ", ".join(member.value for member in DocType)
            print(f"run: {relative} has unknown type {value!r}; allowed: {allowed}", file=sys.stderr)
            return None
    return types


def _run(args: argparse.Namespace) -> int:
    """Stage a folder as a workspace package and run the pipeline on it, as the API does."""
    from contracts.models import Mode, Project

    from roadster.pipeline.cache import write_json
    from roadster.workspace.errors import WorkspaceError
    from roadster.workspace.limits import limits_from_env
    from roadster.workspace.packages import PACKAGE_TYPES_FILE, store_folder
    from roadster.workspace.run import run_workspace

    source = Path(args.package).expanduser().resolve()
    if not source.is_dir():
        print(f"run: {source} is not a folder", file=sys.stderr)
        return 2
    types = None
    if args.types:
        types = _confirmed_types(Path(args.types).expanduser().resolve())
        if types is None:
            return 2
    try:
        bid_date = _officer_bid_date(args.bid_date)
    except ValueError:
        print(f"run: --bid-date {args.bid_date} is not a YYYY-MM-DD date", file=sys.stderr)
        return 2
    workspace = Path(args.workspace).expanduser().resolve() / args.project
    project = Project(id=args.project, code=args.project, mode=Mode.REAL, bid_date=bid_date)
    try:
        manifest = store_folder(
            workspace, source, args.project, limits_from_env(), source_kind="LOCAL_FOLDER"
        )
        if types is not None:
            known = {item.path for item in manifest.files}
            for relative in types:
                if relative not in known:
                    print(
                        f"run: {relative} is not a file in the package; its type was ignored",
                        file=sys.stderr,
                    )
            write_json(
                workspace / PACKAGE_TYPES_FILE,
                {key: value for key, value in sorted(types.items()) if key in known},
            )
        _write_type_suggestions(workspace, source, manifest, types or {})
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
    run.add_argument(
        "--bid-date",
        help="officer-supplied bid date, YYYY-MM-DD. The edition and limit checks need it; without "
        "it they abstain and say so in the coverage record. Never estimated by the system.",
    )
    run.add_argument(
        "--types",
        help="JSON file of officer-confirmed types, {package path: TYPE}; without it a CLI run uses "
        "the filename suggestion only",
    )

    add_sample_commands(sub)
    return parser


TYPE_SUGGESTIONS_FILE = "type-suggestions.json"


def _write_type_suggestions(workspace: Path, source: Path, manifest: object, confirmed: dict) -> None:
    """Suggest a type for each file the name left as OTHER (P10-02). A suggestion is never a type.

    The file is written beside the run and printed; the officer confirms or changes it at intake.
    An officer-confirmed type (`confirmed`) is never suggested over.
    """
    from roadster.pipeline.cache import write_json
    from roadster.workspace.content_type import suggest_type

    suggestions = {}
    for item in manifest.files:  # type: ignore[attr-defined]
        if item.document_type is not None and item.document_type.value != "OTHER":
            continue
        if item.path in confirmed:
            continue
        result = suggest_type(source / item.path)
        suggestions[item.path] = {
            "suggested": result.suggested.value if result.suggested else None,
            "reason": result.reason,
        }
    write_json(workspace / TYPE_SUGGESTIONS_FILE, suggestions)
    for path, item in sorted(suggestions.items()):
        if item["suggested"]:
            print(f"suggest: {path} looks like {item['suggested']} ({item['reason']}); confirm it at intake")


def _officer_bid_date(text: str | None) -> date | None:
    """The officer-supplied bid date, or None when not given. Raises ValueError on a bad date."""
    return None if text is None else date.fromisoformat(text)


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
