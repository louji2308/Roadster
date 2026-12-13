from __future__ import annotations

from contextlib import ExitStack
from dataclasses import replace
from datetime import date
from decimal import Decimal
from pathlib import Path

import pdfplumber
import pytest
from contracts.models import (
    Basis,
    Candidate,
    Claim,
    EmptyState,
    Finding,
    Mode,
    PdfLocation,
    Provenance,
    RefutationOutcome,
    RefutationTest,
    Severity,
    Verdict,
)
from reportlab.pdfgen.canvas import Canvas
from roadster.api.store import Store
from roadster.engines.arithmetic import engine as arithmetic
from roadster.engines.derivation import engine as derivation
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

from tests.api.seeding import add_project, seed_run
from tests.known_answers.builders import boq_line, ctx
from tests.skeptic.factories import anchor, candidate, claim, provision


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


# -- calculated comparisons: a derived length and a BOQ line amount -------------------------------
# Inputs are built here from placeholder identifiers; the real arithmetic and derivation engines
# raise the candidates, so the reason codes and claim order are the ones a run produces.

LENGTH_REASON_2DP = "LENGTH != LIMITS DIFFERENCE (2 DP, ROUND_HALF_UP)"
LINE_REASON = "AMOUNT != QUANTITY x RATE (2 DP, ROUND_HALF_UP)"


def _source(
    claim_id: str,
    attribute: str,
    number: str,
    *,
    entity_type: str,
    entity: str,
    unit: str | None,
    page: int,
    chainage: str | None = None,
) -> Claim:
    """A claim with a page of its own, so each operand has a distinct, real anchor."""
    where = anchor(doc_id="SYN-DOC-A").model_copy(
        update={"location": PdfLocation(page=page, bbox=(0.0, 0.0, 10.0, 10.0))}
    )
    return Claim(
        id=claim_id,
        entity_type=entity_type,
        entity_key=entity,
        attribute=attribute,
        literal=number,
        value_decimal=Decimal(number),
        chainage_m=None if chainage is None else Decimal(chainage),
        unit=unit,
        basis=Basis.UNKNOWN if entity_type == "stated_length" else Basis.DESIGN,
        anchor=where,
    )


def _endpoint_claims(stated: str, *, stated_unit: str = "km", end: str = "5000") -> list[Claim]:
    return [
        _source("LIM-START", "start_m", "0", entity_type="project_limit",
                entity="SYN-LIMITS", unit="m", page=2, chainage="0"),
        _source("LIM-END", "end_m", end, entity_type="project_limit",
                entity="SYN-LIMITS", unit="m", page=3, chainage=end),
        _source("LEN-KM", "length_km", stated, entity_type="stated_length",
                entity="SYN-LENGTH", unit=stated_unit, page=1),
    ]  # fmt: skip


def _text_span(claim_id: str, text: str) -> Claim:
    base = claim(claim_id, "1.00", attribute="chainage_limits", unit=None)
    return base.model_copy(update={"value_decimal": None, "value_text": text, "literal": text})


def _span_candidate(reason: str = LENGTH_REASON_2DP) -> Candidate:
    return Candidate(
        rule_id="DERIVATION",
        family="DERIVATION",
        claim_ids=["LEN", "SPAN"],
        reason_code=reason,
        mode=Mode.REAL,
    )


def _check(finding: Finding, test: RefutationTest) -> RefutationOutcome:
    return next(item.outcome for item in finding.refutations if item.test is test)


def test_a_derived_length_compares_the_stated_length_with_the_computed_one() -> None:
    claims = _endpoint_claims("4.999")
    [raised] = derivation.run(ctx(*claims))
    assert raised.reason_code == "LENGTH_DERIVATION_MISMATCH"

    [finding] = _run([raised], claims)

    text = finding.observation_text
    assert "stated length 4.999 km" in text
    assert "computed length 5.000 km" in text
    assert "(end chainage 5000 m - start chainage 0 m) / 1000" in text
    assert "three decimal places" in text
    # The computed side is the second value; the start chainage is never offered as the competitor.
    assert "states 0 m" not in text
    assert finding.values[0].claim_id == "LEN-KM"
    assert finding.values[1].claim_id != "LIM-START"
    assert finding.values[1].literal != "0"
    start = next(c for c in claims if c.id == "LIM-START")
    assert finding.evidence_pair[1] != start.anchor
    assert finding.verdict is Verdict.CONFLICT


def test_a_derived_length_keeps_both_endpoint_claims_with_their_own_anchors() -> None:
    claims = _endpoint_claims("4.999")
    by_id = {c.id: c for c in claims}
    [raised] = derivation.run(ctx(*claims))

    [finding] = _run([raised], claims)

    assert {value.claim_id for value in finding.values} == {"LEN-KM", "LIM-START", "LIM-END"}
    for value in finding.values:
        assert value.literal == by_id[value.claim_id].literal
        assert value.unit == by_id[value.claim_id].unit
    assert finding.evidence_pair == (
        by_id["LEN-KM"].anchor,
        by_id[finding.values[1].claim_id].anchor,
    )
    locations = [by_id[value.claim_id].anchor.location for value in finding.values]
    assert {loc.page for loc in locations if isinstance(loc, PdfLocation)} == {1, 2, 3}


def test_a_derived_length_is_rounded_at_three_decimals_not_two() -> None:
    claims = _endpoint_claims("4.999")
    [raised] = derivation.run(ctx(*claims))

    [finding] = _run([raised], claims)

    # 4.999 and 5.000 agree at two decimals but not at the three the source states.
    assert finding.rounding is not None
    assert finding.rounding.decimal_places == 3
    assert "three decimal places" in finding.rounding.stage
    assert finding.rounding.mode == "ROUND_HALF_UP"
    assert _check(finding, RefutationTest.ROUNDING) is RefutationOutcome.CLEARED


def test_a_computed_length_is_rounded_half_up_to_three_decimals() -> None:
    # 1234.5 m is 1.2345 km exactly; half up gives 1.235 (half even would give 1.234).
    claims = _endpoint_claims("1.234", end="1234.5")
    [raised] = derivation.run(ctx(*claims))

    [finding] = _run([raised], claims)

    assert "stated length 1.234 km" in finding.observation_text
    assert "computed length 1.235 km" in finding.observation_text


def test_an_unreadable_length_operand_keeps_the_finding_inconclusive() -> None:
    claims = _endpoint_claims("4.999", stated_unit="m")  # a length in metres is not read as km
    [raised] = derivation.run(ctx(*claims))

    [finding] = _run([raised], claims)

    assert finding.verdict is Verdict.INCONCLUSIVE
    assert finding.severity is Severity.ADVISORY
    assert "Calculation:" not in finding.observation_text


def test_lengths_that_round_alike_at_two_decimals_keep_the_two_decimal_behaviour() -> None:
    # Two readings of one quantity, 4.999 km and 5.000 km, with no calculation behind them.
    claims = [
        claim("a", "4.999", unit="km", attribute="length_km"),
        claim("b", "5.000", unit="km", attribute="length_km"),
    ]
    [plain] = _run([candidate("a", "b")], claims)
    assert plain.verdict is Verdict.LEGITIMATE_DIFFERENCE
    assert _check(plain, RefutationTest.ROUNDING) is RefutationOutcome.RECLASSIFIED

    # The same two figures through the two-decimal arithmetic path: stated length against the
    # declared span 0+000 to 5+000. The comparison is shown, and the rounding verdict is the same.
    declared = [
        claim("LEN", "4.999", unit="km", attribute="project_length_km"),
        _text_span("SPAN", "0+000 to 5+000"),
    ]
    [finding] = _run([_span_candidate()], declared)
    assert finding.verdict is Verdict.LEGITIMATE_DIFFERENCE
    assert _check(finding, RefutationTest.ROUNDING) is RefutationOutcome.RECLASSIFIED
    assert finding.rounding is not None and finding.rounding.decimal_places == 2
    assert "computed length 5.00 km" in finding.observation_text
    assert "stated length 4.999 km" in finding.observation_text
    assert [value.claim_id for value in finding.values] == ["LEN", "SPAN"]


def test_the_two_decimal_path_compares_with_the_declared_span_when_lengths_differ() -> None:
    claims = [
        claim("LEN", "4.50", unit="km", attribute="project_length_km"),
        _text_span("SPAN", "0+000 to 5+000"),
    ]
    [raised] = arithmetic.run(ctx(*claims))
    assert raised.reason_code == LENGTH_REASON_2DP

    [finding] = _run([raised], claims)

    assert finding.verdict is Verdict.CONFLICT
    assert "stated length 4.50 km" in finding.observation_text
    assert "computed length 5.00 km" in finding.observation_text
    assert "declared span 0+000 to 5+000" in finding.observation_text
    assert "two decimal places" in finding.observation_text
    assert [value.claim_id for value in finding.values] == ["LEN", "SPAN"]


def test_a_located_operand_stays_reachable_by_claim_id_after_storage(tmp_path: Path) -> None:
    claims = _endpoint_claims("4.999")
    [raised] = derivation.run(ctx(*claims))
    [finding] = _run([raised], claims)
    store = Store(tmp_path / "data")
    add_project(store, "P-CALC")
    seed_run(store, "P-CALC", claims=claims, findings=[finding])

    served = store.finding(finding.id)
    assert served is not None
    # The stored view keeps only the claims a finding cites, so each operand must be cited.
    stored = {item.id: item for item in store.workspace_view("P-CALC").claims}
    for operand in ("LIM-START", "LIM-END", "LEN-KM"):
        assert operand in {value.claim_id for value in served.values}
        assert stored[operand].anchor == next(c.anchor for c in claims if c.id == operand)
        located = store.claim(operand)
        assert located is not None and located.anchor.location == stored[operand].anchor.location


def _line(*, quantity: str = "2", rate: str = "5", amount: str = "12") -> list[Claim]:
    return boq_line("ROW-1", code="ITEM-1", quantity=quantity, rate=rate, amount=amount)


def test_a_boq_line_amount_is_compared_with_quantity_times_rate() -> None:
    claims = _line()
    [raised] = arithmetic.run(ctx(*claims))
    assert raised.reason_code == LINE_REASON

    [finding] = _run([raised], claims)

    text = finding.observation_text
    assert "stated amount 12" in text
    assert "calculated amount 10.00 = quantity 2 x rate 5" in text
    assert "10.00 (calculated from quantity and rate)" in text
    # The quantity is a supporting input, never the competing amount.
    assert "states 2;" not in text and "states 2 " not in text
    assert [value.claim_id for value in finding.values] == [
        "ROW-1-boq_amount",
        "ROW-1-boq_quantity",
        "ROW-1-boq_rate",
    ]
    assert finding.verdict is Verdict.CONFLICT
    assert finding.rounding is not None and finding.rounding.decimal_places == 2
    assert _check(finding, RefutationTest.ROUNDING) is RefutationOutcome.CLEARED


def test_a_boq_line_amount_keeps_its_unit_and_rounds_half_up() -> None:
    claims = [
        c.model_copy(update={"unit": "INR"}) if c.attribute == "boq_amount" else c
        for c in _line(quantity="3", rate="0.335", amount="1.00")
    ]
    [raised] = arithmetic.run(ctx(*claims))

    [finding] = _run([raised], claims)

    # 3 x 0.335 = 1.005, which rounds half up to 1.01 (a float would give 1.00).
    assert "stated amount 1.00 INR" in finding.observation_text
    assert "calculated amount 1.01 INR = quantity 3 x rate 0.335" in finding.observation_text


def test_the_rounding_check_for_a_line_compares_stated_and_calculated_amounts() -> None:
    claims = _line(quantity="3", rate="0.335", amount="1.01")
    raised = Candidate(
        rule_id="ARITH-TOTAL",
        family="ARITH-TOTAL",
        claim_ids=["ROW-1-boq_amount", "ROW-1-boq_quantity", "ROW-1-boq_rate"],
        reason_code=LINE_REASON,
        mode=Mode.REAL,
    )

    [finding] = _run([raised], claims)

    # The stated 1.01 equals the calculated 1.005 rounded half up: a rounding artefact, not a conflict.
    assert _check(finding, RefutationTest.ROUNDING) is RefutationOutcome.RECLASSIFIED
    assert finding.verdict is Verdict.LEGITIMATE_DIFFERENCE


def test_a_boq_line_with_an_unreadable_operand_is_not_shown_as_a_calculation() -> None:
    claims = _line()
    claims = [
        c.model_copy(update={"value_decimal": None, "value_text": "n/a", "literal": "n/a"})
        if c.attribute == "boq_rate"
        else c
        for c in claims
    ]
    raised = Candidate(
        rule_id="ARITH-TOTAL",
        family="ARITH-TOTAL",
        claim_ids=["ROW-1-boq_amount", "ROW-1-boq_quantity", "ROW-1-boq_rate"],
        reason_code=LINE_REASON,
        mode=Mode.REAL,
    )

    [finding] = _run([raised], claims)

    assert "Calculation:" not in finding.observation_text


def test_an_empty_state_operand_is_never_computed_with() -> None:
    claims = _endpoint_claims("4.999")
    claims[1] = claims[1].model_copy(
        update={"value_decimal": None, "chainage_m": None, "empty_state": EmptyState.UNREADABLE}
    )
    raised = Candidate(
        rule_id="DERIVATION",
        family="DERIVATION",
        claim_ids=["LEN-KM", "LIM-START", "LIM-END"],
        reason_code="LENGTH_DERIVATION_MISMATCH",
        mode=Mode.REAL,
    )

    [finding] = _run([raised], claims)

    assert finding.verdict is Verdict.INCONCLUSIVE
    assert "Calculation:" not in finding.observation_text


def test_a_document_local_key_never_reaches_the_finding_text() -> None:
    key = "local:SYN-DOC-A#p1#t0#r1"
    claims = [
        claim("a", "10.00", entity=key, extractor="ext-a"),
        claim("b", "12.00", entity=key, doc_id="SYN-DOC-B"),
    ]

    [finding] = _run([candidate("a", "b")], claims)

    assert "local:" not in finding.observation_text and "#" not in finding.observation_text
    assert "page 1, table 1, row 2" in finding.observation_text
