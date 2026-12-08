"""FastAPI application for the local-only Roadster officer workbench API.

Implements the C3 surface in ``contracts/openapi.yaml``. The demo workspace answers from its
recorded run; every other workspace answers from its own uploaded package and its own real
pipeline run. Every response is serialised through the Pydantic contract models (decimals stay
strings) and carries the data mode, so the UI can watermark synthetic results.
"""

from __future__ import annotations

import hashlib
import os
import re
from pathlib import Path
from typing import Annotated, Any, Literal

from contracts.models import (
    ApiError,
    ChainageSpineResponse,
    Claim,
    CoverageResponse,
    EvidenceCell,
    EvidenceCellsResponse,
    FindingListResponse,
    HeaderMapRequest,
    HeaderMapResponse,
    ImportRequest,
    JobResponse,
    Mode,
    PdfLocation,
    Project,
    ProjectListResponse,
    Review,
    ReviewResponse,
    RuleListResponse,
    RuleRestoreResponse,
    ScoreboardResponse,
    SheetLocation,
    UnmappedHeader,
    UnmappedHeadersResponse,
)
from fastapi import FastAPI, File, HTTPException, Query, Request, Response, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from roadster import CONTRACTS_VERSION, REPO_ROOT
from roadster.api import mock
from roadster.api.deploy import check_deployed_config, is_deployed
from roadster.api.gate import DEMO_PROJECT_ID, blocked
from roadster.api.jobs import JobRegistry
from roadster.api.responses import error_response, json_response
from roadster.api.routes import assurance as assurance_routes
from roadster.api.store import PROJECT_ID_PATTERN, Store
from roadster.assure.paths import ForbiddenPathError, guard_path
from roadster.assure.scoreboard import contract_view
from roadster.assure.state import SCORED
from roadster.export import build_context, build_letter_pdf, build_workbook_xlsx
from roadster.pipeline.cache import read_json
from roadster.workspace.crop import UNAVAILABLE as UNAVAILABLE_CROP
from roadster.workspace.crop import render_crop
from roadster.workspace.errors import WorkspaceError
from roadster.workspace.limits import MB, PackageLimits, limits_from_env
from roadster.workspace.packages import (
    CROP_DIR,
    PACKAGE_DIR,
    RUN_DIR,
    clear_run,
    read_package_manifest,
    store_folder,
    store_zip,
)
from roadster.workspace.run import run_workspace

MODE_ENV = "ROADSTER_MODE"
INCOMING_FILE = ".incoming.zip"
DEPLOY_MESSAGE = (
    "deployed mode is read-only: uploads, imports and runs are refused; "
    "the synthetic demo is served as published"
)
DEMO_UPLOAD_MESSAGE = (
    "the demo workspace keeps its recorded run; create a new workspace to upload a package"
)
DEMO_PACKAGE = REPO_ROOT / "fixtures" / "synthetic" / "seed-0"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
UPLOAD_CHUNK = MB


def current_mode() -> str:
    """Return the data mode: from config, defaulting to SYNTHETIC; always SYNTHETIC when deployed."""
    if is_deployed():
        return "SYNTHETIC"
    mode = os.environ.get(MODE_ENV, "SYNTHETIC").upper()
    return mode if mode in {"REAL", "SYNTHETIC"} else "SYNTHETIC"


def _status_for_refusal(code: str) -> int:
    return 413 if code == "UPLOAD_TOO_LARGE" else 422


def _receive(upload: UploadFile, target: Path, max_bytes: int) -> None:
    written = 0
    with target.open("wb") as sink:
        while chunk := upload.file.read(UPLOAD_CHUNK):
            written += len(chunk)
            if written > max_bytes:
                raise WorkspaceError(
                    "UPLOAD_TOO_LARGE",
                    f"the upload is larger than the {max_bytes // MB} MB limit",
                )
            sink.write(chunk)
    if written == 0:
        raise WorkspaceError("NOT_A_ZIP", "the upload is empty")


def demo_not_built(stage: str) -> ApiError:
    return ApiError(
        code=f"DEMO_{stage.upper()}_NOT_BUILT",
        message=(
            "the demo workspace shows its recorded run and is not re-run by the API; "
            "create a workspace and add a package to run the pipeline"
        ),
    )


def demo_document(doc_id: str) -> Path | None:
    """The synthetic seed package file of the demo's document type, or None when there is none."""
    document = next((item for item in mock.DOCUMENTS if item.id == doc_id), None)
    if document is None:
        return None
    manifest = read_json(DEMO_PACKAGE / "manifest.json")
    entries = manifest.get("documents", []) if isinstance(manifest, dict) else []
    entry = next(
        (
            item
            for item in entries
            if isinstance(item, dict)
            and item.get("type") == document.type.value
            and str(item.get("path", "")).lower().endswith(".pdf")
        ),
        None,
    )
    if entry is None:
        return None
    path = DEMO_PACKAGE / str(entry["path"])
    return path if path.is_file() else None


def safe_stem(code: str) -> str:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "-", code).strip("-.")
    return stem or "workspace"


def page_refusal(location: PdfLocation | SheetLocation) -> str:
    if isinstance(location, SheetLocation):
        return (
            f"the evidence is a workbook cell (sheet {location.sheet} cell {location.cell}); "
            "a page image exists only for PDF pages"
        )
    return "the evidence has no page location"


def _run_status(response: JobResponse) -> dict[str, Any]:
    return {
        "job_id": response.job_id,
        "state": response.status,
        "stage": response.progress.stage,
        "error": response.error.model_dump(mode="json") if response.error else None,
    }


def create_app(
    store: Store | None = None,
    jobs: JobRegistry | None = None,
    limits: PackageLimits | None = None,
) -> FastAPI:
    check_deployed_config()
    repo = store or Store()
    registry = jobs or JobRegistry()
    package_limits = limits or limits_from_env()

    app = FastAPI(
        title="Roadster API",
        version=CONTRACTS_VERSION,
        description="Local-only officer review API. All findings are machine-generated.",
    )
    app.state.store = repo
    app.state.jobs = registry
    app.state.limits = package_limits
    for route_module in (assurance_routes,):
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
        allow_origin_regex=r"https?://(localhost|127\.0\.0\.1)(:\d+)?",
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=["X-Roadster-Mode", "X-Roadster-Review-Notice", "Content-Disposition"],
    )

    @app.middleware("http")
    async def stamp_mode(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Roadster-Mode", repo.mode.value)
        return response

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException):
        code = {404: "NOT_FOUND"}.get(exc.status_code, "HTTP_ERROR")
        return error_response(exc.status_code, code, str(exc.detail))

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError):
        message = "; ".join(
            f"{'.'.join(str(part) for part in error['loc'])}: {error['msg']}"
            for error in exc.errors()
        )
        return error_response(422, "VALIDATION_ERROR", message)

    def require_project(project_id: str) -> Project:
        project = repo.project(project_id)
        if project is None:
            raise HTTPException(status_code=404, detail=f"unknown project {project_id}")
        return project

    def deploy_refused() -> JSONResponse:
        return error_response(403, "DEPLOY_READ_ONLY", DEPLOY_MESSAGE)

    def busy(project_id: str) -> JSONResponse | None:
        if registry.active(project_id) is not None:
            return error_response(
                409, "RUN_IN_PROGRESS", "a job is running for this workspace; wait for it to finish"
            )
        return None

    # -- meta and projects ----------------------------------------------
    @app.get("/api/meta")
    def get_meta() -> JSONResponse:
        mode = Mode(current_mode())
        payload = {"contract_version": CONTRACTS_VERSION, "mode": mode.value}
        return json_response(payload, mode)

    @app.get("/api/projects")
    def list_projects() -> JSONResponse:
        return json_response(
            ProjectListResponse(items=repo.projects, mode=repo.mode), repo.mode
        )

    @app.post("/api/projects", status_code=201)
    def create_project(project: Project) -> JSONResponse:
        if not PROJECT_ID_PATTERN.match(project.id):
            return error_response(
                422,
                "INVALID_PROJECT_ID",
                "project id must be 1 to 64 letters, digits, '-' or '_'",
            )
        if any(existing.id == project.id for existing in repo.projects):
            return error_response(409, "PROJECT_EXISTS", f"project {project.id} already exists")
        repo.projects.append(project)
        repo.save_projects()
        return json_response(project, repo.mode, status_code=201)

    @app.post("/api/projects/{project_id}/package", status_code=201)
    def upload_package(project_id: str, file: Annotated[UploadFile, File()]) -> JSONResponse:
        require_project(project_id)
        if is_deployed():
            return deploy_refused()
        if project_id == DEMO_PROJECT_ID:
            return error_response(409, "DEMO_WORKSPACE", DEMO_UPLOAD_MESSAGE)
        if (refused := busy(project_id)) is not None:
            return refused
        workspace = repo.workspace_dir(project_id)
        workspace.mkdir(parents=True, exist_ok=True)
        incoming = workspace / INCOMING_FILE
        try:
            _receive(file, incoming, package_limits.max_upload_bytes)
            manifest = store_zip(workspace, incoming, project_id, package_limits)
        except WorkspaceError as exc:
            return error_response(_status_for_refusal(exc.code), exc.code, exc.message)
        finally:
            incoming.unlink(missing_ok=True)
        return json_response(manifest, manifest.mode, status_code=201)

    @app.post("/api/projects/{project_id}/import", status_code=202)
    def import_project(project_id: str, request: ImportRequest) -> JSONResponse:
        require_project(project_id)
        if is_deployed():
            return deploy_refused()
        if request.local_path is not None and not Path(request.local_path).is_dir():
            return error_response(422, "PATH_NOT_FOUND", "local_path is not an existing folder")
        if project_id == DEMO_PROJECT_ID:
            job = registry.fail_now("import", repo.mode, demo_not_built("import"), owner=project_id)
            return json_response(job, repo.mode, status_code=202)
        if (refused := busy(project_id)) is not None:
            return refused
        workspace = repo.workspace_dir(project_id)
        if request.local_path is not None:
            try:
                source = guard_path(request.local_path)
            except ForbiddenPathError as exc:
                return error_response(422, "PATH_REFUSED", str(exc))
            kind = "LOCAL_FOLDER"
        else:
            source = REPO_ROOT / "fixtures" / "synthetic" / f"seed-{request.synthetic_seed}"
            kind = "SYNTHETIC_SEED"

        def work(report) -> None:
            if not source.is_dir():
                raise WorkspaceError("SEED_NOT_FOUND", "there is no such synthetic seed package")
            report("copy", 50.0)
            store_folder(workspace, source, project_id, package_limits, source_kind=kind)

        job = registry.start("import", repo.mode, work, owner=project_id)
        return json_response(job, repo.mode, status_code=202)

    @app.post("/api/projects/{project_id}/run", status_code=202)
    def run_project(project_id: str) -> JSONResponse:
        project = require_project(project_id)
        if is_deployed():
            return deploy_refused()
        if project_id == DEMO_PROJECT_ID:
            job = registry.fail_now("run", repo.mode, demo_not_built("run"), owner=project_id)
            return json_response(job, repo.mode, status_code=202)
        if (refused := busy(project_id)) is not None:
            return refused
        workspace = repo.workspace_dir(project_id)
        manifest = read_package_manifest(workspace)
        if manifest is None:
            job = registry.fail_now(
                "run",
                repo.mode,
                ApiError(
                    code="NO_PACKAGE",
                    message="no package is stored for this workspace; add a package first",
                ),
                owner=project_id,
            )
            return json_response(job, repo.mode, status_code=202)

        def work(report) -> None:
            clear_run(workspace)
            run_workspace(workspace, project, report)

        def record(response: JobResponse) -> None:
            repo.write_run_status(project_id, _run_status(response))

        job = registry.start("run", manifest.mode, work, owner=project_id, on_done=record)
        return json_response(job, manifest.mode, status_code=202)

    @app.get("/api/jobs/{job_id}")
    def get_job(job_id: str) -> JSONResponse:
        job = registry.get(job_id)
        if job is None:
            return error_response(404, "UNKNOWN_JOB", f"unknown job {job_id}")
        return json_response(job, job.mode)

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
        if (refused := blocked(repo, registry, project_id)) is not None:
            return refused
        items = repo.list_findings(
            project_id=project_id,
            severity=severity,
            verdict=verdict,
            rule=rule,
            status=status,
            q=q,
        )
        mode = repo.mode_for(project_id)
        candidates = repo.candidates if project_id == DEMO_PROJECT_ID else repo.workspace_view(project_id).counts.get("candidates")
        return json_response(
            FindingListResponse(items=items, total=len(items), mode=mode, candidates=candidates),
            mode,
        )

    @app.get("/api/findings/{finding_id}")
    def get_finding(finding_id: str) -> JSONResponse:
        finding = repo.finding(finding_id)
        if finding is None:
            return error_response(404, "UNKNOWN_FINDING", f"unknown finding {finding_id}")
        return json_response(finding, finding.mode)

    @app.post("/api/findings/{finding_id}/review")
    def review_finding(finding_id: str, review: Review) -> JSONResponse:
        if review.finding_id != finding_id:
            return error_response(
                422, "FINDING_ID_MISMATCH", "review.finding_id must match the path finding_id"
            )
        try:
            stored = repo.add_review(review)
        except KeyError:
            return error_response(404, "UNKNOWN_FINDING", f"unknown finding {finding_id}")
        return json_response(ReviewResponse(review=stored, mode=repo.mode), repo.mode)

    # -- evidence --------------------------------------------------------
    @app.get("/api/evidence/{claim_id}/crop")
    def get_evidence_crop(claim_id: str) -> Response:
        claim, owner = repo.claim(claim_id), repo.claim_owner(claim_id)
        if claim is None or owner is None:
            return error_response(404, "UNKNOWN_CLAIM", f"unknown claim {claim_id}")
        if owner != DEMO_PROJECT_ID:
            return _workspace_crop(owner, claim_id)
        return _demo_crop(claim)

    def _demo_crop(claim: Claim) -> Response:
        location = claim.anchor.location
        if not isinstance(location, PdfLocation):
            return error_response(422, UNAVAILABLE_CROP, page_refusal(location))
        source = demo_document(claim.anchor.doc_id)
        if source is None:
            return error_response(
                422,
                UNAVAILABLE_CROP,
                "the demo's synthetic package has no PDF of this document type",
            )
        try:
            png = render_crop(source, location.page, location.bbox)
        except WorkspaceError as exc:
            return error_response(422, exc.code, exc.message)
        return Response(
            content=png,
            media_type="image/png",
            headers={"X-Roadster-Mode": repo.mode_for(DEMO_PROJECT_ID).value},
        )

    def _workspace_crop(owner: str, claim_id: str) -> Response:
        claim = repo.claim(claim_id)
        view = repo.workspace_view(owner)
        if claim is None:
            return error_response(404, "UNKNOWN_CLAIM", f"unknown claim {claim_id}")
        location = claim.anchor.location
        if not isinstance(location, PdfLocation):
            return error_response(422, UNAVAILABLE_CROP, page_refusal(location))
        relative = view.documents.get(claim.anchor.doc_id)
        if relative is None:
            return error_response(
                422, UNAVAILABLE_CROP, "the source document is not part of this workspace run"
            )
        cache = repo.workspace_dir(owner) / RUN_DIR / CROP_DIR
        cached = cache / f"{hashlib.sha256(claim_id.encode()).hexdigest()}.png"
        if not cached.is_file():
            try:
                png = render_crop(
                    repo.workspace_dir(owner) / PACKAGE_DIR / relative,
                    location.page,
                    (location.bbox[0], location.bbox[1], location.bbox[2], location.bbox[3]),
                )
            except WorkspaceError as exc:
                return error_response(422, exc.code, exc.message)
            cache.mkdir(parents=True, exist_ok=True)
            cached.write_bytes(png)
        return Response(
            content=cached.read_bytes(),
            media_type="image/png",
            headers={"X-Roadster-Mode": repo.mode_for(owner).value},
        )

    @app.get("/api/evidence/{claim_id}/cells")
    def get_evidence_cells(claim_id: str) -> JSONResponse:
        claim, owner = repo.claim(claim_id), repo.claim_owner(claim_id)
        if claim is None or owner is None:
            return error_response(404, "UNKNOWN_CLAIM", f"unknown claim {claim_id}")
        cells = (
            [EvidenceCell(**cell) for cell in mock.EVIDENCE_CELLS.get(claim_id, ())]
            if owner == DEMO_PROJECT_ID
            else []
        )
        mode = repo.mode_for(owner)
        return json_response(
            EvidenceCellsResponse(mode=mode, anchor=claim.anchor, cells=cells), mode
        )

    # -- coverage and spine ---------------------------------------------
    @app.get("/api/projects/{project_id}/coverage")
    def get_coverage(project_id: str) -> JSONResponse:
        require_project(project_id)
        if (refused := blocked(repo, registry, project_id)) is not None:
            return refused
        if project_id == DEMO_PROJECT_ID:
            return json_response(CoverageResponse(mode=repo.mode, records=repo.coverage), repo.mode)
        view = repo.workspace_view(project_id)
        return json_response(
            CoverageResponse(mode=view.mode, records=view.coverage, units=view.units), view.mode
        )

    @app.get("/api/projects/{project_id}/chainage-spine")
    def get_chainage_spine(project_id: str) -> JSONResponse:
        require_project(project_id)
        if (refused := blocked(repo, registry, project_id)) is not None:
            return refused
        if project_id == DEMO_PROJECT_ID:
            return json_response(
                ChainageSpineResponse(mode=repo.mode, assets=repo.assets, claims=repo.claims),
                repo.mode,
            )
        view = repo.workspace_view(project_id)
        return json_response(
            ChainageSpineResponse(mode=view.mode, assets=view.assets, claims=view.claims),
            view.mode,
        )

    @app.get("/api/projects/{project_id}/unmapped-headers")
    def get_unmapped_headers(project_id: str) -> JSONResponse:
        require_project(project_id)
        if (refused := blocked(repo, registry, project_id)) is not None:
            return refused
        if project_id == DEMO_PROJECT_ID:
            items = [UnmappedHeader.model_validate(item) for item in repo.unmapped_headers]
            return json_response(UnmappedHeadersResponse(mode=repo.mode, items=items), repo.mode)
        mode = repo.mode_for(project_id)
        items = repo.workspace_unmapped(project_id)
        return json_response(UnmappedHeadersResponse(mode=mode, items=items), mode)

    @app.post("/api/projects/{project_id}/unmapped-headers/map")
    def map_unmapped_header(project_id: str, request: HeaderMapRequest) -> JSONResponse:
        require_project(project_id)
        if (refused := blocked(repo, registry, project_id)) is not None:
            return refused
        scope = None if project_id == DEMO_PROJECT_ID else project_id
        repo.map_header(request.observed_header, request.canonical_field, scope)
        mode = repo.mode_for(project_id)
        return json_response(
            HeaderMapResponse(
                observed_header=request.observed_header,
                canonical_field=request.canonical_field,
                saved=True,
                mode=mode,
            ),
            mode,
        )

    # -- assurance and rules --------------------------------------------
    @app.get("/api/assurance/scoreboard")
    def get_scoreboard(project_id: str | None = None) -> JSONResponse:
        if project_id is not None and project_id != DEMO_PROJECT_ID:
            require_project(project_id)
            if (refused := blocked(repo, registry, project_id)) is not None:
                return refused
            view = repo.workspace_view(project_id)
            workspace_payload = {
                "mode": view.mode.value,
                "run_id": view.run_id,
                "accuracy": None,
                "coverage": [record.model_dump(mode="json") for record in view.coverage],
            }
            return json_response(ScoreboardResponse.model_validate(workspace_payload), view.mode)
        detail = assurance_routes.read_detail()
        payload = contract_view(detail)
        if detail["accuracy_state"] != SCORED:
            payload["accuracy"] = None
        return json_response(
            ScoreboardResponse.model_validate(payload), Mode(payload["mode"])
        )

    @app.get("/api/rules")
    def list_rules() -> JSONResponse:
        return json_response(RuleListResponse(items=repo.rules, mode=repo.mode), repo.mode)

    @app.post("/api/rules/{rule_id}/restore")
    def restore_rule(rule_id: str) -> JSONResponse:
        if repo.restore_rule(rule_id) is None:
            return error_response(404, "UNKNOWN_RULE", f"unknown rule {rule_id}")
        return json_response(
            RuleRestoreResponse(rule_id=rule_id, restored=True, mode=repo.mode), repo.mode
        )

    # -- export ----------------------------------------------------------
    @app.get("/api/projects/{project_id}/export")
    def export_project(
        project_id: str, kind: Literal["letter", "workbook"] = Query(...)
    ) -> Response:
        project = require_project(project_id)
        if (refused := blocked(repo, registry, project_id)) is not None:
            return refused
        mode = repo.mode_for(project_id)
        coverage = repo.coverage if project_id == DEMO_PROJECT_ID else repo.workspace_view(project_id).coverage
        context = build_context(
            project.code,
            mode.value,
            repo.list_findings(project_id=project_id),
            lambda finding_id: repo.status_of(finding_id).value,
            coverage,
        )
        stem = safe_stem(project.code)
        if kind == "letter":
            body, media_type, name = build_letter_pdf(context), "application/pdf", f"{stem}-letter.pdf"
        else:
            body, media_type, name = build_workbook_xlsx(context), XLSX_TYPE, f"{stem}-workbook.xlsx"
        return Response(
            content=body,
            media_type=media_type,
            headers={
                "X-Roadster-Mode": mode.value,
                "Content-Disposition": f'attachment; filename="{name}"',
            },
        )

    return app


app = create_app()
