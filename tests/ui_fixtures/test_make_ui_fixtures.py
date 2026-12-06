import json
from typing import Any

from contracts.models import (
    Claim,
    CoverageResponse,
    EvidenceCellsResponse,
    Finding,
    ScoreboardResponse,
    Severity,
    SheetLocation,
    Verdict,
)
from pydantic import BaseModel
from tools.make_ui_fixtures import check_fixtures, generate_fixtures

MODEL_BY_PREFIX = {
    "claim-",
    "coverage-",
    "evidence-",
    "finding-",
    "scoreboard-",
}


def validate_fixture(prefix: str, payload: Any) -> BaseModel:
    if prefix == "claim-":
        return Claim.model_validate(payload)
    if prefix == "coverage-":
        return CoverageResponse.model_validate(payload)
    if prefix == "evidence-":
        return EvidenceCellsResponse.model_validate(payload)
    if prefix == "finding-":
        return Finding.model_validate(payload)
    if prefix == "scoreboard-":
        return ScoreboardResponse.model_validate(payload)
    raise AssertionError(f"Unknown fixture prefix: {prefix}")


def test_generated_fixtures_are_synthetic_and_cover_ui_contracts(tmp_path):
    generate_fixtures(tmp_path)
    paths = sorted(tmp_path.glob("*.json"))

    assert len(paths) >= 25
    assert check_fixtures(tmp_path)

    findings = []
    claims = []
    counts = {prefix: 0 for prefix in MODEL_BY_PREFIX}
    for path in paths:
        prefix = next(prefix for prefix in MODEL_BY_PREFIX if path.name.startswith(prefix))
        counts[prefix] += 1
        fixture = json.loads(path.read_text(encoding="utf-8"))
        assert fixture["mode"] == "SYNTHETIC"
        payload = fixture["payload"]
        parsed = validate_fixture(prefix, payload)
        if isinstance(parsed, Finding):
            findings.append(parsed)
        if isinstance(parsed, Claim):
            claims.append(parsed)
            if parsed.value_decimal is not None:
                assert parsed.attribute == "carriageway_width"

    assert all(count > 0 for count in counts.values())
    claims_by_id = {claim.id: claim for claim in claims}
    for finding in findings:
        for value, anchor in zip(finding.values, finding.evidence_pair, strict=True):
            claim = claims_by_id[value.claim_id]
            assert claim.literal == value.literal
            assert claim.anchor == anchor
        if finding.verdict == Verdict.VERIFIED:
            assert finding.values[0].normalized_decimal == finding.values[1].normalized_decimal
            assert finding.values[0].literal == finding.values[1].literal
        if finding.verdict == Verdict.LEGITIMATE_DIFFERENCE:
            assert finding.refutations[0].outcome == "RECLASSIFIED"

    evidence = [
        parsed
        for path in paths
        if path.name.startswith("evidence-")
        for parsed in [
            EvidenceCellsResponse.model_validate(
                json.loads(path.read_text(encoding="utf-8"))["payload"]
            )
        ]
    ]
    assert all(isinstance(item.anchor.location, SheetLocation) for item in evidence)
    assert {(finding.verdict, finding.severity) for finding in findings} == {
        (verdict, severity) for verdict in Verdict for severity in Severity
    }


def test_check_rejects_modified_and_stale_generated_files(tmp_path):
    generate_fixtures(tmp_path)
    assert check_fixtures(tmp_path)

    fixture = next(tmp_path.glob("finding-*.json"))
    fixture.write_text("{}\n", encoding="utf-8")
    assert not check_fixtures(tmp_path)

    generate_fixtures(tmp_path)
    (tmp_path / "stale.json").write_text("{}\n", encoding="utf-8")
    assert not check_fixtures(tmp_path)
    generate_fixtures(tmp_path)
    assert check_fixtures(tmp_path)
