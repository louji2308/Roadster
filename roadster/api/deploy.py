"""Deployed-mode guard for the public read-only deployment.

With ``ROADSTER_DEPLOY=1`` the API serves REAL data read-only: uploads, imports and runs are
refused with ``DEPLOY_READ_ONLY``, and state lives in a temporary directory because the deployed
bundle is read-only. No synthetic data is served. Startup is refused when the configuration could
reach private or sample material. All checks are path-only: nothing under a refused directory is
opened.
"""

from __future__ import annotations

import os
import tempfile
from collections.abc import Mapping
from pathlib import Path

from roadster import REPO_ROOT

DEPLOY_ENV = "ROADSTER_DEPLOY"
MODE_ENV = "ROADSTER_MODE"
DATA_DIR_ENV = "ROADSTER_DATA_DIR"
PRIVATE_ENV = "ROADSTER_PRIVATE"
DEPLOY_DATA_DIR = Path(tempfile.gettempdir()) / "roadster-api-data"
REFUSED_NAMES = frozenset({".private", "demo"})
REFUSED_SEQUENCES = (("docs", "sample"), ("data", "public"))
_TRUE = frozenset({"1", "true", "yes"})


class DeployConfigError(RuntimeError):
    """Raised at startup when deployed-mode configuration could expose private material."""


def is_deployed(env: Mapping[str, str] | None = None) -> bool:
    source = os.environ if env is None else env
    return source.get(DEPLOY_ENV, "").strip().lower() in _TRUE


def refused_reason(path: str | os.PathLike[str]) -> str | None:
    """Return why a path is refused in deployed mode, or None. Never opens the path."""
    resolved = Path(path).expanduser().resolve()
    parts = [part.lower() for part in resolved.parts]
    for name in REFUSED_NAMES:
        if name in parts:
            return f"'{name}' directory is refused"
    for first, second in REFUSED_SEQUENCES:
        for index in range(len(parts) - 1):
            if parts[index] == first and parts[index + 1] == second:
                return f"'{first}/{second}' directory is refused"
    return None


def check_deployed_config(env: Mapping[str, str] | None = None) -> None:
    """Refuse to start when deployed mode is configured against private or sample paths."""
    source = os.environ if env is None else env
    if not is_deployed(source):
        return
    mode = source.get(MODE_ENV, "").strip().upper()
    if mode not in ("", "REAL"):
        raise DeployConfigError(f"{DEPLOY_ENV}=1 allows {MODE_ENV}=REAL only")
    if source.get(PRIVATE_ENV):
        raise DeployConfigError(f"{PRIVATE_ENV} must not be set when {DEPLOY_ENV}=1")
    configured = source.get(DATA_DIR_ENV)
    if configured:
        reason = refused_reason(configured)
        resolved = Path(configured).expanduser().resolve()
        if reason is None and (resolved == REPO_ROOT or REPO_ROOT in resolved.parents):
            reason = "state must live outside the repository (read-only in deployment)"
        if reason is not None:
            raise DeployConfigError(f"{DATA_DIR_ENV} refused: {reason}")


def deployed_data_dir(env: Mapping[str, str] | None = None) -> Path:
    """Writable state directory for deployed mode: /tmp unless a safe override is given."""
    source = os.environ if env is None else env
    configured = source.get(DATA_DIR_ENV)
    return Path(configured) if configured else DEPLOY_DATA_DIR
