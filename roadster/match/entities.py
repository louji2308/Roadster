"""Rule-based entity matcher: table rows ↔ ledger assets.

A row and an asset are the same thing only when a rule says the text describes that
asset type *and* their chainages agree inside that rule's tolerance. The matcher never
falls back to "closest asset anywhere": a row that cannot be matched is reported with a
reason so the officer sees what the pipeline could not tie together (AGENTS §2.2).

No model is involved. Rules are YAML data (``entity_rules.yaml``); tolerances are
reading tolerances in metres, held as ``Decimal``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

import yaml
from contracts.models import Asset

DEFAULT_PATH = Path(__file__).resolve().parent / "entity_rules.yaml"

NO_RULE = "NO_RULE"
NO_CHAINAGE = "NO_CHAINAGE"
NO_ASSET = "NO_ASSET"
AMBIGUOUS = "AMBIGUOUS"
RULE_AMBIGUOUS = "RULE_AMBIGUOUS"

_WORDS = re.compile(r"[^0-9a-z]+")


class RuleError(ValueError):
    """The entity rule table is malformed or self-contradictory."""


def _normalise_text(text: str) -> str:
    return " ".join(_WORDS.sub(" ", text.casefold()).split())


@dataclass(frozen=True, slots=True)
class MatchRule:
    """One rule: a text hint names an asset type within a chainage tolerance."""

    id: str
    asset_type: str
    keywords: tuple[str, ...]
    tolerance_m: Decimal

    def matches_text(self, text: str) -> int:
        """Length of the longest keyword present in ``text`` (0 when none)."""

        haystack = _normalise_text(text)
        best = 0
        for keyword in self.keywords:
            needle = _normalise_text(keyword)
            if not needle:
                continue
            if re.search(rf"(?<![0-9a-z]){re.escape(needle)}(?![0-9a-z])", haystack):
                best = max(best, len(needle))
        return best


@dataclass(frozen=True, slots=True)
class EntityRow:
    """A table row that may describe an asset."""

    key: str
    text: str
    chainage_m: Decimal | None = None


@dataclass(frozen=True, slots=True)
class Assignment:
    """A row tied to an asset by a rule, with the signed chainage difference."""

    row_key: str
    asset_id: str
    rule_id: str
    delta_m: Decimal


@dataclass(frozen=True, slots=True)
class UnmatchedRow:
    row_key: str
    reason: str


@dataclass(frozen=True, slots=True)
class MatchReport:
    assignments: tuple[Assignment, ...] = ()
    unmatched_rows: tuple[UnmatchedRow, ...] = ()
    unmatched_assets: tuple[str, ...] = ()

    def assigned_asset_ids(self) -> tuple[str, ...]:
        return tuple(item.asset_id for item in self.assignments)

    def reason_for(self, row_key: str) -> str | None:
        for item in self.unmatched_rows:
            if item.row_key == row_key:
                return item.reason
        return None


def load_rules(path: Path | None = None) -> tuple[MatchRule, ...]:
    """Read and validate the entity rule table."""

    source = path or DEFAULT_PATH
    payload = yaml.safe_load(source.read_text(encoding="utf-8"))
    if not isinstance(payload, dict) or not isinstance(payload.get("rules"), list):
        raise RuleError(f"{source.name}: expected a mapping with a 'rules' list")

    rules: list[MatchRule] = []
    seen: set[str] = set()
    for entry in payload["rules"]:
        if not isinstance(entry, dict):
            raise RuleError(f"{source.name}: rule entry is not a mapping")
        rule_id = entry.get("id")
        asset_type = entry.get("asset_type")
        keywords = entry.get("keywords")
        tolerance = entry.get("tolerance_m")
        if not isinstance(rule_id, str) or not rule_id.strip():
            raise RuleError(f"{source.name}: rule needs a non-empty id")
        if rule_id in seen:
            raise RuleError(f"{source.name}: duplicate rule id {rule_id!r}")
        if not isinstance(asset_type, str) or not asset_type.strip():
            raise RuleError(f"{source.name}: rule {rule_id!r} needs an asset_type")
        if not isinstance(keywords, list) or not keywords:
            raise RuleError(f"{source.name}: rule {rule_id!r} needs a non-empty keyword list")
        if not all(isinstance(item, str) and item.strip() for item in keywords):
            raise RuleError(f"{source.name}: rule {rule_id!r} has an empty keyword")
        if isinstance(tolerance, bool) or not isinstance(tolerance, (int, float, str)):
            raise RuleError(f"{source.name}: rule {rule_id!r} needs a numeric tolerance_m")
        try:
            tolerance_m = Decimal(str(tolerance))
        except ArithmeticError as exc:  # pragma: no cover - str(Decimal) always parses
            raise RuleError(f"{source.name}: rule {rule_id!r} tolerance is not a number") from exc
        if tolerance_m < 0:
            raise RuleError(f"{source.name}: rule {rule_id!r} tolerance must be >= 0")
        seen.add(rule_id)
        rules.append(
            MatchRule(
                id=rule_id,
                asset_type=asset_type.strip(),
                keywords=tuple(item.strip() for item in keywords),
                tolerance_m=tolerance_m,
            )
        )
    if not rules:
        raise RuleError(f"{source.name}: no rules defined")
    return tuple(rules)


def _rule_for(row: EntityRow, rules: tuple[MatchRule, ...]) -> MatchRule | UnmatchedRow:
    scored = [(rule.matches_text(row.text), rule) for rule in rules]
    hits = [(score, rule) for score, rule in scored if score > 0]
    if not hits:
        return UnmatchedRow(row.key, NO_RULE)
    best = max(score for score, _ in hits)
    winners = {rule.id: rule for score, rule in hits if score == best}
    if len(winners) > 1:
        return UnmatchedRow(row.key, RULE_AMBIGUOUS)
    return next(iter(winners.values()))


def match_entities(
    rows: list[EntityRow] | tuple[EntityRow, ...],
    assets: list[Asset] | tuple[Asset, ...],
    rules: tuple[MatchRule, ...] | None = None,
) -> MatchReport:
    """Tie rows to assets; report every row and asset that stays unmatched."""

    rule_table = rules if rules is not None else load_rules()
    taken: set[str] = set()
    assignments: list[Assignment] = []
    unmatched: list[UnmatchedRow] = []

    for row in rows:
        rule = _rule_for(row, rule_table)
        if isinstance(rule, UnmatchedRow):
            unmatched.append(rule)
            continue
        if row.chainage_m is None:
            unmatched.append(UnmatchedRow(row.key, NO_CHAINAGE))
            continue

        candidates: list[tuple[Decimal, str]] = []
        for asset in assets:
            if asset.id in taken or asset.asset_type != rule.asset_type:
                continue
            if asset.chainage_m is None:
                continue
            delta = row.chainage_m - asset.chainage_m
            if abs(delta) <= rule.tolerance_m:
                candidates.append((delta, asset.id))
        if not candidates:
            unmatched.append(UnmatchedRow(row.key, NO_ASSET))
            continue

        nearest = min(abs(delta) for delta, _ in candidates)
        winners = {asset_id for delta, asset_id in candidates if abs(delta) == nearest}
        if len(winners) > 1:
            unmatched.append(UnmatchedRow(row.key, AMBIGUOUS))
            continue
        asset_id = winners.pop()
        delta = next(delta for delta, candidate in candidates if candidate == asset_id)
        taken.add(asset_id)
        assignments.append(
            Assignment(row_key=row.key, asset_id=asset_id, rule_id=rule.id, delta_m=delta)
        )

    unmatched_assets = tuple(
        sorted(asset.id for asset in assets if asset.id not in taken)
    )
    return MatchReport(
        assignments=tuple(assignments),
        unmatched_rows=tuple(unmatched),
        unmatched_assets=unmatched_assets,
    )
