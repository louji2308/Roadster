"""Path guard for assurance inputs and outputs.

Assurance reads frozen test seeds only. Any path under ROADSTER_PRIVATE or any
`Demo` directory is refused before it is opened.
"""

from __future__ import annotations

import os
from pathlib import Path

from roadster.api.deploy import is_deployed, refused_reason

PRIVATE_ENV = "ROADSTER_PRIVATE"
REFUSED_DIR_NAME = "demo"


class ForbiddenPathError(ValueError):
    """Raised when an assurance path points at private or sample material."""


def private_root() -> Path:
    configured = os.environ.get(PRIVATE_ENV)
    base = Path(configured) if configured else Path.home() / "roadster-private"
    return base.expanduser().resolve()


def guard_path(path: str | os.PathLike[str]) -> Path:
    resolved = Path(path).expanduser().resolve()
    root = private_root()
    if resolved == root or root in resolved.parents:
        raise ForbiddenPathError(f"refused: {resolved.name} is under ROADSTER_PRIVATE")
    if any(part.lower() == REFUSED_DIR_NAME for part in resolved.parts):
        raise ForbiddenPathError(f"refused: {resolved.name} is inside a Demo directory")
    if is_deployed():
        reason = refused_reason(resolved)
        if reason is not None:
            raise ForbiddenPathError(f"refused in deployed mode: {reason}")
    return resolved
