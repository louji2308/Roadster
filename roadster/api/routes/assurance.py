"""GET /api/assurance/scoreboard: serves the last recorded scoreboard, or `not run`."""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, Response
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


@router.get("/api/assurance/scoreboard")
def get_scoreboard(response: Response) -> dict[str, Any]:
    path = guard_path(DEFAULT_OUT / SCOREBOARD_FILE)
    response.headers["X-Roadster-Mode"] = "SYNTHETIC"
    if not path.is_file():
        return _not_run_payload()
    return json.loads(path.read_text(encoding="utf-8"))
