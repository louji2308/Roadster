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


def _finding_for(defect: dict, verdict: str = "CONFLICT") -> dict:
    index = {a["id"]: a for a in _manifest()["anchors"]}
    anchor = index[defect["anchor_ids"][0]]
    evidence = {"doc_id": anchor["doc_id"], "location": anchor["location"]}
    return {
        "id": f"F-{defect['id']}-{verdict}",
        "family": defect["family"],
        "verdict": verdict,
        "evidence_pair": [evidence],
    }


def _finding(family: str, verdict: str = "CONFLICT") -> dict:
    defect = next(d for d in _manifest()["defects"] if d["family"] == family)
    return _finding_for(defect, verdict)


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
    findings = [_finding_for(d) for d in _manifest()["defects"] if not d["must_stay_silent"]]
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
    assert board["accuracy"]["false_positives"] == 0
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


def test_rule_id_matches_defect_by_sheet_and_cell(tmp_path) -> None:
    finding = {
        "id": "F-rule",
        "rule_id": "BOQ-DUPLICATE",
        "verdict": "CONFLICT",
        "evidence_pair": [{"doc_id": "BOQ", "location": {"sheet": "Items", "cell": "B5"}}],
    }
    unmapped = {"id": "F-x", "rule_id": "NOT-A-RULE", "verdict": "CONFLICT", "evidence_pair": []}
    path = tmp_path / "findings.json"
    _write_findings(path, [finding, unmapped])
    board = run_assurance(findings=path, out=tmp_path / "out").scoreboard
    d12 = next(row for row in board["families"] if row["family"] == "D12")
    assert d12["raised"] == 1 and d12["detected"] == 1
    assert board["unmapped_rules"] == {"NOT-A-RULE": 1}


def test_unmapped_rule_is_advisory_and_outside_headline_precision(tmp_path) -> None:
    anchored = _finding("D01")
    advisory = {
        "id": "F-chain",
        "rule_id": "CHAIN-NON-MONOTONIC",
        "verdict": "CONFLICT",
        "evidence_pair": [],
    }
    path = tmp_path / "findings.json"
    _write_findings(path, [anchored, advisory])
    board = run_assurance(findings=path, out=tmp_path / "out").scoreboard
    assert board["overall"]["raised"] == 2
    assert board["overall"]["mapped_raised"] == 1
    assert board["overall"]["precision"]["value"] == 1.0
    assert board["accuracy"]["precision"] == 1.0
    assert board["advisory"] == {
        "label": "ADVISORY",
        "count": 1,
        "by_rule": {"CHAIN-NON-MONOTONIC": 1},
    }


def test_coverage_names_unreadable_pages(tmp_path) -> None:
    extraction = tmp_path / "extraction.json"
    extraction.write_text(
        json.dumps(
            {
                "records": [
                    {
                        "doc_id": "SCH_B",
                        "unit": "page",
                        "ref": 2,
                        "status": "read",
                        "claims": 4,
                        "reason": None,
                    },
                    {
                        "doc_id": "SCH_B",
                        "unit": "page",
                        "ref": 1,
                        "status": "abstained",
                        "claims": 0,
                        "reason": "raster",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    result = run_assurance(
        findings=tmp_path / "absent.json", extraction=extraction, out=tmp_path / "out"
    )
    document = result.coverage["documents"][0]
    assert result.coverage["status"] == "scored"
    assert document["eligible"] == 2
    assert document["checked"] == 1
    assert document["unassessed"] == 1
    assert document["claims"] == 4
    assert document["unreadable_pages"] == [1]
    assert result.scoreboard["coverage"][0]["rule_id"] == "SCH_B"


def test_document_level_abstention_is_one_unassessed_unit(tmp_path) -> None:
    extraction = tmp_path / "extraction.json"
    extraction.write_text(
        json.dumps(
            {
                "records": [
                    {
                        "doc_id": "KMZ_1",
                        "unit": "document",
                        "ref": None,
                        "status": "abstained",
                        "claims": 0,
                        "reason": "UNREADABLE",
                    },
                ]
            }
        ),
        encoding="utf-8",
    )
    result = run_assurance(
        findings=tmp_path / "absent.json", extraction=extraction, out=tmp_path / "out"
    )
    document = result.coverage["documents"][0]
    assert (document["eligible"], document["checked"], document["unassessed"]) == (1, 0, 1)
    assert document["unreadable_pages"] == []


def test_precision_card_and_table_read_the_same_reconciled_fields(tmp_path) -> None:
    unanchored = {
        "id": "F-fp",
        "rule_id": "ARITH-LINE-AMOUNT",
        "verdict": "CONFLICT",
        "evidence_pair": [{"doc_id": "BOQ", "location": {"sheet": "Items", "cell": "Z99"}}],
    }
    first = _finding("D01")
    findings = [first, {**first, "id": "F-D01-repeat"}, unanchored]
    path = tmp_path / "findings.json"
    _write_findings(path, findings)
    board = run_assurance(findings=path, out=tmp_path / "out").scoreboard
    overall = board["overall"]
    defects = [row for row in board["families"] if row["kind"] == "defect"]
    assert overall["mapped_raised"] == 3
    assert overall["anchored_raised"] == 2
    assert overall["unmatched_raised"] == 1
    assert overall["duplicate_anchored"] == 1
    assert overall["mapped_raised"] == overall["anchored_raised"] + overall["unmatched_raised"]
    assert sum(row["mapped"] for row in defects) == overall["mapped_raised"]
    assert sum(row["detected"] for row in defects) == (
        overall["anchored_raised"] - overall["duplicate_anchored"]
    )
    assert overall["precision"]["numerator"] == 2 and overall["precision"]["denominator"] == 3
    assert board["accuracy"]["precision"] == overall["precision"]["numerator"] / 3
    assert board["accuracy"]["false_positives"] == overall["unmatched_raised"]
