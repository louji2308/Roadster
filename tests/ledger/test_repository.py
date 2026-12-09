"""Persistence round-trips and empty-database behaviour (L1B MUST: C1 persistence)."""

from __future__ import annotations

from collections.abc import Iterator
from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from contracts.models import (
    Anchor,
    Asset,
    Basis,
    Candidate,
    Claim,
    CoverageRecord,
    DocType,
    Document,
    EmptyState,
    Finding,
    FindingValue,
    Mode,
    ModelStamp,
    PdfLocation,
    Project,
    Provenance,
    Refutation,
    RefutationOutcome,
    RefutationTest,
    Review,
    ReviewStatus,
    RuleCard,
    Severity,
    Verdict,
)
from roadster.ledger.db import TABLE_NAMES
from roadster.ledger.repository import LedgerSnapshot, Repository

SIXTY_FOUR = "a" * 64


def anchor(page: int = 14) -> Anchor:
    return Anchor(
        doc_id="doc-syn-01",
        revision="R1",
        location=PdfLocation(page=page, bbox=(1.0, 2.0, 3.0, 4.0)),
        extractor="fixture",
        confidence=0.9,
    )


def project() -> Project:
    return Project(
        id="SYN-PROJECT-01",
        code="SYN-DPR-001",
        mode=Mode.SYNTHETIC,
        bid_date=date(2026, 1, 15),
        chainage_limits_m=(Decimal("12000.00"), Decimal("41500.00")),
    )


def claim() -> Claim:
    return Claim(
        id="CLM-1",
        entity_type="table_row",
        entity_key="doc-syn-01#p1#t0#r1",
        attribute="quantity",
        literal="1,250.50",
        value_decimal=Decimal("1250.50"),
        unit="cum",
        basis=Basis.DESIGN,
        anchor=anchor(),
    )


def finding() -> Finding:
    return Finding(
        id="FND-1",
        rule_id="RC-01",
        family="THICKNESS_VS_DESIGN",
        verdict=Verdict.CONFLICT,
        severity=Severity.CRITICAL,
        confidence_level="MEDIUM",
        evidence_pair=(anchor(14), anchor(22)),
        values=[
            FindingValue(
                claim_id="CLM-1", literal="300 mm", normalized_decimal=Decimal("300"), unit="mm"
            ),
            FindingValue(
                claim_id="CLM-2", literal="250 mm", normalized_decimal=Decimal("250"), unit="mm"
            ),
        ],
        governing_source="Schedule B",
        provision_ref="IRC:37-2018 Cl. 6.3",
        suggested_action="Ask the consultant to reconcile the layer thickness.",
        refutations=[
            Refutation(
                test=RefutationTest.BASIS,
                outcome=RefutationOutcome.CLEARED,
                note="both claims are design basis",
            ),
            Refutation(
                test=RefutationTest.ROUNDING,
                outcome=RefutationOutcome.NOT_APPLICABLE,
                note="difference is 50 mm, not a rounding artefact",
            ),
        ],
        model_stamp=ModelStamp(rule_version="1.0.0", engine_version="1.0.0"),
        observation_text="Schedule B states 300 mm; Chapter 6 states 250 mm.",
        mode=Mode.SYNTHETIC,
    )


def review(status: ReviewStatus = ReviewStatus.NOT_USEFUL) -> Review:
    return Review(
        finding_id="FND-1",
        officer="officer-1",
        status=status,
        ts=datetime(2026, 12, 6, 12, 0, tzinfo=UTC),
    )


@pytest.fixture()
def repo(tmp_path) -> Iterator[Repository]:
    repository = Repository.open(tmp_path / "ledger.sqlite3")
    yield repository
    repository.close()


def test_twelve_c1_tables_exist(repo: Repository) -> None:
    assert repo.table_names() == tuple(sorted(TABLE_NAMES))
    assert len(TABLE_NAMES) == 12
    assert "sqlite_sequence" not in repo.table_names()


def test_wal_is_enabled(repo: Repository) -> None:
    assert repo.journal_mode() == "wal"


def test_project_round_trips_exactly(repo: Repository) -> None:
    repo.add_project(project())
    stored = repo.project("SYN-PROJECT-01")
    assert stored == project()
    assert stored is not None
    assert stored.chainage_limits_m == (Decimal("12000.00"), Decimal("41500.00"))
    assert isinstance(stored.chainage_limits_m[0], Decimal)
    assert repo.project_by_code("SYN-DPR-001") == project()
    assert repo.project("missing") is None


def test_claim_decimal_survives_the_round_trip(repo: Repository) -> None:
    repo.add_claim(claim())
    stored = repo.claim("CLM-1")
    assert stored == claim()
    assert stored is not None
    assert isinstance(stored.value_decimal, Decimal)
    assert str(stored.value_decimal) == "1250.50"


def test_finding_and_refutations_round_trip(repo: Repository) -> None:
    repo.add_finding(finding())
    stored = repo.finding("FND-1")
    assert stored == finding()
    assert stored is not None
    assert [item.test for item in repo.refutations("FND-1")] == [
        RefutationTest.BASIS,
        RefutationTest.ROUNDING,
    ]
    assert repo.counts()["refutations"] == 2


def test_review_round_trips_and_filters(repo: Repository) -> None:
    repo.add_finding(finding())
    repo.add_review(review())
    stored = repo.reviews(finding_id="FND-1")
    assert len(stored) == 1
    assert stored[0].status is ReviewStatus.NOT_USEFUL
    assert repo.latest_review("FND-1") is not None
    assert repo.latest_reviews() == {"FND-1": ReviewStatus.NOT_USEFUL}
    assert repo.findings(status=ReviewStatus.NOT_USEFUL) == (finding(),)
    assert repo.findings(status=ReviewStatus.OPEN) == ()


def test_finding_filters(repo: Repository) -> None:
    repo.add_finding(finding())
    assert repo.findings(severity=Severity.CRITICAL) == (finding(),)
    assert repo.findings(severity=Severity.MINOR) == ()
    assert repo.findings(verdict=Verdict.CONFLICT) == (finding(),)
    assert repo.findings(verdict=Verdict.VERIFIED) == ()


def test_claim_filters_and_bulk_write(repo: Repository) -> None:
    second = claim().model_copy(update={"id": "CLM-2", "attribute": "rate"})
    assert repo.add_claims([claim(), second]) == 2
    assert len(repo.claims()) == 2
    assert repo.claims(attribute="rate") == (second,)
    assert repo.claims(entity_key="doc-syn-01#p1#t0#r1") == (claim(), second)
    assert repo.claims(attribute="unknown") == ()


def test_other_tables_round_trip(repo: Repository) -> None:
    repo.add_asset(
        Asset(id="AST-1", asset_type="bridge", chainage_m=Decimal("12340"), basis=Basis.DESIGN)
    )
    repo.add_document(Document(id="DOC-1", type=DocType.REPORT, revision="R1", sha256=SIXTY_FOUR))
    repo.add_candidate(
        Candidate(
            rule_id="RC-01",
            family="THICKNESS_VS_DESIGN",
            claim_ids=["CLM-1"],
            reason_code="DIFF",
            mode=Mode.SYNTHETIC,
        )
    )
    repo.add_coverage(
        CoverageRecord(rule_id="RC-01", eligible=4, checked=3, unassessed=1, reviewed=0)
    )
    repo.add_rule_card(
        RuleCard(
            id="RC-01",
            title="Layer thickness vs design",
            parameter="thickness_mm",
            provision_ids=["P-1"],
            provenance=Provenance.A,
            status="ACTIVE",
        )
    )
    assert repo.assets()[0].chainage_m == Decimal("12340")
    assert repo.documents()[0].type is DocType.REPORT
    assert repo.candidates()[0].claim_ids == ["CLM-1"]
    assert repo.coverage()[0] == CoverageRecord(
        rule_id="RC-01", eligible=4, checked=3, unassessed=1, reviewed=0
    )
    assert repo.rule_cards()[0].status == "ACTIVE"
    assert repo.provisions() == ()
    assert repo.templates() == ()


def test_reingest_updates_instead_of_duplicating(repo: Repository) -> None:
    repo.add_claim(claim())
    updated = claim().model_copy(update={"literal": "1,300.00", "value_decimal": Decimal("1300")})
    repo.add_claim(updated)
    assert repo.claims() == (updated,)
    assert repo.counts()["claims"] == 1


def test_empty_database_returns_typed_empty_results(repo: Repository) -> None:
    assert repo.projects() == ()
    assert repo.assets() == ()
    assert repo.documents() == ()
    assert repo.claims() == ()
    assert repo.findings() == ()
    assert repo.reviews() == ()
    assert repo.coverage() == ()
    assert repo.rule_cards() == ()
    assert repo.provisions() == ()
    assert repo.templates() == ()
    assert repo.candidates() == ()
    assert repo.project("nope") is None
    assert repo.claim("nope") is None
    assert repo.finding("nope") is None
    assert repo.latest_review("nope") is None
    assert repo.latest_reviews() == {}
    assert repo.findings(status=ReviewStatus.OPEN) == ()


def test_empty_snapshot_is_explicit(repo: Repository) -> None:
    snapshot = repo.snapshot()
    assert isinstance(snapshot, LedgerSnapshot)
    assert snapshot.is_empty
    assert snapshot.project is None
    assert snapshot.claims == ()
    assert snapshot.finding("FND-1") is None
    assert snapshot.status_of("FND-1") is None
    assert snapshot.counts["claims"] == 0
    assert set(snapshot.counts) == set(TABLE_NAMES)


def test_snapshot_reports_the_ingested_state(repo: Repository) -> None:
    repo.add_project(project())
    repo.add_claim(claim())
    repo.add_finding(finding())
    snapshot = repo.snapshot()
    assert not snapshot.is_empty
    assert snapshot.project == project()
    assert snapshot.claims == (claim(),)
    assert snapshot.finding("FND-1") == finding()
    assert snapshot.status_of("FND-1") is None


def test_empty_state_claims_persist(repo: Repository) -> None:
    unreadable = claim().model_copy(
        update={
            "id": "CLM-3",
            "value_decimal": None,
            "value_text": None,
            "empty_state": EmptyState.UNREADABLE,
            "literal": "not legible",
        }
    )
    repo.add_claim(unreadable)
    stored = repo.claim("CLM-3")
    assert stored is not None
    assert stored.empty_state is EmptyState.UNREADABLE
    assert stored.value_decimal is None


def test_repository_opens_an_existing_file(tmp_path) -> None:
    path = tmp_path / "ledger.sqlite3"
    first = Repository.open(path)
    first.add_project(project())
    first.close()
    second = Repository.open(path)
    try:
        assert second.project("SYN-PROJECT-01") == project()
        assert second.journal_mode() == "wal"
    finally:
        second.close()
