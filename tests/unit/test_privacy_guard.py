"""Path guard: refuses ROADSTER_PRIVATE and Demo/NH* material before it is opened."""

from __future__ import annotations

from pathlib import Path

import pytest
from roadster.privacy import ForbiddenPathError, guard_path


@pytest.fixture
def private_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "private-root"
    monkeypatch.setenv("ROADSTER_PRIVATE", str(root))
    monkeypatch.delenv("ROADSTER_DEPLOY", raising=False)
    return root


def test_path_inside_roadster_private_is_refused(private_root: Path) -> None:
    with pytest.raises(ForbiddenPathError, match="ROADSTER_PRIVATE"):
        guard_path(private_root / "NH-EXAMPLE" / "x.pdf")


def test_path_under_demo_nh_folder_is_refused(tmp_path: Path, private_root: Path) -> None:
    with pytest.raises(ForbiddenPathError, match="Demo"):
        guard_path(tmp_path / "Demo" / "NH-EXAMPLE" / "x.pdf")


def test_ordinary_path_is_accepted(tmp_path: Path, private_root: Path) -> None:
    target = tmp_path / "ordinary" / "x.pdf"
    assert guard_path(target) == target.resolve()
