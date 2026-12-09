"""Recall statement: not measured unless a labelled-set file exists, and the file is never opened."""

from __future__ import annotations

from pathlib import Path

import pytest
from roadster.metrics.recall import LABELLED_SET_PRESENT, NOT_MEASURED, recall_statement

SENTINEL = "SENTINEL-LABEL-CONTENT"


@pytest.fixture()
def private_root(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    root = tmp_path / "private"
    root.mkdir()
    monkeypatch.setenv("ROADSTER_PRIVATE", str(root))
    return root


def test_no_labels_folder_means_not_measured(private_root: Path) -> None:
    assert recall_statement() == "Recall: not measured — no labelled set for this run"
    assert recall_statement() == NOT_MEASURED


def test_empty_labels_folder_means_not_measured(private_root: Path) -> None:
    (private_root / "labels").mkdir()
    assert recall_statement() == NOT_MEASURED


def test_labels_file_present_returns_labelled_statement_without_reading_it(
    private_root: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    labels = private_root / "labels"
    labels.mkdir()
    (labels / "set.csv").write_text(SENTINEL, encoding="utf-8")

    def refuse(*_args: object, **_kwargs: object) -> None:
        raise AssertionError("the labels file must not be opened")

    monkeypatch.setattr(Path, "open", refuse)
    monkeypatch.setattr(Path, "read_text", refuse)
    monkeypatch.setattr(Path, "read_bytes", refuse)

    statement = recall_statement()
    assert statement == LABELLED_SET_PRESENT
    assert SENTINEL not in statement
