"""Decides whether a workspace can answer a read: its run must exist, be finished and be readable.

The demo workspace always answers from its recorded run. Any other workspace answers only from
its own finished run. Anything else is an honest refusal: RUN_IN_PROGRESS while a job runs,
RUN_FAILED with the reason when the last run failed, and NOT_RUN when no run exists.
"""

from __future__ import annotations

from fastapi.responses import JSONResponse

from roadster.api import mock
from roadster.api.jobs import JobRegistry
from roadster.api.responses import error_response
from roadster.api.store import Store

DEMO_PROJECT_ID = mock.PROJECT.id
NOT_RUN_MESSAGE = "no processed run exists for this workspace yet; nothing is shown for it"


def blocked(repo: Store, registry: JobRegistry, project_id: str) -> JSONResponse | None:
    """None when the workspace has a run to read; otherwise the 409 the officer sees."""
    if project_id == DEMO_PROJECT_ID:
        return None
    if registry.active(project_id) is not None:
        return error_response(
            409,
            "RUN_IN_PROGRESS",
            "a job is running for this workspace; its results appear when it finishes",
        )
    state = repo.workspace_state(project_id)
    if state.view is not None:
        return None
    if state.error is not None:
        return error_response(409, "RUN_FAILED", state.error.get("message", "the run failed"))
    return error_response(409, "NOT_RUN", NOT_RUN_MESSAGE)
