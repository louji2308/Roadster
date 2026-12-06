"""Black-box tests for tools/design_lint.py (P0/L0B, ui-owned lane path)."""

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
LINTER = ROOT / "tools" / "design_lint.py"


def run_linter(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(LINTER), *args],
        capture_output=True,
        text=True,
        check=False,
    )


def test_selftest_passes() -> None:
    result = run_linter("--selftest")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "PASS" in result.stdout


def test_seeded_violation_is_rejected(tmp_path: Path) -> None:
    bad = tmp_path / "bad.css"
    bad.write_text(
        ".cta { background: #4da2ff; border-radius: 8px; }\n", encoding="utf-8"
    )

    result = run_linter(str(tmp_path))

    assert result.returncode == 1
    assert "[R3]" in result.stdout
    assert "[R4]" in result.stdout


def test_clean_fixture_is_silent(tmp_path: Path) -> None:
    good = tmp_path / "good.css"
    good.write_text(
        ".card { border-radius: 28px; }\n.pill { border-radius: 1600px; }\n",
        encoding="utf-8",
    )

    result = run_linter(str(tmp_path))

    assert result.returncode == 0, result.stdout + result.stderr
    assert "clean" in result.stdout
