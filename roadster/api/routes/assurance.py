"""GET /api/assurance/detail: serves the full recorded scoreboard detail, or `not run`.

The contract endpoint /api/assurance/scoreboard is served from `repo.scoreboard()` and
carries only the ScoreboardResponse keys; this route exposes the detail file unchanged.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Response
from roadster.assure.paths import guard_path
from roadster.assure.runner import DEFAULT_OUT, SCOREBOARD_FILE

router = APIRouter()


def _not_run_payload() -> dict[str, Any]:
    return {
        "mode": "SYNTHETIC",
        "watermark": "SYNTHETIC",
        "status": "not run",
        "run_id": None,
        "accuracy": None,
        "coverage": [],
        "families": [],
        "misses": [],
        "hard_negatives": None,
    }


def read_detail() -> dict[str, Any]:
    path = guard_path(DEFAULT_OUT / SCOREBOARD_FILE)
    if not path.is_file():
        return _not_run_payload()
    return json.loads(path.read_text(encoding="utf-8"))


@router.get("/api/assurance/detail")
def get_scoreboard_detail(response: Response, run_id: str | None = None) -> dict[str, Any]:
    response.headers["X-Roadster-Mode"] = "SYNTHETIC"
    detail = read_detail()
    if run_id is not None and detail.get("run_id") != run_id:
        raise HTTPException(status_code=409, detail="Inconsistent assurance run_id")
    return detail
