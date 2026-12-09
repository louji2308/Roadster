"""Repository for the API: the workspaces and their runs, the rule registry, and review state.

Every workspace is listed in ``projects.json`` and keeps its package and its run under
``workspaces/<id>/``; nothing from one workspace is read for another. The rule cards come from the
registry on disk. Review state and header mappings persist as small JSON files under the data
directory. There is no demo project and no seeded data.
"""

from __future__ import annotations

import json
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from contracts.models import (
    Claim,
    CoverageRecord,
    Finding,
    Mode,
    Project,
    Review,
    ReviewStatus,
    RuleCard,
    UnmappedHeader,
)

from roadster import REPO_ROOT
from roadster.api.deploy import deployed_data_dir, is_deployed
from roadster.registry.loader import load_rule_cards
from roadster.workspace.packages import RUN_DIR
from roadster.workspace.view import VIEW_FILE, WorkspaceView, load_view

REVIEW_FILE = "reviews.json"
HEADER_MAP_FILE = "header-map.json"
RULE_STATE_FILE = "rule-state.json"
PROJECTS_FILE = "projects.json"
WORKSPACE_HEADER_MAP_FILE = "header-map.json"
RUN_STATUS_FILE = "status.json"
WORKSPACES_DIR = "workspaces"
PROJECT_ID_PATTERN = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,63}$")


def default_data_dir() -> Path:
    """Local, gitignored location for API state (``.private/`` is excluded)."""
    if is_deployed():
        return deployed_data_dir()
    configured = os.environ.get("ROADSTER_DATA_DIR")
    if configured:
        return Path(configured)
    return REPO_ROOT / ".private" / "api-data"


def _atomic_write(path: Path, payload: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    serialised = json.dumps(payload, indent=2, sort_keys=True, ensure_ascii=False)
    temporary = path.parent / f".{path.name}.{os.getpid()}.tmp"
    try:
        with temporary.open("w", encoding="utf-8") as handle:
            handle.write(serialised + "\n")
        os.replace(temporary, path)
    except BaseException:
        temporary.unlink(missing_ok=True)
        raise


def _read_json(path: Path) -> object | None:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None


@dataclass(frozen=True)
class WorkspaceState:
    """A workspace is ready (view set), failed (error set), or has no run (both empty)."""

    view: WorkspaceView | None
    error: dict[str, str] | None


class Store:
    """File-backed workspaces, the rule registry, and officer-review state."""

    mode = Mode.REAL

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else default_data_dir()
        self.projects: list[Project] = []
        self.rules: list[RuleCard] = list(load_rule_cards())
        self.reviews: dict[str, Review] = {}
        self._header_map: dict[str, str] = {}
        self._rule_state: dict[str, str] = {}
        self._views: dict[str, tuple[int, WorkspaceView]] = {}
        self._workspace_maps: dict[str, dict[str, str]] = {}
        self._load_projects()
        self._load()

    # -- persistence -----------------------------------------------------
    def _load(self) -> None:
        payload = _read_json(self.data_dir / REVIEW_FILE)
        if isinstance(payload, dict):
            for finding_id, record in payload.items():
                try:
                    self.reviews[finding_id] = Review.model_validate(record)
                except ValueError:
                    continue
        rules = _read_json(self.data_dir / RULE_STATE_FILE)
        if isinstance(rules, dict):
            self._rule_state = {
                str(key): str(value) for key, value in rules.items() if isinstance(value, str)
            }
        self._apply_state()

    def _load_projects(self) -> None:
        if is_deployed():
            return
        payload = _read_json(self.data_dir / PROJECTS_FILE)
        if not isinstance(payload, list):
            return
        for record in payload:
            try:
                project = Project.model_validate(record)
            except ValueError:
                continue
            known = any(existing.id == project.id for existing in self.projects)
            if not known and PROJECT_ID_PATTERN.match(project.id):
                self.projects.append(project)

    def save_projects(self) -> None:
        if is_deployed():
            return
        listed = [item.model_dump(mode="json") for item in self.projects]
        _atomic_write(self.data_dir / PROJECTS_FILE, listed)

    def _apply_state(self) -> None:
        for rule in self.rules:
            status = self._rule_state.get(rule.id)
            if status in {"ACTIVE", "ADVISORY_ONLY", "DISABLED"}:
                rule.status = status  # type: ignore[assignment]

    def _save_reviews(self) -> None:
        _atomic_write(
            self.data_dir / REVIEW_FILE,
            {key: value.model_dump(mode="json") for key, value in self.reviews.items()},
        )

    # -- projects and workspaces -------------------------------------------
    def project(self, project_id: str) -> Project | None:
        for project in self.projects:
            if project.id == project_id:
                return project
        return None

    def workspace_dir(self, project_id: str) -> Path:
        return self.data_dir / WORKSPACES_DIR / project_id

    def workspace_state(self, project_id: str) -> WorkspaceState:
        run = self.workspace_dir(project_id) / RUN_DIR
        status = _read_json(run / RUN_STATUS_FILE) if run.is_dir() else None
        if not isinstance(status, dict):
            return WorkspaceState(view=None, error=None)
        if status.get("state") == "FAILED":
            error = status.get("error")
            if not isinstance(error, dict):
                error = {"code": "RUN_FAILED", "message": "the run failed"}
            return WorkspaceState(view=None, error={str(k): str(v) for k, v in error.items()})
        view = self._view(project_id, run)
        if view is None:
            return WorkspaceState(
                view=None,
                error={
                    "code": "RUN_UNREADABLE",
                    "message": "the stored run cannot be read; run the package again",
                },
            )
        return WorkspaceState(view=view, error=None)

    def _view(self, project_id: str, run: Path) -> WorkspaceView | None:
        path = run / VIEW_FILE
        if not path.is_file():
            return None
        stamp = path.stat().st_mtime_ns
        cached = self._views.get(project_id)
        if cached is not None and cached[0] == stamp:
            return cached[1]
        try:
            view = load_view(run)
        except (OSError, ValueError, KeyError, TypeError):
            return None
        self._views[project_id] = (stamp, view)
        return view

    def workspace_view(self, project_id: str) -> WorkspaceView:
        view = self.workspace_state(project_id).view
        if view is None:
            raise KeyError(project_id)
        return view

    def mode_for(self, project_id: str) -> Mode:
        return self.workspace_view(project_id).mode

    def write_run_status(self, project_id: str, record: dict[str, Any]) -> None:
        run = self.workspace_dir(project_id) / RUN_DIR
        run.mkdir(parents=True, exist_ok=True)
        _atomic_write(run / RUN_STATUS_FILE, record)

    # -- reads -----------------------------------------------------------
    def finding(self, finding_id: str) -> Finding | None:
        for project in self.projects:
            view = self.workspace_state(project.id).view
            if view is None:
                continue
            for item in view.findings:
                if item.id == finding_id:
                    return item
        return None

    def claim(self, claim_id: str) -> Claim | None:
        return self._claim_and_owner(claim_id)[0]

    def claim_owner(self, claim_id: str) -> str | None:
        return self._claim_and_owner(claim_id)[1]

    def _claim_and_owner(self, claim_id: str) -> tuple[Claim | None, str | None]:
        for project in self.projects:
            view = self.workspace_state(project.id).view
            if view is None:
                continue
            for claim in view.claims:
                if claim.id == claim_id:
                    return claim, project.id
        return None, None

    def review_for(self, finding_id: str) -> Review | None:
        return self.reviews.get(finding_id)

    def status_of(self, finding_id: str) -> ReviewStatus:
        review = self.reviews.get(finding_id)
        return review.status if review else ReviewStatus.OPEN

    def list_findings(
        self,
        *,
        project_id: str,
        severity: str | None = None,
        verdict: str | None = None,
        rule: str | None = None,
        status: str | None = None,
        q: str | None = None,
    ) -> list[Finding]:
        source = list(self.workspace_view(project_id).findings)
        needle = q.casefold() if q else None
        selected: list[Finding] = []
        for finding in source:
            if severity and finding.severity.value != severity.upper():
                continue
            if verdict and finding.verdict.value != verdict.upper():
                continue
            if rule and finding.rule_id != rule:
                continue
            if status and self.status_of(finding.id).value != status.upper():
                continue
            if needle:
                haystack = " ".join(
                    [
                        finding.id,
                        finding.rule_id,
                        finding.family,
                        finding.observation_text,
                        finding.governing_source or "",
                        *(value.literal for value in finding.values),
                    ]
                ).casefold()
                if needle not in haystack:
                    continue
            selected.append(finding)
        return selected

    def workspace_unmapped(self, project_id: str) -> list[UnmappedHeader]:
        view = self.workspace_view(project_id)
        mapped = self._workspace_map(project_id)
        return [item for item in view.unmapped if item.observed_header not in mapped]

    def _workspace_map(self, project_id: str) -> dict[str, str]:
        cached = self._workspace_maps.get(project_id)
        if cached is not None:
            return cached
        payload = _read_json(self.workspace_dir(project_id) / WORKSPACE_HEADER_MAP_FILE)
        mapping = (
            {str(key): str(value) for key, value in payload.items() if isinstance(value, str)}
            if isinstance(payload, dict)
            else {}
        )
        self._workspace_maps[project_id] = mapping
        return mapping

    def scoreboard(self) -> dict[str, object]:
        return {"mode": self.mode.value, "run_id": None, "accuracy": None, "coverage": []}

    def coverage_of(self, project_id: str) -> list[CoverageRecord]:
        return list(self.workspace_view(project_id).coverage)

    # -- writes ----------------------------------------------------------
    def add_review(self, review: Review) -> Review:
        if self.finding(review.finding_id) is None:
            raise KeyError(review.finding_id)
        stored = review.model_copy(update={"ts": review.ts or datetime.now(UTC)})
        self.reviews[stored.finding_id] = stored
        self._save_reviews()
        return stored

    def map_header(self, observed: str, canonical: str, project_id: str) -> None:
        mapping = dict(self._workspace_map(project_id))
        mapping[observed] = canonical
        _atomic_write(self.workspace_dir(project_id) / WORKSPACE_HEADER_MAP_FILE, mapping)
        self._workspace_maps[project_id] = mapping

    def restore_rule(self, rule_id: str) -> RuleCard | None:
        for rule in self.rules:
            if rule.id == rule_id:
                rule.status = "ACTIVE"
                self._rule_state[rule_id] = "ACTIVE"
                _atomic_write(self.data_dir / RULE_STATE_FILE, self._rule_state)
                return rule
        return None
