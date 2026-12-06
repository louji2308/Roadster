"""Verify the generated TypeScript client stays in sync with OpenAPI."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def test_generate_client_check() -> None:
    result = subprocess.run(
        [sys.executable, "-m", "roadster.api.generate_client", "--check"],
        cwd=ROOT,
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stdout + result.stderr
