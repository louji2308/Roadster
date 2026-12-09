"""Severity policy loaded from policy/severity.yaml (O-owned; read only here)."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any, cast

import yaml
from contracts.models import Provenance, Severity

POLICY_PATH = Path(__file__).resolve().parents[2] / "policy" / "severity.yaml"


@dataclass(frozen=True)
class RulePolicy:
    base_severity: Severity
    max_without_provenance: Severity


@dataclass(frozen=True)
class SeverityPolicy:
    version: int
    order: tuple[Severity, ...]
    default_max_without_provenance: Severity
    critical_provenance: frozenset[Provenance]
    critical_min_reads: int
    rules: dict[str, RulePolicy]
    not_useful_budgets: dict[Severity, Decimal | None] = field(default_factory=dict)
    minimum_reviews_before_demotion: int = 0

    def rank(self, severity: Severity) -> int:
        return self.order.index(severity)


def load_policy(path: Path = POLICY_PATH) -> SeverityPolicy:
    raw = cast(dict[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))
    critical = cast(dict[str, Any], raw.get("critical_requires", {}))
    rules = cast(dict[str, dict[str, str]], raw.get("rules", {}))
    budgets = cast(dict[str, Any], raw.get("not_useful_budgets", {}))
    return SeverityPolicy(
        version=int(raw["version"]),
        order=tuple(Severity(s) for s in raw["severity_order"]),
        default_max_without_provenance=Severity(raw["default_max_without_provenance"]),
        critical_provenance=frozenset(Provenance(p) for p in critical.get("provenance", [])),
        critical_min_reads=int(critical.get("independent_agreeing_reads", 2)),
        rules={
            str(rule_id): RulePolicy(
                base_severity=Severity(entry["base_severity"]),
                max_without_provenance=Severity(entry["max_without_provenance"]),
            )
            for rule_id, entry in rules.items()
        },
        not_useful_budgets={
            Severity(tier): None if value is None else Decimal(str(value))
            for tier, value in budgets.items()
        },
        minimum_reviews_before_demotion=int(raw.get("minimum_reviews_before_demotion", 0)),
    )
