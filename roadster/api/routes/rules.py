"""Rules routes: list rules and record officer "not useful" feedback through the circuit breaker."""

from __future__ import annotations

from dataclasses import asdict
from typing import Any

from fastapi import APIRouter, HTTPException
from roadster.circuit import SYNTHETIC_RULES, CircuitBreaker

router = APIRouter(prefix="/api/rules", tags=["rules"])

_breaker = CircuitBreaker(SYNTHETIC_RULES)


def _known(rule_id: str) -> None:
    if rule_id not in {rule.rule_id for rule in _breaker.list_rules()}:
        raise HTTPException(status_code=404, detail="unknown rule")


@router.get("")
def list_rules() -> list[dict[str, Any]]:
    return [
        asdict(rule) | {"effective_tier": rule.effective_tier} for rule in _breaker.list_rules()
    ]


@router.post("/{rule_id}/not-useful")
def mark_not_useful(rule_id: str) -> dict[str, Any]:
    _known(rule_id)
    rule = _breaker.not_useful(rule_id)
    return asdict(rule) | {"effective_tier": rule.effective_tier}


@router.post("/{rule_id}/restore")
def restore_rule(rule_id: str) -> dict[str, Any]:
    _known(rule_id)
    rule = _breaker.restore(rule_id)
    return asdict(rule) | {"effective_tier": rule.effective_tier}
