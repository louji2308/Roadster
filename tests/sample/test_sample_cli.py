"""Sample commands on a synthetic stand-in only: seed 0 copied into a temporary private root."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

import pytest
from roadster import REPO_ROOT, sample_cli
from roadster.cli import main
from roadster.sample_cli import FINDINGS_FILE

SEED = REPO_ROOT / "fixtures" / "synthetic" / "seed-0"
ALLOWED_LINE = re.compile(r"^(sample-\w+ · |  )[A-Za-z0-9 ·.,:%()=/_+\-]*$|^$")
ENUM_LABEL = re.compile(r"^[A-Z][A-Z_]*$")


def _leaf_strings(node: Any) -> list[str]:
    if isinstance(node, dict):
        return [leaf for value in node.values() for leaf in _leaf_strings(value)]
    if isinstance(node, list):
        return [leaf for value in node for leaf in _leaf_strings(value)]
    return [node] if isinstance(node, str) else []


@pytest.fixture
def private_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "private"
    shutil.copytree(SEED, root / "sample")
    monkeypatch.setenv("ROADSTER_PRIVATE", str(root))
    monkeypatch.setattr(sample_cli, "RUN_DIR", tmp_path / "out")
    return root


def _assert_numbers_and_labels(stdout: str, manifest: dict[str, Any]) -> None:
    for line in stdout.splitlines():
        assert ALLOWED_LINE.match(line), f"unexpected output line: {line!r}"
    for leaf in _leaf_strings(manifest):
        if len(leaf) >= 5 and not ENUM_LABEL.match(leaf):
            token = rf"(?<![\w-]){re.escape(leaf)}(?![\w-])"
            assert re.search(token, stdout) is None, "a manifest string leaked into output"


def test_recon_run_and_summary_print_structure_only(private_root, capsys) -> None:
    manifest = json.loads((SEED / "manifest.json").read_text(encoding="utf-8"))

    assert main(["sample-recon"]) == 0
    recon = capsys.readouterr().out
    assert recon.startswith("sample-recon · files ")
    assert "inventory digest " in recon
    _assert_numbers_and_labels(recon, manifest)

    assert main(["sample-run"]) == 0
    run = capsys.readouterr().out
    assert "findings " in run
    _assert_numbers_and_labels(run, manifest)
    assert (sample_cli.RUN_DIR / sample_cli.RUN_RECORD).is_file()

    assert main(["sample-summary"]) == 0
    summary = capsys.readouterr().out
    assert "verdicts " in summary and "severities " in summary and "coverage " in summary
    _assert_numbers_and_labels(summary, manifest)


def test_refuses_sample_folder_inside_repository(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    probe = REPO_ROOT / ".private" / "sample-refusal-probe"
    (probe / "sample").mkdir(parents=True)
    monkeypatch.setenv("ROADSTER_PRIVATE", str(probe))
    try:
        assert main(["sample-recon"]) == 2
        captured = capsys.readouterr()
        assert "inside the repository" in captured.err
        assert str(REPO_ROOT) not in captured.err
        assert captured.out == ""
    finally:
        shutil.rmtree(probe, ignore_errors=True)


def test_run_accepts_folder_without_manifest(private_root: Path, capsys) -> None:
    (private_root / "sample" / "manifest.json").unlink()
    assert main(["sample-run"]) == 0
    captured = capsys.readouterr()
    assert "documents " in captured.out
    assert captured.err == ""


def test_export_packages_structure_only_outputs(
    private_root: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    export = tmp_path / "export"
    monkeypatch.setattr(sample_cli, "EXPORT_DIR", export)

    assert main(["sample-run"]) == 0
    capsys.readouterr()
    assert main(["sample-export"]) == 0
    assert capsys.readouterr().out.startswith("sample-export · files 3 ")

    assert export.is_dir()
    exported = sorted(path for path in export.iterdir() if path.is_file())
    assert [path.name for path in exported] == [FINDINGS_FILE, "run.json", "summary.txt"]
    assert all(path.suffix in {".json", ".txt"} for path in exported)
    assert (export / "summary.txt").read_text(encoding="utf-8").startswith("sample-summary · ")

    inputs = {
        hashlib.sha256(path.read_bytes()).hexdigest()
        for path in (private_root / "sample").rglob("*")
        if path.is_file()
    }
    for path in exported:
        assert hashlib.sha256(path.read_bytes()).hexdigest() not in inputs


@pytest.mark.skipif(not (REPO_ROOT / ".git").exists(), reason="needs a git repository (absent in the source archive)")
def test_export_refuses_unignored_folder_inside_repository(
    private_root: Path, monkeypatch: pytest.MonkeyPatch, capsys
) -> None:
    probe = REPO_ROOT / "submission" / "sample-export-refusal-probe"
    monkeypatch.setattr(sample_cli, "EXPORT_DIR", probe)
    assert main(["sample-export"]) == 2
    captured = capsys.readouterr()
    assert "not git-ignored" in captured.err
    assert captured.out == ""
    assert not probe.exists()


def test_summary_refuses_before_any_run(private_root, capsys) -> None:
    assert main(["sample-summary"]) == 2
    captured = capsys.readouterr()
    assert "run sample-run first" in captured.err
    assert str(private_root) not in captured.err
