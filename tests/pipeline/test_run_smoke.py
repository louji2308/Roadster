"""The whole run completes on a small package built in code: nothing is skipped silently."""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

from tests.pipeline.test_structured_formats import _kmz, _pptx


def test_cli_run_reads_every_document(tmp_path: Path) -> None:
    package = tmp_path / "package"
    package.mkdir()
    _kmz(package / "alignment.kmz")
    _pptx(package / "slides.pptx")
    result = subprocess.run(
        [
            sys.executable,
            "-m",
            "roadster.cli",
            "run",
            "--package",
            str(package),
            "--project",
            "SMOKE-01",
            "--workspace",
            str(tmp_path / "ws"),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "documents_read 2" in result.stdout
    assert "not_read_files 0" in result.stdout