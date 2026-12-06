"""JSON response helpers shared by the app and its routers. Decimals stay exact strings on the wire."""

from __future__ import annotations

import json
from typing import Any

from contracts.models import ApiError, Mode
from fastapi.responses import JSONResponse


def payload_of(value: Any) -> Any:
    if hasattr(value, "model_dump_json"):
        return json.loads(value.model_dump_json())
    return value


def json_response(payload: Any, mode: Mode, status_code: int = 200) -> JSONResponse:
    """Serialise a contract model without Float coercion and stamp the data mode."""
    return JSONResponse(
        content=payload_of(payload),
        status_code=status_code,
        headers={"X-Roadster-Mode": mode.value},
    )


def error_response(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status,
        content=ApiError(code=code, message=message).model_dump(mode="json"),
        headers={"X-Roadster-Mode": Mode.SYNTHETIC.value},
    )
