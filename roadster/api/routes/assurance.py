"""GET /api/assurance/detail: serves the full recorded scoreboard detail, or `not run`.

The contract endpoint /api/assurance/scoreboard is served from `repo.scoreboard()` and
carries only the ScoreboardResponse keys; this route exposes the detail file with its
server-computed `accuracy_state`.
"""

from __future__ import annotations

import json
from typing import Any

from fastapi import APIRouter, HTTPException, Request, Response
from roadster.api import mock
from roadster.api.gate import blocked
from roadster.assure.paths import guard_path
from roadster.assure.runner import DEFAULT_FINDINGS, DEFAULT_MANIFEST, DEFAULT_OUT, SCOREBOARD_FILE
from roadster.assure.state import INVALID_ARTIFACT, UNSCORED, accuracy_state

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


def _invalid_payload() -> dict[str, Any]:
    return {**_not_run_payload(), "status": "invalid"}


def read_detail() -> dict[str, Any]:
    path = guard_path(DEFAULT_OUT / SCOREBOARD_FILE)
    if not path.is_file():
        return {**_not_run_payload(), "accuracy_state": UNSCORED}
    try:
        run = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {**_invalid_payload(), "accuracy_state": INVALID_ARTIFACT}
    state = accuracy_state(
        run, findings=guard_path(DEFAULT_FINDINGS), manifest=guard_path(DEFAULT_MANIFEST)
    )
    if state == INVALID_ARTIFACT:
        return {**_invalid_payload(), "accuracy_state": state}
    return {**run, "accuracy_state": state}


@router.get("/api/assurance/detail")
def get_scoreboard_detail(
    request: Request,
    response: Response,
    run_id: str | None = None,
    project_id: str | None = None,
) -> Any:
    response.headers["X-Roadster-Mode"] = "SYNTHETIC"
    if project_id is not None and project_id != mock.PROJECT.id:
        repo = request.app.state.store
        if repo.project(project_id) is None:
            raise HTTPException(status_code=404, detail=f"unknown project {project_id}")
        refused = blocked(repo, request.app.state.jobs, project_id)
        if refused is not None:
            return refused
        detail = repo.workspace_view(project_id).assurance
    else:
        detail = read_detail()
    if run_id is not None and detail.get("run_id") != run_id:
        raise HTTPException(status_code=409, detail="Inconsistent assurance run_id")
    return detail
