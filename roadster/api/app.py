"""FastAPI application for the local-only Roadster officer workbench API.

Implements the frozen C3 surface in ``contracts/openapi.yaml`` against a synthetic mock
repository. Every response is serialised through the Pydantic contract models (decimals
stay strings) and carries the data mode, so the UI can watermark synthetic results.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Literal

from contracts.models import (
    ApiError,
    ChainageSpineResponse,
    CoverageResponse,
    EvidenceCell,
    EvidenceCellsResponse,
    FindingListResponse,
    HeaderMapRequest,
    HeaderMapResponse,
    ImportRequest,
    Mode,
    Project,
    ProjectListResponse,
    Review,
    ReviewResponse,
    RuleListResponse,
    RuleRestoreResponse,
    ScoreboardResponse,
    UnmappedHeader,
    UnmappedHeadersResponse,
)
from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from roadster import CONTRACTS_VERSION
from roadster.api import mock
from roadster.api.deploy import check_deployed_config, is_deployed
from roadster.api.jobs import JobRegistry
from roadster.api.png import evidence_png
from roadster.api.store import Store
from roadster.assure.scoreboard import contract_view
from roadster.assure.state import SCORED

MODE_ENV = "ROADSTER_MODE"
REVIEW_NOTICE = "MACHINE-GENERATED \u2014 FOR OFFICER REVIEW"
DEMO_PROJECT_ID = mock.PROJECT.id
NOT_RUN_MESSAGE = "no processed run exists for this workspace yet; nothing is shown for it"
IMPORT_NOT_IMPLEMENTED = (
    "the API does not read packages into a new workspace yet; nothing was imported "
    "and no findings were produced"
)
RUN_NOT_IMPLEMENTED = (
    "the API does not run the pipeline for a new workspace yet; no findings were produced"
)


def current_mode() -> str:
    """Return the data mode: from config, defaulting to SYNTHETIC; always SYNTHETIC when deployed."""
    if is_deployed():
        return "SYNTHETIC"
    mode = os.environ.get(MODE_ENV, "SYNTHETIC").upper()
    return mode if mode in {"REAL", "SYNTHETIC"} else "SYNTHETIC"


def _json(payload, mode: Mode, status_code: int = 200) -> JSONResponse:
    """Serialise a contract model without Float coercion (decimals stay exact strings)."""
    return JSONResponse(
        content=_payload(payload),
        status_code=status_code,
        headers={"X-Roadster-Mode": mode.value},
    )


def _payload(value):
    if hasattr(value, "model_dump_json"):
        return json.loads(value.model_dump_json())
    return value


def _error(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=ApiError(code=code, message=message).model_dump(mode="json"),
        headers={"X-Roadster-Mode": Mode.SYNTHETIC.value},
    )


def create_app(store: Store | None = None, jobs: JobRegistry | None = None) -> FastAPI:
    check_deployed_config()
    repo = store or Store()
    registry = jobs or JobRegistry()

    app = FastAPI(
        title="Roadster API",
        version=CONTRACTS_VERSION,
        description="Local-only officer review API. All findings are machine-generated.",
    )
    app.state.store = repo
    app.state.jobs = registry
    from roadster.api.routes import assurance, export

    for route_module in (export, assurance):
        app.include_router(route_module.router)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://127.0.0.1:5173",
            "http://localhost:5174",
            "http://127.0.0.1:5174",
            "http://localhost:4173",
            "http://127.0.0.1:4173",
        ],
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Roadster-Mode", "X-Roadster-Review-Notice"],
    )

    @app.middleware("http")
    async def stamp_mode(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Roadster-Mode", repo.mode.value)
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        code = {404: "NOT_FOUND"}.get(exc.status_code, "HTTP_ERROR")
        return _error(exc.status_code, code, str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        message = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        )
        return _error(422, "VALIDATION_ERROR", message)

    def require_project(project_id: str) -> Project:
        for project in repo.projects:
            if project.id == project_id:
                return project
        raise HTTPException(status_code=404, detail=f"unknown project {project_id}")

    # -- meta and projects ----------------------------------------------
    @app.get("/api/meta")
    def get_meta() -> JSONResponse:
        mode = Mode(current_mode())
        payload = {"contract_version": CONTRACTS_VERSION, "mode": mode.value}
        return _json(payload, mode)

    @app.get("/api/projects")
    def list_projects() -> JSONResponse:
        return _json(ProjectListResponse(items=repo.projects, mode=repo.mode), repo.mode)

    @app.post("/api/projects", status_code=201)
    def create_project(project: Project) -> JSONResponse:
        if any(existing.id == project.id for existing in repo.projects):
            return _error(409, "PROJECT_EXISTS", f"project {project.id} already exists")
        repo.projects.append(project)
        return _json(project, repo.mode, status_code=201)

    def not_run(project_id: str) -> JSONResponse | None:
        """Only the seeded demo workspace has a recorded run; any other workspace shows nothing."""
        if project_id == DEMO_PROJECT_ID:
            return None
        return _error(409, "NOT_RUN", NOT_RUN_MESSAGE)

    @app.post("/api/projects/{project_id}/import", status_code=202)
    def import_project(project_id: str, request: ImportRequest) -> JSONResponse:
        if is_deployed():
            return _error(403, "DEPLOY_READ_ONLY", "uploads and imports are disabled in the deployed demo")
        require_project(project_id)
        if request.local_path is not None and not Path(request.local_path).is_dir():
            return _error(422, "PATH_NOT_FOUND", "local_path is not an existing folder")
        job = registry.accept("import", repo.mode)
        if project_id != DEMO_PROJECT_ID:
            registry.fail(
                job.job_id, ApiError(code="IMPORT_NOT_IMPLEMENTED", message=IMPORT_NOT_IMPLEMENTED)
            )
        return _json(job, repo.mode, status_code=202)

    @app.post("/api/projects/{project_id}/run", status_code=202)
    def run_project(project_id: str) -> JSONResponse:
        require_project(project_id)
        job = registry.accept("run", repo.mode)
        if project_id != DEMO_PROJECT_ID:
            registry.fail(job.job_id, ApiError(code="RUN_NOT_IMPLEMENTED", message=RUN_NOT_IMPLEMENTED))
        return _json(job, repo.mode, status_code=202)

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> JSONResponse:
        job = registry.get(job_id)
        if job is None:
            return _error(404, "UNKNOWN_JOB", f"unknown job {job_id}")
        return _json(job, repo.mode)

    # -- findings --------------------------------------------------------
    @app.get("/api/projects/{project_id}/findings")
    def list_findings(
        project_id: str,
        severity: str | None = None,
        verdict: str | None = None,
        rule: str | None = None,
        status: str | None = None,
        q: str | None = None,
    ) -> JSONResponse:
        require_project(project_id)
        if (blocked := not_run(project_id)) is not None:
            return blocked
        items = repo.list_findings(
            severity=severity, verdict=verdict, rule=rule, status=status, q=q
        )
        return _json(
            FindingListResponse(
                items=items, total=len(items), mode=repo.mode, candidates=repo.candidates
            ),
            repo.mode,
        )

    @app.get("/api/findings/{finding_id}")
    def get_finding(finding_id: str) -> JSONResponse:
        finding = repo.finding(finding_id)
        if finding is None:
            return _error(404, "UNKNOWN_FINDING", f"unknown finding {finding_id}")
        return _json(finding, repo.mode)

    @app.post("/api/findings/{finding_id}/review")
    def review_finding(finding_id: str, review: Review) -> JSONResponse:
        if review.finding_id != finding_id:
            return _error(
                422, "FINDING_ID_MISMATCH", "review.finding_id must match the path finding_id"
            )
        try:
            stored = repo.add_review(review)
        except KeyError:
            return _error(404, "UNKNOWN_FINDING", f"unknown finding {finding_id}")
        return _json(ReviewResponse(review=stored, mode=repo.mode), repo.mode)

    # -- evidence --------------------------------------------------------
    def _claim(claim_id: str):
        for claim in repo.claims:
            if claim.id == claim_id:
                return claim
        return None

    @app.get("/api/evidence/{claim_id}/crop")
    def get_evidence_crop(claim_id: str) -> Response:
        if _claim(claim_id) is None:
            return _error(404, "UNKNOWN_CLAIM", f"unknown claim {claim_id}")
        return Response(
            content=evidence_png(),
            media_type="image/png",
            headers={"X-Roadster-Mode": repo.mode.value},
        )

    @app.get("/api/evidence/{claim_id}/cells")
    def get_evidence_cells(claim_id: str) -> JSONResponse:
        claim = _claim(claim_id)
        if claim is None:
            return _error(404, "UNKNOWN_CLAIM", f"unknown claim {claim_id}")
        cells = [EvidenceCell(**cell) for cell in mock.EVIDENCE_CELLS.get(claim_id, ())]
        return _json(
            EvidenceCellsResponse(mode=repo.mode, anchor=claim.anchor, cells=cells), repo.mode
        )

    # -- coverage and spine ---------------------------------------------
    @app.get("/api/projects/{project_id}/coverage")
    def get_coverage(project_id: str) -> JSONResponse:
        require_project(project_id)
        if (blocked := not_run(project_id)) is not None:
            return blocked
        return _json(CoverageResponse(mode=repo.mode, records=repo.coverage), repo.mode)

    @app.get("/api/projects/{project_id}/chainage-spine")
    def get_chainage_spine(project_id: str) -> JSONResponse:
        require_project(project_id)
        if (blocked := not_run(project_id)) is not None:
            return blocked
        return _json(
            ChainageSpineResponse(mode=repo.mode, assets=repo.assets, claims=repo.claims),
            repo.mode,
        )

    @app.get("/api/projects/{project_id}/unmapped-headers")
    def get_unmapped_headers(project_id: str) -> JSONResponse:
        require_project(project_id)
        if (blocked := not_run(project_id)) is not None:
            return blocked
        items = [UnmappedHeader.model_validate(item) for item in repo.unmapped_headers]
        return _json(UnmappedHeadersResponse(mode=repo.mode, items=items), repo.mode)

    @app.post("/api/projects/{project_id}/unmapped-headers/map")
    def map_unmapped_header(project_id: str, request: HeaderMapRequest) -> JSONResponse:
        require_project(project_id)
        if (blocked := not_run(project_id)) is not None:
            return blocked
        repo.map_header(request.observed_header, request.canonical_field)
        return _json(
            HeaderMapResponse(
                observed_header=request.observed_header,
                canonical_field=request.canonical_field,
                saved=True,
                mode=repo.mode,
            ),
            repo.mode,
        )

    # -- assurance and rules --------------------------------------------
    @app.get("/api/assurance/scoreboard")
    def get_scoreboard() -> JSONResponse:
        detail = assurance.read_detail()
        payload = contract_view(detail)
        if detail["accuracy_state"] != SCORED:
            payload["accuracy"] = None
        return _json(ScoreboardResponse.model_validate(payload), Mode(payload["mode"]))

    @app.get("/api/rules")
    def list_rules() -> JSONResponse:
        return _json(RuleListResponse(items=repo.rules, mode=repo.mode), repo.mode)

    @app.post("/api/rules/{rule_id}/restore")
    def restore_rule(rule_id: str) -> JSONResponse:
        if repo.restore_rule(rule_id) is None:
            return _error(404, "UNKNOWN_RULE", f"unknown rule {rule_id}")
        return _json(RuleRestoreResponse(rule_id=rule_id, restored=True, mode=repo.mode), repo.mode)

    # -- export ----------------------------------------------------------
    @app.get("/api/projects/{project_id}/export")
    def export_project(
        project_id: str, kind: Literal["letter", "workbook"] = Query(...)
    ) -> Response:
        project = require_project(project_id)
        if (blocked := not_run(project_id)) is not None:
            return blocked
        body = (
            f"{REVIEW_NOTICE}\n"
            f"SYNTHETIC export placeholder ({kind}) for {project.code}\n"
            "No findings are approved by this file; use the workbench review trail.\n"
        )
        return Response(
            content=body.encode("utf-8"),
            media_type="application/octet-stream",
            headers={
                "X-Roadster-Mode": repo.mode.value,
                # HTTP headers are latin-1; the em dash lives in the body and UI banner.
                "X-Roadster-Review-Notice": REVIEW_NOTICE.replace("\u2014", "-"),
                "Content-Disposition": f'attachment; filename="{project.code}-{kind}.txt"',
            },
        )

    return app


app = create_app()
