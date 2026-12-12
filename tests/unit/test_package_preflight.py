"""P3-26: a package that names more than one project is refused before cross-document checks."""

from decimal import Decimal

from contracts.models import Candidate, Claim, Mode
from roadster.pipeline.preflight import (
    DISJOINT_CHAINAGE,
    MULTIPLE_PROJECTS,
    document_codes,
    document_lengths,
    document_spans,
    drop_cross_document,
    package_refusal,
)

from tests.known_answers.builders import claim


def _code(doc: str, value: str, entity: str = "REPORT") -> Claim:
    return claim(
        f"{doc}-code",
        "project_code",
        text=value,
        entity=entity,
        entity_type="project_identity",
        doc=doc,
    )


def _limits(doc: str, span: str) -> Claim:
    return claim(f"{doc}-limits", "chainage_limits", text=span, doc=doc)


def test_three_roads_with_no_majority_are_refused() -> None:
    claims = [
        _code("doc-a", "NH-17"),
        _code("doc-b", "NH-206"),
        _code("doc-c", "NH-347"),
    ]

    assert package_refusal(claims) == MULTIPLE_PROJECTS
    assert document_codes(claims) == {
        "doc-a": "NH-17",
        "doc-b": "NH-206",
        "doc-c": "NH-347",
    }


def test_a_single_outlier_is_not_a_refusal() -> None:
    claims = [
        _code("doc-a", "NH-17"),
        _code("doc-b", "NH-17"),
        _code("doc-c", "NH-206"),
    ]

    assert package_refusal(claims) is None


def test_non_overlapping_chainage_limits_are_refused() -> None:
    claims = [
        _code("doc-a", "NH-17"),
        _limits("doc-a", "0+000 to 12+500"),
        _limits("doc-b", "120+000 to 140+000"),
    ]

    assert package_refusal(claims) == DISJOINT_CHAINAGE
    assert document_spans(claims) == {
        "doc-a": (Decimal("0"), Decimal("12500")),
        "doc-b": (Decimal("120000"), Decimal("140000")),
    }


def test_overlapping_chainage_limits_are_accepted() -> None:
    claims = [
        _limits("doc-a", "0+000 to 12+500"),
        _limits("doc-b", "10+000 to 20+000"),
    ]

    assert package_refusal(claims) is None


def test_lengths_are_collected_per_document() -> None:
    claims = [
        claim("a", "project_length_km", number="12.5", entity_type="project_identity", doc="doc-a"),
        claim("b", "project_length_km", number="12.6", entity_type="project_identity", doc="doc-b"),
    ]

    assert document_lengths(claims) == {"doc-a": Decimal("12.5"), "doc-b": Decimal("12.6")}


def test_cross_document_candidates_are_dropped() -> None:
    claims = [_code("doc-a", "NH-17"), _code("doc-b", "NH-206")]
    cross = Candidate(
        rule_id="CONSISTENCY",
        family="CONSISTENCY",
        claim_ids=["doc-a-code", "doc-b-code"],
        reason_code="COUNT_MISMATCH",
        mode=Mode.REAL,
    )
    local = Candidate(
        rule_id="CHAINAGE",
        family="CHAINAGE",
        claim_ids=["doc-a-code"],
        reason_code="ORDER",
        mode=Mode.REAL,
    )

    kept, dropped = drop_cross_document([cross, local], claims)

    assert kept == [local]
    assert dropped == 1
