from __future__ import annotations

from contextlib import ExitStack
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pdfplumber
import pytest
from contracts.models import Candidate, Claim, Finding, PdfLocation, Provenance, Severity, Verdict
from reportlab.pdfgen.canvas import Canvas
from roadster.extract.region_reads import PdfRegionReader
from roadster.skeptic import (
    SeverityPolicy,
    SkepticContext,
    finding_id,
    load_policy,
    run,
    run_detailed,
)
from roadster.skeptic.policy import RulePolicy

from tests.skeptic.factories import candidate, claim, provision


def _policy(bases: dict[str, Severity] | None = None) -> SeverityPolicy:
    rules = {
        rule_id: RulePolicy(base_severity=base, max_without_provenance=Severity.MINOR)
        for rule_id, base in (bases or {}).items()
    }
    return replace(load_policy(), rules=rules)


def _run(
    candidates: list[Candidate],
    claims: list[Claim],
    *,
    ctx: SkepticContext | None = None,
    policy: SeverityPolicy | None = None,
) -> list[Finding]:
    return run(candidates, claims, ctx=ctx, policy=policy or _policy())


def _two_claims() -> list[Claim]:
    return [claim("a", "10.00", extractor="ext-a"), claim("b", "12.00", doc_id="SYN-DOC-B")]


def test_a_precedence_ambiguity_finding_is_a_prediction_at_dpr_stage() -> None:
    [finding] = _run(
        [candidate("a", "b", family="PREC-AMBIGUOUS", rule="PREC-AMBIGUOUS")], _two_claims()
    )
    assert finding.prediction_at_dpr_stage is True


def test_a_recomputation_finding_carries_the_rounding_stage() -> None:
    [finding] = _run(
        [candidate("a", "b", family="ARITH-TOTAL", rule="ARITH-TOTAL")], _two_claims()
    )

    assert finding.rounding is not None
    assert finding.rounding.decimal_places == 2
    assert finding.rounding.mode == "ROUND_HALF_UP"
    assert "two decimal places" in finding.rounding.stage


def test_an_ordinary_finding_carries_no_rounding_stage() -> None:
    [finding] = _run([candidate("a", "b")], _two_claims())
    assert finding.rounding is None


def test_an_ordinary_finding_is_not_a_prediction_at_dpr_stage() -> None:
    [finding] = _run([candidate("a", "b")], _two_claims())
    assert finding.prediction_at_dpr_stage is False


def test_plain_conflict_without_provenance_is_capped_at_minor() -> None:
    [finding] = _run([candidate("a", "b")], _two_claims())
    assert finding.verdict is Verdict.CONFLICT
    assert finding.severity is Severity.MINOR


def test_listed_rule_without_provenance_is_capped_at_its_maximum() -> None:
    policy = _policy({"SYN-FAMILY-W": Severity.MAJOR})
    [finding] = _run([candidate("a", "b")], _two_claims(), policy=policy)
    assert finding.verdict is Verdict.CONFLICT
    assert finding.severity is Severity.MINOR


@pytest.mark.parametrize("severity", [Severity.CRITICAL, Severity.MAJOR])
def test_high_severity_requires_provenance_reads_and_clean_refutations(severity: Severity) -> None:
    claims = [
        claim("a1", "10.00", extractor="ext-a"),
        claim("a2", "10.00", extractor="ext-b"),
        claim("b1", "12.00", doc_id="SYN-DOC-B", extractor="ext-a"),
        claim("b2", "12.00", doc_id="SYN-DOC-B", extractor="ext-b"),
    ]
    ctx = SkepticContext(provenance={"SYN-RULE-W": Provenance.A})
    policy = _policy({"SYN-FAMILY-W": severity})
    [finding] = _run([candidate("a1", "b1")], claims, ctx=ctx, policy=policy)
    assert finding.severity is severity


def test_critical_demoted_with_single_read() -> None:
    ctx = SkepticContext(provenance={"SYN-RULE-W": Provenance.A})
    policy = _policy({"SYN-FAMILY-W": Severity.CRITICAL})
    [finding] = _run([candidate("a", "b")], _two_claims(), ctx=ctx, policy=policy)
    assert finding.severity is Severity.MINOR


def test_major_demoted_to_minor_with_single_read() -> None:
    ctx = SkepticContext(provenance={"SYN-RULE-W": Provenance.A})
    policy = _policy({"SYN-FAMILY-W": Severity.MAJOR})
    [finding] = _run([candidate("a", "b")], _two_claims(), ctx=ctx, policy=policy)
    assert finding.severity is Severity.MINOR


def test_provenance_c_caps_severity_at_advisory() -> None:
    claims = [
        claim("a1", "10.00", extractor="ext-a"),
        claim("a2", "10.00", extractor="ext-b"),
        claim("b", "12.00", doc_id="SYN-DOC-B"),
    ]
    policy = _policy({"SYN-FAMILY-W": Severity.CRITICAL})
    provenance_c = SkepticContext(provenance={"SYN-RULE-W": Provenance.C})
    [finding] = _run([candidate("a1", "a2", "b")], claims, ctx=provenance_c, policy=policy)
    assert finding.severity is Severity.ADVISORY


def test_refuted_candidate_is_inconclusive_and_advisory() -> None:
    claims = [claim("a", "10.00"), claim("b", "12.00", revision="SYN-REV-2")]
    [finding] = _run([candidate("a", "b")], claims)
    assert finding.verdict is Verdict.INCONCLUSIVE
    assert finding.severity is Severity.ADVISORY


def test_basis_mismatch_is_legitimate_difference() -> None:
    from contracts.models import Basis

    claims = [claim("a", "10.00"), claim("b", "12.00", basis=Basis.DESIGN)]
    [finding] = _run([candidate("a", "b")], claims)
    assert finding.verdict is Verdict.LEGITIMATE_DIFFERENCE


def test_authority_conflict_reason_maps_to_authority_verdict() -> None:
    [finding] = _run([candidate("a", "b", reason="AUTHORITY_CONFLICT")], _two_claims())
    assert finding.verdict is Verdict.AUTHORITY_CONFLICT


def test_non_compliance_uses_provision_in_force() -> None:
    ctx = SkepticContext(provisions=(provision(threshold="12.00"),), bid_date=date(2026, 6, 1))
    [finding] = _run([candidate("a", "b", reason="BELOW_THRESHOLD")], _two_claims(), ctx=ctx)
    assert finding.verdict is Verdict.NON_COMPLIANT
    assert finding.governing_source == "SYN clause 1"
    assert finding.provision_ref == "SYN-PROV-1"


def test_non_compliance_without_provision_is_inconclusive() -> None:
    ctx = SkepticContext(bid_date=date(2026, 6, 1))
    [finding] = _run([candidate("a", "b", reason="BELOW_THRESHOLD")], _two_claims(), ctx=ctx)
    assert finding.verdict is Verdict.INCONCLUSIVE


def test_missing_claim_with_one_reading_produces_no_finding() -> None:
    assert _run([candidate("a", "zzz")], _two_claims()[:1]) == []


def test_a_candidate_with_one_reading_is_returned_as_unchallenged_not_dropped() -> None:
    findings, unchallenged = run_detailed([candidate("a")], _two_claims()[:1])
    assert findings == []
    [item] = unchallenged
    assert item.rule_id == "SYN-RULE-W"
    assert item.claim_ids == ("a",)
    assert "one reading only" in item.reason


def test_a_candidate_citing_an_absent_claim_is_returned_with_a_missing_reason() -> None:
    _, unchallenged = run_detailed([candidate("a", "zzz")], _two_claims()[:1])
    [item] = unchallenged
    assert "not in the ledger" in item.reason


def test_a_challenged_candidate_is_not_reported_as_unchallenged() -> None:
    findings, unchallenged = run_detailed([candidate("a", "b")], _two_claims())
    assert len(findings) == 1 and unchallenged == []


def test_missing_claim_with_two_readings_abstains_instead_of_guessing() -> None:
    [finding] = _run([candidate("a", "b", "zzz")], _two_claims())
    assert finding.verdict is Verdict.INCONCLUSIVE
    assert finding.severity is Severity.ADVISORY


def test_a_single_reading_is_never_paired_with_itself() -> None:
    assert _run([candidate("a")], _two_claims()) == []
    assert _run([candidate("a", "a")], _two_claims()) == []


def test_identical_readings_from_one_anchor_are_not_a_conflict() -> None:
    claims = [claim("a", "10.00"), claim("b", "10.00")]
    [finding] = _run([candidate("a", "b")], claims)
    assert finding.verdict is Verdict.INCONCLUSIVE
    assert finding.severity is Severity.ADVISORY


def test_identical_text_readings_are_not_a_conflict() -> None:
    first = claim("a", "1.00").model_copy(update={"value_decimal": None, "value_text": "RCC-M30"})
    second = claim("b", "1.00").model_copy(update={"value_decimal": None, "value_text": "RCC-M30"})
    [finding] = _run([candidate("a", "b")], [first, second])
    assert finding.verdict is Verdict.INCONCLUSIVE


def test_conflict_pairs_the_readings_that_differ() -> None:
    claims = [
        claim("a1", "0.00", extractor="ext-a"),
        claim("a2", "0.00", extractor="ext-b"),
        claim("b", "5.00", doc_id="SYN-DOC-B"),
    ]
    [finding] = _run([candidate("a1", "a2", "b")], claims)
    assert finding.verdict is Verdict.CONFLICT
    assert [v.normalized_decimal for v in finding.values] == [Decimal("0.00"), Decimal("5.00")]


def test_corroborating_only_one_side_keeps_a_conflict_at_minor() -> None:
    claims = [*_two_claims(), claim("a2", "10.00", extractor="ext-b")]
    ctx = SkepticContext(provenance={"SYN-RULE-W": Provenance.B})
    policy = _policy({"SYN-FAMILY-W": Severity.CRITICAL})
    [finding] = _run([candidate("a", "b")], claims, ctx=ctx, policy=policy)
    assert (finding.verdict, finding.severity) == (Verdict.CONFLICT, Severity.MINOR)


def test_disagreeing_independent_reads_at_one_source_are_inconclusive() -> None:
    claims = [*_two_claims(), claim("a2", "10.01", extractor="ext-b")]
    [finding] = _run([candidate("a", "b")], claims)
    assert (finding.verdict, finding.severity) == (Verdict.INCONCLUSIVE, Severity.ADVISORY)


@pytest.mark.parametrize("difference", ["reader-alias", "document", "revision", "location"])
def test_reads_elsewhere_or_from_the_same_parser_do_not_count(difference: str) -> None:
    first = claim("a", "10.00", extractor="pdfplumber")
    alternate = claim("a2", "10.00", extractor="ocr")
    updates_by_case: dict[str, dict[str, object]] = {
        "reader-alias": {"extractor": "pdfplumber-text"},
        "document": {"doc_id": "SYN-DOC-C", "extractor": "pdfplumber"},
        "revision": {"revision": "SYN-REV-2"},
        "location": {"location": first.anchor.location.model_copy(update={"bbox": (20, 20, 30, 30)})},
    }
    updated_anchor = alternate.anchor.model_copy(update=updates_by_case[difference])
    alternate = alternate.model_copy(update={"anchor": updated_anchor})
    second = claim("b", "12.00", doc_id="SYN-DOC-B")
    second_read = claim("b2", "12.00", doc_id="SYN-DOC-B", extractor="ocr")
    ctx = SkepticContext(provenance={"SYN-RULE-W": Provenance.A})
    policy = _policy({"SYN-FAMILY-W": Severity.MAJOR})
    [finding] = _run(
        [candidate("a", "b")], [first, alternate, second, second_read], ctx=ctx, policy=policy
    )
    assert finding.severity is Severity.MINOR


def test_independent_text_reads_can_support_major() -> None:
    sources = [
        claim("a", "10", extractor="ext-a"),
        claim("a2", "10", extractor="ext-b"),
        claim("b", "12", doc_id="SYN-DOC-B", extractor="ext-a"),
        claim("b2", "12", doc_id="SYN-DOC-B", extractor="ext-b"),
    ]
    texts = ["Bridge", "bridge ", "Culvert", "culvert"]
    claims = [
        source.model_copy(update={"value_decimal": None, "value_text": label, "literal": label, "unit": None})
        for source, label in zip(sources, texts, strict=True)
    ]
    ctx = SkepticContext(provenance={"SYN-RULE-W": Provenance.B})
    policy = _policy({"SYN-FAMILY-W": Severity.MAJOR})
    [finding] = _run([candidate("a", "b")], claims, ctx=ctx, policy=policy)
    assert finding.severity is Severity.MAJOR


@pytest.mark.parametrize("misread", [False, True])
def test_native_pdf_reread_uses_only_eligible_evidence(tmp_path: Path, misread: bool) -> None:
    documents: dict[tuple[str, str], Path] = {}
    claims: list[Claim] = []
    for cid, literal in (("a", "10.00"), ("b", "12.00")):
        path = tmp_path / f"{cid}.pdf"
        pdf = Canvas(str(path), pagesize=(240, 240))
        pdf.drawString(44, 160, literal)
        pdf.drawString(100, 160, "42.00")
        pdf.save()
        with pdfplumber.open(path) as document:
            value = document.pages[0].extract_words()[0]
            where = PdfLocation(page=1, bbox=(value["x0"], value["top"], value["x1"], value["bottom"]))
        source = claim(cid, "11.00" if misread and cid == "a" else literal, doc_id=cid, extractor="pdfplumber")
        claims.append(source.model_copy(update={"anchor": source.anchor.model_copy(update={"location": where})}))
        documents[(cid, source.anchor.revision)] = path

    ctx = SkepticContext(provenance={"SYN-RULE-W": Provenance.A})
    policy = _policy({"SYN-FAMILY-W": Severity.MAJOR})
    requested: list[str] = []
    unrelated = [
        claim("c", "1.00", doc_id="c", extractor="pdfplumber"),
        claim("d", "2.00", doc_id="d", extractor="pdfplumber"),
    ]
    with ExitStack() as resources:
        reader = PdfRegionReader(documents, resources)

        def reread(source: Claim) -> bool | None:
            requested.append(source.id)
            return reader(source)

        minor, finding = run_detailed(
            [candidate("c", "d", family="MINOR-RULE"), candidate("a", "b")],
            [*claims, *unrelated],
            ctx=ctx,
            policy=policy,
            region_reader=reread,
        )[0]
    assert minor.severity is Severity.MINOR
    assert requested == ["a", "b"]
    expected = (Verdict.INCONCLUSIVE, Severity.ADVISORY) if misread else (Verdict.CONFLICT, Severity.MAJOR)
    assert (finding.verdict, finding.severity) == expected


def test_unknown_claims_produce_no_finding() -> None:
    assert _run([candidate("x", "y")], _two_claims()) == []


def test_duplicate_candidates_collapse_to_one_stable_finding() -> None:
    findings = _run([candidate("a", "b"), candidate("b", "a")], _two_claims())
    assert len(findings) == 1
    assert findings[0].id == finding_id("SYN-RULE-W", ["a", "b"])


def test_finding_carries_refutations_and_observation_text() -> None:
    [finding] = _run([candidate("a", "b")], _two_claims())
    assert len(finding.refutations) == 7
    assert "10.00" in finding.observation_text and "12.00" in finding.observation_text


def test_finding_id_is_order_independent_and_rule_sensitive() -> None:
    assert finding_id("R", ["b", "a"]) == finding_id("R", ["a", "b"])
    assert finding_id("R", ["a", "b"]) != finding_id("S", ["a", "b"])
    assert len(finding_id("R", ["a"])) == 64
