"""Known-answer tests for tools/score_labels.py (P10-09). Every case is built in code."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
_SPEC = importlib.util.spec_from_file_location("score_labels", ROOT / "tools" / "score_labels.py")
assert _SPEC and _SPEC.loader
score_labels = importlib.util.module_from_spec(_SPEC)
sys.modules["score_labels"] = score_labels
_SPEC.loader.exec_module(score_labels)

HEADER = "finding_id,family,label,labeller,labelled_on,basis_code\n"


def _row(fid: str, label: str, labeller: str = "reviewer-a") -> dict[str, str]:
    return {
        "finding_id": fid,
        "family": "FAM",
        "label": label,
        "labeller": labeller,
        "labelled_on": "2026-12-13",
        "basis_code": "B1",
    }


def test_precision_counts_true_defects_over_decided_labels() -> None:
    rows = [_row("a", "TRUE_DEFECT"), _row("b", "TRUE_DEFECT"), _row("c", "NOT_DEFECT")]
    result = score_labels.score(rows)
    assert result.precision == pytest.approx(2 / 3)
    assert result.interval is not None
    low, high = result.interval
    assert 0 <= low < 2 / 3 < high <= 1


def test_unsure_is_excluded_and_counted() -> None:
    rows = [_row("a", "TRUE_DEFECT"), _row("b", "UNSURE")]
    result = score_labels.score(rows)
    assert result.unsure == 1
    assert result.precision == 1.0


def test_no_decided_labels_gives_no_precision_not_zero() -> None:
    result = score_labels.score([_row("a", "UNSURE")])
    assert result.precision is None
    assert result.interval is None
    assert "Precision: none yet" in score_labels.report(result)


def test_labelled_id_missing_from_the_run_is_excluded() -> None:
    rows = [_row("a", "TRUE_DEFECT"), _row("stale", "NOT_DEFECT")]
    result = score_labels.score(rows, known_ids={"a"})
    assert result.unknown_ids == 1
    assert result.not_defects == 0
    assert result.precision == 1.0


def test_report_always_says_recall_is_not_measured() -> None:
    text = score_labels.report(score_labels.score([_row("a", "TRUE_DEFECT")]))
    assert "Recall: not measured" in text


def test_a_labels_file_with_an_unknown_label_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "labels.csv"
    path.write_text(HEADER + "a,FAM,MAYBE,reviewer-a,2026-12-13,B1\n", encoding="utf-8")
    with pytest.raises(score_labels.LabelError):
        score_labels.read_labels(path)


def test_a_row_without_a_labeller_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "labels.csv"
    path.write_text(HEADER + "a,FAM,TRUE_DEFECT,,2026-12-13,B1\n", encoding="utf-8")
    with pytest.raises(score_labels.LabelError, match="labeller"):
        score_labels.read_labels(path)


def test_a_duplicate_finding_id_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "labels.csv"
    path.write_text(
        HEADER
        + "a,FAM,TRUE_DEFECT,reviewer-a,2026-12-13,B1\n"
        + "a,FAM,NOT_DEFECT,reviewer-a,2026-12-13,B1\n",
        encoding="utf-8",
    )
    with pytest.raises(score_labels.LabelError, match="more than once"):
        score_labels.read_labels(path)


def test_a_file_with_the_wrong_columns_is_refused(tmp_path: Path) -> None:
    path = tmp_path / "labels.csv"
    path.write_text("finding_id,label\na,TRUE_DEFECT\n", encoding="utf-8")
    with pytest.raises(score_labels.LabelError, match="columns"):
        score_labels.read_labels(path)


def test_a_blank_sheet_lists_each_finding_with_empty_label_columns(tmp_path: Path) -> None:
    import json

    findings = tmp_path / "findings.json"
    findings.write_text(
        json.dumps(
            {"findings": [{"id": "f2", "family": "ATTR-DRIFT"}, {"id": "f1", "family": "STRUCT-MISSING"}]}
        ),
        encoding="utf-8",
    )
    sheet = score_labels.blank_sheet(findings)
    assert sheet.splitlines() == [
        "finding_id,family,label,labeller,labelled_on,basis_code",
        "f1,STRUCT-MISSING,,,,",
        "f2,ATTR-DRIFT,,,,",
    ]
    # An unfilled sheet cannot be scored as labelled: every row lacks a label.
    path = tmp_path / "labels.csv"
    path.write_text(sheet, encoding="utf-8")
    with pytest.raises(score_labels.LabelError):
        score_labels.read_labels(path)


def test_template_mode_never_overwrites_an_existing_sheet(tmp_path: Path) -> None:
    findings = tmp_path / "findings.json"
    findings.write_text('{"findings": []}', encoding="utf-8")
    target = tmp_path / "labels.csv"
    target.write_text("keep", encoding="utf-8")
    assert score_labels.main([str(target), "--findings", str(findings), "--template"]) == 2
    assert target.read_text(encoding="utf-8") == "keep"
    fresh = tmp_path / "new.csv"
    assert score_labels.main([str(fresh), "--findings", str(findings), "--template"]) == 0
    assert fresh.read_text(encoding="utf-8").startswith("finding_id,family")
