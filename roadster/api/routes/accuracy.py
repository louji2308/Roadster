"""Accuracy route: no number is returned unless a recorded run produced one."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter

router = APIRouter(prefix="/api", tags=["accuracy"])


@router.get("/accuracy")
def get_accuracy() -> dict[str, Any]:
    return {"mode": "SYNTHETIC", "run_id": None, "accuracy": None, "coverage": []}
