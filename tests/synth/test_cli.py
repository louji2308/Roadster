"""``roadster synth`` CLI: render, check, and fail loudly on bad input."""

from __future__ import annotations

import shutil
from pathlib import Path

from roadster import REPO_ROOT
from roadster.cli import main

COMMITTED = REPO_ROOT / "fixtures" / "synthetic" / "seed-0"


def test_synth_renders_a_package(tmp_path: Path, capsys) -> None:
    out = tmp_path / "out"
    assert main(["synth", "--seed", "11", "--out", str(out)]) == 0
    assert (out / "manifest.json").is_file()
    printed = capsys.readouterr().out
    assert "synth seed 11 (train)" in printed
    assert "defects" in printed


def test_synth_check_reproduces_committed_fixture(capsys) -> None:
    assert main(["synth", "--seed", "0", "--check"]) == 0
    assert "synth check OK" in capsys.readouterr().out


def test_synth_check_rejects_missing_fixture(tmp_path: Path, capsys) -> None:
    assert main(["synth", "--seed", "0", "--check", "--out", str(tmp_path / "empty")]) == 2
    assert "no manifest" in capsys.readouterr().err


def test_synth_check_reports_byte_drift(tmp_path: Path, capsys) -> None:
    tampered = tmp_path / "tampered"
    shutil.copytree(COMMITTED, tampered)
    schedule = tampered / "schedules" / "schedule_a.pdf"
    schedule.write_bytes(schedule.read_bytes() + b"\n")
    assert main(["synth", "--seed", "0", "--check", "--out", str(tampered)]) == 1
    assert "MISMATCH" in capsys.readouterr().err


def test_synth_renders_a_metamorphic_variant(tmp_path: Path, capsys) -> None:
    out = tmp_path / "variant"
    assert main(["synth", "--seed", "5", "--out", str(out), "--metamorphic", "reorder"]) == 0
    import json

    manifest = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["variant"]["transform"] == "reorder"
    assert "presentation only" in manifest["variant"]["note"]
    assert "reorder" in capsys.readouterr().out


def test_synth_rejects_negative_seed(capsys) -> None:
    assert main(["synth", "--seed", "-1"]) == 2
    assert "non-negative" in capsys.readouterr().err
