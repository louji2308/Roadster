"""Repository for the P1 API: a synthetic seed plus officer-review persistence.

The store keeps contract models in memory and persists only the small mutable state
(reviews, header mappings, rule status) as JSON under a local data directory. Review
persistence is what the workbench smoke test exercises: a finding marked "Not useful"
must still be "Not useful" after a reload.
"""

from __future__ import annotations

import json
import os
from datetime import UTC, datetime
from pathlib import Path

from contracts.models import (
    Finding,
    Mode,
    Review,
    ReviewStatus,
    RuleCard,
)

from roadster import REPO_ROOT
from roadster.api import mock
from roadster.api.deploy import deployed_data_dir, is_deployed

REVIEW_FILE = "reviews.json"
HEADER_MAP_FILE = "header-map.json"
RULE_STATE_FILE = "rule-state.json"
FINDINGS_FILE = REPO_ROOT / "artifacts" / "e2e" / "findings.json"


def default_data_dir() -> Path:
    """Local, gitignored location for API state (``.private/`` is excluded)."""
    if is_deployed():
        return deployed_data_dir()
    configured = os.environ.get("ROADSTER_DATA_DIR")
    if configured:
        return Path(configured)
    return REPO_ROOT / ".private" / "api-data"


def _candidate_count(payload: object) -> int | None:
    counts = payload.get("counts") if isinstance(payload, dict) else None
    value = counts.get("candidates") if isinstance(counts, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) and value >= 0 else None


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


class Store:
    """Deterministic synthetic repository with local, file-backed review state."""

    mode = Mode.SYNTHETIC

    def __init__(self, data_dir: Path | None = None) -> None:
        self.data_dir = Path(data_dir) if data_dir is not None else default_data_dir()
        self.projects = [mock.PROJECT]
        self.assets = list(mock.ASSETS)
        self.claims = list(mock.CLAIMS)
        self.coverage = list(mock.COVERAGE)
        self.rules = list(mock.RULES)
        self.unmapped_headers = [dict(item) for item in mock.UNMAPPED_HEADERS]
        self.pipeline_findings = not is_deployed() and FINDINGS_FILE.is_file()
        self.candidates: int | None = None
        if self.pipeline_findings:
            payload = json.loads(FINDINGS_FILE.read_text(encoding="utf-8-sig"))
            findings = [Finding.model_validate(item) for item in payload["findings"]]
            if any(finding.mode != Mode.SYNTHETIC for finding in findings):
                raise ValueError("Pipeline findings must be synthetic")
            self.candidates = _candidate_count(payload)
        else:
            findings = mock.FINDINGS
        self.findings = {finding.id: finding for finding in findings}
        self.reviews: dict[str, Review] = {}
        self._header_map: dict[str, str] = {}
        self._rule_state: dict[str, str] = {}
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
        headers = _read_json(self.data_dir / HEADER_MAP_FILE)
        if isinstance(headers, dict):
            self._header_map = {
                str(key): str(value) for key, value in headers.items() if isinstance(value, str)
            }
        rules = _read_json(self.data_dir / RULE_STATE_FILE)
        if isinstance(rules, dict):
            self._rule_state = {
                str(key): str(value) for key, value in rules.items() if isinstance(value, str)
            }
        self._apply_state()

    def _apply_state(self) -> None:
        for rule in self.rules:
            status = self._rule_state.get(rule.id)
            if status in {"ACTIVE", "ADVISORY_ONLY", "DISABLED"}:
                rule.status = status  # type: ignore[assignment]
        self.unmapped_headers = [
            item
            for item in self.unmapped_headers
            if item["observed_header"] not in self._header_map
        ]

    def _save_reviews(self) -> None:
        _atomic_write(
            self.data_dir / REVIEW_FILE,
            {key: value.model_dump(mode="json") for key, value in self.reviews.items()},
        )

    # -- reads -----------------------------------------------------------
    def finding(self, finding_id: str) -> mock.Finding | None:
        return self.findings.get(finding_id)

    def review_for(self, finding_id: str) -> Review | None:
        return self.reviews.get(finding_id)

    def status_of(self, finding_id: str) -> ReviewStatus:
        review = self.reviews.get(finding_id)
        return review.status if review else ReviewStatus.OPEN

    def list_findings(
        self,
        *,
        severity: str | None = None,
        verdict: str | None = None,
        rule: str | None = None,
        status: str | None = None,
        q: str | None = None,
    ) -> list[mock.Finding]:
        needle = q.casefold() if q else None
        selected: list[mock.Finding] = []
        for finding in self.findings.values():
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

    def scoreboard(self) -> dict[str, object]:
        return {
            "mode": self.mode.value,
            "run_id": None,
            "accuracy": None,
            "coverage": self.coverage,
        }

    # -- writes ----------------------------------------------------------
    def add_review(self, review: Review) -> Review:
        if review.finding_id not in self.findings:
            raise KeyError(review.finding_id)
        stored = review.model_copy(update={"ts": review.ts or datetime.now(UTC)})
        self.reviews[stored.finding_id] = stored
        self._save_reviews()
        return stored

    def map_header(self, observed: str, canonical: str) -> None:
        self._header_map[observed] = canonical
        _atomic_write(self.data_dir / HEADER_MAP_FILE, self._header_map)
        self.unmapped_headers = [
            item for item in self.unmapped_headers if item["observed_header"] != observed
        ]

    def restore_rule(self, rule_id: str) -> RuleCard | None:
        for rule in self.rules:
            if rule.id == rule_id:
                rule.status = "ACTIVE"
                self._rule_state[rule_id] = "ACTIVE"
                _atomic_write(self.data_dir / RULE_STATE_FILE, self._rule_state)
                return rule
        return None
