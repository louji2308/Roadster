import json

from roadster import REPO_ROOT
from roadster.assure.runner import run_assurance

MANIFEST = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"


def _manifest() -> dict:
    return json.loads(MANIFEST.read_text(encoding="utf-8"))


def _read(path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _write_findings(path, findings: list[dict]) -> None:
    path.write_text(json.dumps(findings), encoding="utf-8")


def _finding(family: str, verdict: str = "CONFLICT") -> dict:
    return {"id": f"F-{family}-{verdict}", "family": family, "verdict": verdict}


def test_not_run_when_findings_absent(tmp_path) -> None:
    result = run_assurance(
        findings=tmp_path / "absent.json",
        extraction=tmp_path / "absent-extraction.json",
        out=tmp_path / "out",
    )
    board = _read(tmp_path / "out" / "scoreboard.json")
    assert board["status"] == "not run"
    assert board["run_id"] is None
    assert board["accuracy"] is None
    assert board["hard_negatives"] is None
    assert board["misses"] and all(m["reason"] == "not run" for m in board["misses"])
    assert all(row["recall"] is None and row["precision"] is None for row in board["families"])
    assert result.coverage["status"] == "not run"
    assert _read(tmp_path / "out" / "coverage.json")["status"] == "not run"


def test_perfect_run_scores_every_defect_and_stays_silent_on_hard_negatives(tmp_path) -> None:
    findings = [_finding(d["family"]) for d in _manifest()["defects"] if not d["must_stay_silent"]]
    path = tmp_path / "findings.json"
    _write_findings(path, findings)
    board = run_assurance(
        findings=path, extraction=tmp_path / "none.json", out=tmp_path / "out"
    ).scoreboard
    assert board["status"] == "scored"
    assert board["run_id"].startswith("run-")
    assert board["accuracy"]["recall"] == 1.0
    assert board["accuracy"]["precision"] == 1.0
    assert board["accuracy"]["false_negatives"] == 0
    assert board["misses"] == []
    assert board["hard_negatives"]["violations"] == 0
    assert board["hard_negatives"]["silent_rate"]["value"] == 1.0


def test_misses_and_hard_negative_violation_are_reported(tmp_path) -> None:
    findings = [_finding("D01"), _finding("H01")]
    path = tmp_path / "findings.json"
    _write_findings(path, findings)
    board = run_assurance(findings=path, out=tmp_path / "out").scoreboard
    d01 = next(row for row in board["families"] if row["family"] == "D01")
    assert d01["detected"] == 1
    assert d01["recall"]["value"] == 1.0
    assert d01["recall"]["wilson95"] is not None
    assert board["hard_negatives"]["violations"] == 1
    assert board["accuracy"]["false_positives"] == 1
    assert board["accuracy"]["false_negatives"] > 0
    assert any(m["family"] == "D02" and m["reason"] for m in board["misses"])


def test_non_conflict_verdicts_are_not_detections(tmp_path) -> None:
    path = tmp_path / "findings.json"
    _write_findings(path, [_finding("D01", verdict="INCONCLUSIVE")])
    board = run_assurance(findings=path, out=tmp_path / "out").scoreboard
    d01 = next(row for row in board["families"] if row["family"] == "D01")
    assert d01["detected"] == 0
    assert d01["recall"]["value"] == 0.0
    assert d01["precision"] is None


def test_coverage_names_unreadable_pages(tmp_path) -> None:
    extraction = tmp_path / "extraction.json"
    extraction.write_text(
        json.dumps(
            {
                "documents": [
                    {
                        "doc_id": "SCH_B",
                        "pages": [{"page": 2, "kind": "text"}, {"page": 1, "kind": "unreadable"}],
                    }
                ]
            }
        ),
        encoding="utf-8",
    )
    result = run_assurance(
        findings=tmp_path / "absent.json", extraction=extraction, out=tmp_path / "out"
    )
    document = result.coverage["documents"][0]
    assert document["eligible"] == 2
    assert document["checked"] == 1
    assert document["unreadable_pages"] == [1]
    assert result.scoreboard["coverage"][0]["rule_id"] == "SCH_B"
