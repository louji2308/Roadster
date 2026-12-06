"""`roadster` command-line entry point (P0 stub)."""

from __future__ import annotations

import argparse
import platform
import sys
from pathlib import Path

from roadster import CONTRACTS_VERSION, REPO_ROOT, __version__
from roadster.sample_cli import SAMPLE_COMMANDS, add_sample_commands, run_sample_command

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
        print(f"mode {payload['mode']} · contracts {payload['contract_version']}", flush=True)
        print(f"api  {url}", flush=True)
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


def _synth(args: argparse.Namespace) -> int:
    """Render the synthetic package, or check the committed fixture reproduces."""
    import hashlib
    import json
    import tempfile

    from roadster import REPO_ROOT
    from roadster.synth.package import build_package
    from roadster.synth.variant import TRANSFORMS, variant_for

    if args.seed < 0:
        print("synth: --seed must be non-negative", file=sys.stderr)
        return 2
    variant = variant_for(args.metamorphic) if args.metamorphic else None

    if args.check:
        reference = (
            Path(args.out)
            if args.out
            else (REPO_ROOT / "fixtures" / "synthetic" / f"seed-{args.seed}")
        )
        if not (reference / "manifest.json").is_file():
            print(f"synth --check: no manifest in {reference}", file=sys.stderr)
            return 2
        with tempfile.TemporaryDirectory(prefix="roadster-synth-") as temp:
            result = build_package(
                seed=args.seed,
                out=temp,
                transform=args.metamorphic,
                **({"variant": variant} if variant else {}),
            )
            problems = _compare_package(reference, result.root)
        if problems:
            for problem in problems:
                print(f"MISMATCH {problem}", file=sys.stderr)
            return 1
        manifest = json.loads((reference / "manifest.json").read_text(encoding="utf-8"))
        print(
            f"synth check OK · seed {args.seed} · {manifest['counts']['documents']} documents"
            f" · {manifest['counts']['anchors']} anchors · {manifest['counts']['defects']} defects"
        )
        return 0

    out = Path(args.out) if args.out else REPO_ROOT / "fixtures" / "synthetic" / f"seed-{args.seed}"
    result = build_package(
        seed=args.seed,
        out=out,
        transform=args.metamorphic,
        **({"variant": variant} if variant else {}),
    )
    manifest = result.manifest
    print(f"synth seed {args.seed} ({manifest['split']}) -> {result.root}")
    print(
        f"  {manifest['counts']['documents']} documents · {manifest['counts']['pages']} pages"
        f" · {manifest['counts']['anchors']} anchors · {manifest['counts']['tables']} tables"
        f" · {manifest['counts']['defects']} defects (+{manifest['counts']['hard_negatives']}"
        f" hard negatives) · {manifest['counts']['injected_families']} defect families"
    )
    digest = hashlib.sha256((result.root / "manifest.json").read_bytes()).hexdigest()
    print(f"  manifest {digest[:16]} · {TRANSFORMS if args.metamorphic else 'canonical'}")
    return 0


def _compare_package(reference: Path, candidate: Path) -> list[str]:
    """Compare manifest content and every document hash; return human-readable problems."""
    import hashlib
    import json

    problems: list[str] = []
    reference_manifest = json.loads((reference / "manifest.json").read_text(encoding="utf-8"))
    candidate_manifest = json.loads((candidate / "manifest.json").read_text(encoding="utf-8"))
    if reference_manifest != candidate_manifest:
        for key in reference_manifest:
            if reference_manifest[key] != candidate_manifest.get(key):
                problems.append(f"manifest field {key!r} differs from the committed fixture")
    for document in reference_manifest["documents"]:
        for label, root in (("committed fixture", reference), ("rebuild", candidate)):
            path = root / document["path"]
            if not path.is_file():
                problems.append(f"missing {label} document {document['path']}")
                continue
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            if digest != document["sha256"]:
                problems.append(f"{label} {document['path']} bytes differ from its manifest")
    return problems


def _assure(args: argparse.Namespace) -> int:
    """Write the scoreboard and coverage JSON; refuses sample and Demo paths."""
    from roadster.assure import ForbiddenPathError, run_assurance

    kwargs = {
        key: value
        for key, value in (
            ("findings", args.findings),
            ("manifest", args.manifest),
            ("extraction", args.extraction),
            ("out", args.out),
        )
        if value is not None
    }
    try:
        result = run_assurance(**kwargs)
    except ForbiddenPathError as error:
        print(f"assure: {error}", file=sys.stderr)
        return 2
    board = result.scoreboard
    print(f"assure scoreboard {board['status']} · run {board['run_id'] or 'none'}")
    if board["overall"] is not None:
        rate = board["overall"]["precision"]
        value = "n/a" if rate is None else f"{rate['value']:.4f}"
        mapped = board["overall"]["mapped_raised"]
        print(
            f"assure headline precision {value} ({board['overall']['anchored_raised']}/{mapped} mapped raised)"
        )
        print(
            f"assure advisory {board['advisory']['count']} {board['advisory']['label']} (no defect family, not in precision)"
        )
    print(f"assure coverage {result.coverage['status']} -> {result.out}")
    return 0


def _run(args: argparse.Namespace) -> int:
    """Run ingest → extract → ledger → engines → skeptic on one synthetic seed."""

    from roadster.pipeline import run_pipeline

    if args.seed < 0:
        print("run: --seed must be non-negative", file=sys.stderr)
        return 2
    try:
        result = run_pipeline(seed=args.seed)
    except FileNotFoundError as exc:
        print(f"run: {exc}", file=sys.stderr)
        return 2
    counts = result.counts
    print(f"run seed {args.seed} -> {result.findings_path}")
    print(
        f"  {counts['documents']} documents · {counts['documents_read']} read"
        f" · {counts['documents_abstained']} abstained"
    )
    print(
        f"  {counts['claims']} claims · {counts['claims_empty']} empty"
        f" · {counts['candidates']} candidates · {counts['findings']} findings"
    )
    print("  steps " + " ".join(f"{name}={state}" for name, state in result.steps.items()))
    for note in result.notes:
        print(f"  note {note}")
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

    from roadster.synth.variant import TRANSFORMS

    assure = sub.add_parser("assure", help="write the scoreboard and coverage JSON")
    assure.add_argument("--findings", default=None, help="findings JSON list from a recorded run")
    assure.add_argument("--manifest", default=None, help="synthetic manifest to score against")
    assure.add_argument("--extraction", default=None, help="extraction records JSON")
    assure.add_argument("--out", default=None, help="output directory")

    run = sub.add_parser("run", help="run the pipeline end to end on a synthetic seed")
    run.add_argument("--seed", type=int, default=0)

    synth = sub.add_parser("synth", help="render the deterministic synthetic package")
    synth.add_argument("--seed", type=int, default=0)
    synth.add_argument("--out", default=None, help="output directory")
    synth.add_argument(
        "--metamorphic",
        choices=list(TRANSFORMS),
        default=None,
        help="render a presentation-only variant",
    )
    synth.add_argument(
        "--check", action="store_true", help="verify the committed fixture reproduces byte for byte"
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
    if args.command == "demo":
        return _demo(args.host, args.port)
    if args.command == "synth":
        return _synth(args)
    if args.command == "assure":
        return _assure(args)

    if args.command == "run":
        return _run(args)
    build_parser().print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
