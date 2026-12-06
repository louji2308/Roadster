"""Coverage route: synthetic coverage certificate until a recorded run exists."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["coverage"])

SYNTHETIC_COVERAGE: dict[str, Any] = {
    "mode": "SYNTHETIC",
    "run_id": "SYN-UI-RUN-01",
    "coverage": [
        {
            "rule_id": "SYN-UI-RULE-01",
            "eligible": 10,
            "checked": 8,
            "reviewed": 0,
            "unassessed": 2,
            "unreadable_pages": [3],
        }
    ],
}


@router.get("/coverage")
def get_coverage() -> dict[str, Any]:
    return SYNTHETIC_COVERAGE
