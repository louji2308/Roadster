import pytest
from roadster.assure.paths import ForbiddenPathError, guard_path
from roadster.assure.runner import run_assurance


def test_refuses_demo_directory(tmp_path) -> None:
    with pytest.raises(ForbiddenPathError):
        guard_path(tmp_path / "Demo" / "findings.json")


def test_refuses_demo_directory_case_insensitively(tmp_path) -> None:
    with pytest.raises(ForbiddenPathError):
        guard_path(tmp_path / "demo" / "out")


def test_refuses_roadster_private(tmp_path, monkeypatch) -> None:
    private = tmp_path / "private-root"
    monkeypatch.setenv("ROADSTER_PRIVATE", str(private))
    with pytest.raises(ForbiddenPathError):
        guard_path(private / "sample" / "findings.json")


def test_accepts_ordinary_path(tmp_path, monkeypatch) -> None:
    monkeypatch.setenv("ROADSTER_PRIVATE", str(tmp_path / "private-root"))
    assert guard_path(tmp_path / "out" / "scoreboard.json").name == "scoreboard.json"


def test_run_refuses_demo_input_before_reading(tmp_path) -> None:
    with pytest.raises(ForbiddenPathError):
        run_assurance(findings=tmp_path / "Demo" / "findings.json", out=tmp_path / "out")
    assert not (tmp_path / "out").exists()
