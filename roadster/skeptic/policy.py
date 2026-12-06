"""Severity policy loaded from policy/severity.yaml (O-owned; read only here)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

import yaml
from contracts.models import Provenance, Severity

POLICY_PATH = Path(__file__).resolve().parents[2] / "policy" / "severity.yaml"


@dataclass(frozen=True)
class SeverityPolicy:
    version: int
    order: tuple[Severity, ...]
    default_max_without_provenance: Severity
    critical_provenance: frozenset[Provenance]
    critical_min_reads: int
    families: dict[str, Severity]

    def rank(self, severity: Severity) -> int:
        return self.order.index(severity)


def load_policy(path: Path = POLICY_PATH) -> SeverityPolicy:
    raw = cast(dict[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))
    critical = cast(dict[str, Any], raw.get("critical_requires", {}))
    return SeverityPolicy(
        version=int(raw["version"]),
        order=tuple(Severity(s) for s in raw["severity_order"]),
        default_max_without_provenance=Severity(raw["default_max_without_provenance"]),
        critical_provenance=frozenset(Provenance(p) for p in critical.get("provenance", [])),
        critical_min_reads=int(critical.get("independent_agreeing_reads", 2)),
        families={
            str(k): Severity(v) for k, v in cast(dict[str, str], raw.get("families", {})).items()
        },
    )
