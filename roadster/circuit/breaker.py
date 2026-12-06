"""Rule circuit breaker: repeated "not useful" marks demote a rule to ADVISORY.

Only confidence-free presentation changes happen here. Severity still comes from policy;
a demotion is an officer-facing tier override that is always logged and reversible.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime

DEMOTE_AFTER = 6
ADVISORY = "ADVISORY"


@dataclass
class RuleState:
    rule_id: str
    title: str
    base_tier: str
    open_findings: int
    not_useful: int = 0
    demoted: bool = False
    log: list[str] = field(default_factory=list)

    @property
    def effective_tier(self) -> str:
        return ADVISORY if self.demoted else self.base_tier


def _stamp() -> str:
    return datetime.now(UTC).strftime("%H:%M:%S")


class CircuitBreaker:
    """In-memory store for rule tiers; the API process owns one instance."""

    def __init__(self, rules: list[RuleState]) -> None:
        self._rules = {rule.rule_id: rule for rule in rules}
        self._lock = threading.Lock()

    def list_rules(self) -> list[RuleState]:
        with self._lock:
            return [self._copy(rule) for rule in self._rules.values()]

    def not_useful(self, rule_id: str) -> RuleState:
        with self._lock:
            rule = self._rules[rule_id]
            if not rule.demoted:
                rule.not_useful += 1
                if rule.not_useful >= DEMOTE_AFTER:
                    rule.demoted = True
                    rule.log.append(f"{_stamp()} | {rule_id} | DEMOTED to ADVISORY")
                else:
                    rule.log.append(
                        f"{_stamp()} | {rule_id} | not-useful {rule.not_useful}/{DEMOTE_AFTER}"
                    )
            return self._copy(rule)

    def restore(self, rule_id: str) -> RuleState:
        with self._lock:
            rule = self._rules[rule_id]
            rule.demoted = False
            rule.not_useful = 0
            rule.log.append(f"{_stamp()} | {rule_id} | restored to {rule.base_tier}")
            return self._copy(rule)

    @staticmethod
    def _copy(rule: RuleState) -> RuleState:
        return RuleState(
            rule_id=rule.rule_id,
            title=rule.title,
            base_tier=rule.base_tier,
            open_findings=rule.open_findings,
            not_useful=rule.not_useful,
            demoted=rule.demoted,
            log=list(rule.log),
        )


SYNTHETIC_RULES: list[RuleState] = [
    RuleState("SYN-UI-RULE-01", "Schedule value matches chapter statement", "MAJOR", 4),
    RuleState("SYN-UI-RULE-02", "Clause 1.3 arithmetic on quantities", "CRITICAL", 2),
    RuleState("SYN-UI-RULE-03", "Numerals against words", "MINOR", 3),
    RuleState("SYN-UI-RULE-04", "Chainage span grammar", "ADVISORY", 1),
]
