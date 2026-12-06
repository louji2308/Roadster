"""Run assurance: write artifacts/assure/scoreboard.json and coverage.json."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from roadster import REPO_ROOT
from roadster.assure.coverage import build_coverage, coverage_records
from roadster.assure.paths import guard_path
from roadster.assure.scoreboard import build_scoreboard

DEFAULT_MANIFEST = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"
DEFAULT_FINDINGS = REPO_ROOT / "artifacts" / "e2e" / "findings.json"
DEFAULT_EXTRACTION = REPO_ROOT / "artifacts" / "e2e" / "extraction.json"
DEFAULT_OUT = REPO_ROOT / "artifacts" / "assure"
SCOREBOARD_FILE = "scoreboard.json"
COVERAGE_FILE = "coverage.json"


@dataclass(frozen=True)
class AssuranceResult:
    scoreboard: dict[str, Any]
    coverage: dict[str, Any]
    out: Path


def _read_json(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


def _findings_list(payload: Any) -> list[dict[str, Any]]:
    if isinstance(payload, dict):
        payload = payload.get("findings", [])
    if not isinstance(payload, list):
        raise ValueError("findings file must hold a JSON list of findings")
    return payload


def run_assurance(
    *,
    findings: str | Path = DEFAULT_FINDINGS,
    manifest: str | Path = DEFAULT_MANIFEST,
    extraction: str | Path = DEFAULT_EXTRACTION,
    out: str | Path = DEFAULT_OUT,
) -> AssuranceResult:
    findings_path = guard_path(findings)
    manifest_path = guard_path(manifest)
    extraction_path = guard_path(extraction)
    out_dir = guard_path(out)

    manifest_data = _read_json(manifest_path)
    run_id: str | None = None
    findings_data: list[dict[str, Any]] | None = None
    if findings_path.is_file():
        digest = hashlib.sha256(findings_path.read_bytes()).hexdigest()
        run_id = f"run-{digest[:12]}"
        findings_data = _findings_list(_read_json(findings_path))

    extraction_data = _read_json(extraction_path) if extraction_path.is_file() else None
    coverage = build_coverage(extraction_data)
    scoreboard = build_scoreboard(
        manifest_data,
        findings_data,
        run_id=run_id,
        coverage=coverage_records(coverage),
    )
    scoreboard["inputs"] = {
        "manifest_sha256": hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
        "findings": "present" if findings_data is not None else "absent",
        "extraction": "present" if extraction_data is not None else "absent",
    }

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / SCOREBOARD_FILE).write_text(json.dumps(scoreboard, indent=2) + "\n", "utf-8")
    (out_dir / COVERAGE_FILE).write_text(json.dumps(coverage, indent=2) + "\n", "utf-8")
    return AssuranceResult(scoreboard=scoreboard, coverage=coverage, out=out_dir)
