"""Repository for the API: the workspaces and their runs, the rule registry, and review state.

Every workspace is listed in ``projects.json`` and keeps its package and its run under
``workspaces/<id>/``; nothing from one workspace is read for another. The rule cards come from the
registry on disk. Review state and header mappings persist as small JSON files under the data
directory. There is no demo project and no seeded data.
"""

from __future__ import annotations

import json
import logging
import os
import re
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from threading import Lock
from typing import Any

from contracts.models import (
    Claim,
    CoverageRecord,
    Finding,
    Mode,
    Project,
    Review,
    ReviewStatus,
    ReviewTrailItem,
    RuleCard,
    UnmappedHeader,
)

from roadster import REPO_ROOT
from roadster.api.deploy import deployed_data_dir, is_deployed
from roadster.metrics.breaker import COUNTED_STATUSES, DEMOTED_TO, decide
from roadster.registry.loader import bind_sources, load_provisions, load_rule_cards
from roadster.skeptic.engine import finding_rule_ids
from roadster.skeptic.policy import SeverityPolicy, load_policy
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
DEMOTED = "DEMOTED"
RESTORED = "RESTORED"
logger = logging.getLogger("roadster.breaker")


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


def _aware(moment: datetime) -> datetime:
    return moment if moment.tzinfo is not None else moment.replace(tzinfo=UTC)


def _text(value: object) -> str | None:
    return value if isinstance(value, str) else None


def _parse_rule_state(payload: dict[str, object]) -> dict[str, dict[str, str | None]]:
    """Read the rule-state file. A bare string is a legacy status with no reason or start."""
    state: dict[str, dict[str, str | None]] = {}
    for rule_id, value in payload.items():
        if isinstance(value, str):
            state[str(rule_id)] = {"status": value, "reason": None, "counted_from": None}
        elif isinstance(value, dict):
            state[str(rule_id)] = {
                "status": _text(value.get("status")),
                "reason": _text(value.get("reason")),
                "counted_from": _text(value.get("counted_from")),
            }
    return state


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
        self.rules: list[RuleCard] = list(bind_sources(load_rule_cards(), load_provisions()))
        self._registry_status: dict[str, str] = {rule.id: rule.status for rule in self.rules}
        self._policy: SeverityPolicy = load_policy()
        self.reviews: dict[str, Review] = {}
        self._header_map: dict[str, str] = {}
        self._rule_state: dict[str, dict[str, str | None]] = {}
        self._views: dict[tuple[str, bool], tuple[int, WorkspaceView | None]] = {}
        self._view_lock = Lock()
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
            self._rule_state = _parse_rule_state(rules)
        self._apply_state()
        if self.reviews:
            self._run_breaker()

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
        """A demoted card is ADVISORY_ONLY; otherwise it keeps the status the registry gives it."""
        for rule in self.rules:
            state = self._rule_state.get(rule.id, {})
            demoted = state.get("status") == DEMOTED
            rule.status = "ADVISORY_ONLY" if demoted else self._registry_status[rule.id]  # type: ignore[assignment]
            rule.demotion_reason = state.get("reason") if demoted else None

    def _save_reviews(self) -> None:
        _atomic_write(
            self.data_dir / REVIEW_FILE,
            {key: value.model_dump(mode="json") for key, value in self.reviews.items()},
        )

    def _save_rule_state(self) -> None:
        _atomic_write(self.data_dir / RULE_STATE_FILE, self._rule_state)
        self._apply_state()

    def _finding_rules(self) -> dict[str, str]:
        rules: dict[str, str] = {}
        for project in self.projects:
            view = self.workspace_state(project.id).view
            if view is not None:
                rules.update({finding.id: finding.rule_id for finding in view.findings})
        return rules

    def _run_breaker(self) -> None:
        """Demote every rule whose counted reviews breach its tier budget (REAL reviews only).

        Reviews count from the rule's last restore. A demotion is kept until an officer restores
        the rule; a rule that is already demoted is not decided again.
        """
        rule_of = self._finding_rules()
        counted: dict[str, list[tuple[ReviewStatus, datetime]]] = {}
        for finding_id, review in self.reviews.items():
            rule_id = rule_of.get(finding_id)
            if rule_id is None or review.status not in COUNTED_STATUSES:
                continue
            counted.setdefault(rule_id, []).append((review.status, _aware(review.ts)))
        changed = False
        for rule_id, entries in counted.items():
            state = self._rule_state.get(rule_id, {})
            if state.get("status") == DEMOTED:
                continue
            start = state.get("counted_from")
            since = _aware(datetime.fromisoformat(start)) if start else None
            statuses = [status for status, at in entries if since is None or at >= since]
            decision = decide(rule_id, statuses, self._policy)
            if not decision.demoted:
                continue
            logger.warning("%s", decision.reason)
            self._rule_state[rule_id] = {
                "status": DEMOTED,
                "reason": decision.reason,
                "counted_from": start,
            }
            changed = True
        if changed:
            self._save_rule_state()

    def _served(self, finding: Finding) -> Finding:
        if self._rule_state.get(finding.rule_id, {}).get("status") != DEMOTED:
            return finding
        return finding.model_copy(update={"severity": DEMOTED_TO})

    # -- projects and workspaces -------------------------------------------
    def project(self, project_id: str) -> Project | None:
        for project in self.projects:
            if project.id == project_id:
                return project
        return None

    def workspace_dir(self, project_id: str) -> Path:
        return self.data_dir / WORKSPACES_DIR / project_id

    def workspace_state(self, project_id: str, *, all_claims: bool = False) -> WorkspaceState:
        run = self.workspace_dir(project_id) / RUN_DIR
        status = _read_json(run / RUN_STATUS_FILE) if run.is_dir() else None
        if not isinstance(status, dict):
            return WorkspaceState(view=None, error=None)
        if status.get("state") == "FAILED":
            error = status.get("error")
            if not isinstance(error, dict):
                error = {"code": "RUN_FAILED", "message": "the run failed"}
            return WorkspaceState(view=None, error={str(k): str(v) for k, v in error.items()})
        view = self._view(project_id, run, all_claims=all_claims)
        if view is None:
            return WorkspaceState(
                view=None,
                error={
                    "code": "RUN_UNREADABLE",
                    "message": "the stored run cannot be read; run the package again",
                },
            )
        return WorkspaceState(view=view, error=None)

    def _view(self, project_id: str, run: Path, *, all_claims: bool) -> WorkspaceView | None:
        path = run / VIEW_FILE
        key = (project_id, all_claims)
        try:
            stamp = path.stat().st_mtime_ns
        except OSError:
            return None
        cached = self._views.get(key)
        if cached is not None and cached[0] == stamp:
            return cached[1]
        # Workbench requests arrive together. Share a cold load and bound decoding memory.
        with self._view_lock:
            try:
                stamp = path.stat().st_mtime_ns
            except OSError:
                return None
            cached = self._views.get(key)
            if cached is not None and cached[0] == stamp:
                return cached[1]
            try:
                view = load_view(run, all_claims=all_claims)
            except (OSError, ValueError, KeyError, TypeError):
                view = None
            self._views[key] = (stamp, view)
            return view

    def workspace_view(self, project_id: str, *, all_claims: bool = False) -> WorkspaceView:
        view = self.workspace_state(project_id, all_claims=all_claims).view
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
                    return self._served(item)
        return None

    def claim(self, claim_id: str) -> Claim | None:
        return self._claim_and_owner(claim_id)[0]

    def claim_owner(self, claim_id: str) -> str | None:
        return self._claim_and_owner(claim_id)[1]

    def _claim_and_owner(self, claim_id: str) -> tuple[Claim | None, str | None]:
        for all_claims in (False, True):
            for project in self.projects:
                view = self.workspace_state(project.id, all_claims=all_claims).view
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

    def review_trail(self, project_id: str) -> list[ReviewTrailItem]:
        """The saved review of each finding of the project's run, in the run's finding order.

        Read-only. An officer name that is blank, or a missing time, is reported as None rather than
        guessed. The time is the review's own time, in UTC.
        """
        trail: list[ReviewTrailItem] = []
        for finding in self.workspace_view(project_id).findings:
            review = self.reviews.get(finding.id)
            if review is None:
                continue
            officer = (review.officer or "").strip()
            trail.append(
                ReviewTrailItem(
                    finding_id=finding.id,
                    status=review.status,
                    reason_code=review.reason_code,
                    officer=officer or None,
                    saved_at=_aware(review.ts).astimezone(UTC) if review.ts else None,
                )
            )
        return trail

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
        source = [self._served(item) for item in self.workspace_view(project_id).findings]
        needle = q.casefold() if q else None
        selected: list[Finding] = []
        for finding in source:
            if severity and finding.severity.value != severity.upper():
                continue
            if verdict and finding.verdict.value != verdict.upper():
                continue
            if rule and rule not in finding_rule_ids(finding):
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

    def coverage_of(self, project_id: str) -> list[CoverageRecord]:
        return list(self.workspace_view(project_id).coverage)

    # -- writes ----------------------------------------------------------
    def add_review(self, review: Review) -> Review:
        if self.finding(review.finding_id) is None:
            raise KeyError(review.finding_id)
        stored = review.model_copy(update={"ts": review.ts or datetime.now(UTC)})
        self.reviews[stored.finding_id] = stored
        self._save_reviews()
        self._run_breaker()
        return stored

    def map_header(self, observed: str, canonical: str, project_id: str) -> None:
        mapping = dict(self._workspace_map(project_id))
        mapping[observed] = canonical
        _atomic_write(self.workspace_dir(project_id) / WORKSPACE_HEADER_MAP_FILE, mapping)
        self._workspace_maps[project_id] = mapping

    def rule_known(self, rule_id: str) -> bool:
        return rule_id in self._registry_status or rule_id in self._policy.rules

    def is_demoted(self, rule_id: str) -> bool:
        return self._rule_state.get(rule_id, {}).get("status") == DEMOTED

    def restore_rule(self, rule_id: str) -> bool:
        """Clear a rule's circuit-breaker demotion; its later reviews are counted from now.

        Returns True only when a demotion was cleared. An unknown rule, or a rule that is not
        demoted, changes nothing and returns False: a restore never rewrites the status the
        registry gives a card (DISABLED or ADVISORY_ONLY there stays so), and a rule that was not
        demoted must not have its review window reset.
        """
        if not self.rule_known(rule_id) or not self.is_demoted(rule_id):
            return False
        self._rule_state[rule_id] = {
            "status": RESTORED,
            "reason": None,
            "counted_from": datetime.now(UTC).isoformat(),
        }
        self._save_rule_state()
        return True
