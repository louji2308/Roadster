from __future__ import annotations

import json
from pathlib import Path

import pytest
from contracts.models import Candidate, Mode
from roadster import REPO_ROOT
from roadster.assure.runner import run_assurance
from roadster.pipeline import run as run_module
from roadster.pipeline.engines import DiscoveredEngine, Discovery, RunContext
from roadster.pipeline.extract import read_manifest
from roadster.pipeline.run import RunResult, run_pipeline

SEED_0 = REPO_ROOT / "fixtures" / "synthetic" / "seed-0"


@pytest.fixture(scope="module")
def first_and_second(tmp_path_factory: pytest.TempPathFactory) -> tuple[RunResult, RunResult, Path]:
    out = tmp_path_factory.mktemp("e2e")
    first = run_pipeline(seed=0, package=SEED_0, out=out)
    second = run_pipeline(seed=0, package=SEED_0, out=out)
    return first, second, out


def test_first_run_ingests_and_extracts_seed_zero(
    first_and_second: tuple[RunResult, RunResult, Path],
) -> None:
    first, _, _ = first_and_second
    assert first.counts["documents"] == 11
    assert first.counts["documents_read"] + first.counts["documents_abstained"] == 11
    assert first.counts["claims"] > 0
    assert first.counts["candidates"] >= 15
    assert first.counts["findings"] >= 0
    assert not any("failed" in note for note in first.notes)
    candidates = json.loads((first.findings_path.parent / "candidates.json").read_text())
    assert {"chainage_checks", "arithmetic", "consistency"} <= {
        candidate["family"] for candidate in candidates
    }
    assert first.steps == {
        "ingest": "ran",
        "extract": "ran",
        "ledger": "ran",
        "engines": "ran",
        "skeptic": "ran",
    }


def test_second_run_resumes_from_cache(
    first_and_second: tuple[RunResult, RunResult, Path],
) -> None:
    first, second, _ = first_and_second
    assert second.counts == first.counts
    assert second.steps == {
        "ingest": "ran",
        "extract": "cached",
        "ledger": "cached",
        "engines": "cached",
        "skeptic": "cached",
    }


def test_findings_file_is_written_with_notice_and_counts(
    first_and_second: tuple[RunResult, RunResult, Path],
) -> None:
    first, _, out = first_and_second
    payload = json.loads((out / "findings.json").read_text(encoding="utf-8"))
    assert payload["notice"].startswith("MACHINE-GENERATED")
    assert payload["mode"] == "SYNTHETIC"
    assert payload["counts"] == first.counts
    assert len(payload["findings"]) == first.counts["findings"]


def test_boq_area_on_seed_zero_is_raised_not_refuted(
    first_and_second: tuple[RunResult, RunResult, Path],
) -> None:
    _, _, out = first_and_second
    payload = json.loads((out / "findings.json").read_text(encoding="utf-8"))
    area = [item for item in payload["findings"] if item["rule_id"] == "BOQ-QTY-AREA"]
    assert [item["verdict"] for item in area] == ["CONFLICT"]


def test_claims_are_written_under_the_out_directory_only(
    first_and_second: tuple[RunResult, RunResult, Path],
) -> None:
    _, _, out = first_and_second
    assert (out / "claims.json").is_file()
    assert (out / "ledger.sqlite").is_file()
    assert not (SEED_0 / "run.json").exists()


def test_claims_include_source_anchored_engine_shapes(
    first_and_second: tuple[RunResult, RunResult, Path],
) -> None:
    _, _, out = first_and_second
    claims = json.loads((out / "claims.json").read_text(encoding="utf-8"))["claims"]
    attributes = {claim["attribute"] for claim in claims}
    assert {
        "chainage",
        "chainage_limits",
        "tcs_from",
        "tcs_to",
        "project_length_km",
        "span_arrangement",
        "carriageway_width",
        "boq_item_code",
        "boq_amount",
    } <= attributes
    assert len({claim["id"] for claim in claims}) == len(claims)
    assert all(claim["anchor"]["doc_id"] for claim in claims)


def test_missing_package_is_an_error(tmp_path: Path) -> None:
    with pytest.raises(FileNotFoundError):
        run_pipeline(seed=99, package=tmp_path, out=tmp_path / "out")


def test_engine_candidates_flow_into_findings_file(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    class _Engine:
        def run(self, ctx: RunContext) -> list[Candidate]:
            assert ctx.document_types["SCH_B"] == "SCHEDULE_B"
            return [
                Candidate(
                    rule_id="TEST-R1",
                    family="test",
                    claim_ids=[ctx.claims[0].id],
                    reason_code="synthetic",
                    mode=Mode.SYNTHETIC,
                )
            ]

    def fake_discover() -> Discovery:
        return Discovery(engines=[DiscoveredEngine("fake", _Engine(), None)])

    monkeypatch.setattr(run_module, "discover_engines", fake_discover)
    result = run_pipeline(seed=0, package=SEED_0, out=tmp_path)
    assert result.counts["candidates"] == 1
    assert result.steps["engines"] == "ran"
    candidates = json.loads((tmp_path / "candidates.json").read_text(encoding="utf-8"))
    assert [item["rule_id"] for item in candidates] == ["TEST-R1"]


def test_extraction_records_name_every_document_and_unit(
    first_and_second: tuple[RunResult, RunResult, Path],
) -> None:
    first, _, out = first_and_second
    records = json.loads((out / "extraction.json").read_text(encoding="utf-8"))["records"]
    manifest_ids = {entry["id"] for entry in read_manifest(SEED_0)["documents"]}
    assert {record["doc_id"] for record in records} == manifest_ids
    assert {record["status"] for record in records} <= {"read", "abstained"}
    assert all(record["reason"] for record in records if record["status"] == "abstained")
    assert all(record["claims"] >= 0 for record in records)
    assert sum(record["claims"] for record in records) <= first.counts["claims"]


def test_coverage_is_scored_from_pipeline_extraction(
    first_and_second: tuple[RunResult, RunResult, Path], tmp_path: Path
) -> None:
    _, _, out = first_and_second
    result = run_assurance(
        findings=out / "findings.json", extraction=out / "extraction.json", out=tmp_path
    )
    assert result.coverage["status"] == "scored"
    assert result.scoreboard["inputs"]["extraction"] == "present"
    assert result.coverage["totals"]["eligible"] > 0
