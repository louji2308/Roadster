"""Accuracy state of the recorded assurance run, computed on the server.

The state is derived from the run file and the current artifact hashes. `API_ERROR` is
set only by the UI when a request fails; the server never produces it.
"""

from __future__ import annotations

import hashlib
import re
from pathlib import Path
from typing import Any

from contracts.models import ScoreboardResponse

from roadster.assure.scoreboard import NOT_RUN, contract_view

SCORED = "SCORED"
UNSCORED = "UNSCORED"
STALE = "STALE"
UNDEFINED = "UNDEFINED"
INVALID_ARTIFACT = "INVALID_ARTIFACT"
API_ERROR = "API_ERROR"

_RUN_ID = re.compile(r"^run-[0-9a-f]{12}$")
_SHA256 = re.compile(r"^[0-9a-f]{64}$")


def file_sha256(path: Path) -> str | None:
    if not path.is_file():
        return None
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _well_formed(run: Any) -> bool:
    if not isinstance(run, dict) or not isinstance(run.get("inputs"), dict):
        return False
    manifest_sha = run["inputs"].get("manifest_sha256")
    if not isinstance(manifest_sha, str) or not _SHA256.match(manifest_sha):
        return False
    run_id, accuracy = run.get("run_id"), run.get("accuracy")
    if (run_id is None) != (accuracy is None) or (run.get("status") == NOT_RUN) != (run_id is None):
        return False
    if run_id is not None and not (isinstance(run_id, str) and _RUN_ID.match(run_id)):
        return False
    try:
        ScoreboardResponse.model_validate(contract_view(run))
    except (KeyError, TypeError, ValueError):
        return False
    return True


def _stale(run: dict[str, Any], *, findings: Path, manifest: Path) -> bool:
    digest = file_sha256(findings)
    current_run_id = None if digest is None else f"run-{digest[:12]}"
    if current_run_id != run["run_id"]:
        return True
    return file_sha256(manifest) != run["inputs"]["manifest_sha256"]


def accuracy_state(run: Any, *, findings: Path, manifest: Path) -> str:
    """Classify a parsed run file. A missing or unparseable file is handled by the caller."""
    if not _well_formed(run):
        return INVALID_ARTIFACT
    if run["run_id"] is None:
        return UNSCORED
    if _stale(run, findings=findings, manifest=manifest):
        return STALE
    accuracy = run["accuracy"]
    if accuracy["sample_size"] == 0 or accuracy["precision"] is None or accuracy["recall"] is None:
        return UNDEFINED
    return SCORED
