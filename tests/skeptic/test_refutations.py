from __future__ import annotations

from datetime import date

from contracts.models import Basis, EmptyState, RefutationOutcome
from roadster.skeptic.refutations import (
    SkepticContext,
    check_basis,
    check_definition,
    check_provision,
    check_read,
    check_revision,
    check_rounding,
    check_subtotal,
)

from tests.skeptic.factories import candidate, claim, provision


def test_basis_refuted_when_known_bases_differ() -> None:
    claims = [claim("a", "10.00", basis=Basis.EXISTING), claim("b", "10.00", basis=Basis.DESIGN)]
    check = check_basis(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.RECLASSIFIED


def test_basis_survives_when_bases_match_or_are_unknown() -> None:
    claims = [claim("a", "10.00"), claim("b", "12.00", basis=Basis.UNKNOWN)]
    check = check_basis(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.CLEARED


def test_revision_refuted_when_revisions_differ() -> None:
    claims = [claim("a", "10.00"), claim("b", "12.00", revision="SYN-REV-2")]
    check = check_revision(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.DOWNGRADED


def test_revision_survives_on_same_revision() -> None:
    claims = [claim("a", "10.00"), claim("b", "12.00")]
    check = check_revision(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.CLEARED


def test_definition_refuted_when_attributes_differ() -> None:
    claims = [claim("a", "10.00", attribute="width"), claim("b", "12.00", attribute="formation")]
    check = check_definition(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.RECLASSIFIED


def test_definition_survives_on_same_attribute() -> None:
    claims = [claim("a", "10.00"), claim("b", "12.00")]
    check = check_definition(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.CLEARED


def test_definition_not_applicable_to_boq_area_relation() -> None:
    claims = [
        claim("q", "9000.00", attribute="boq_quantity"),
        claim("l", "1250.00", attribute="boq_length"),
        claim("w", "7.50", attribute="boq_width"),
    ]
    cand = candidate("q", "l", "w", family="BOQ-QTY-LENGTH", rule="BOQ-QTY-LENGTH")
    check = check_definition(cand, claims, SkepticContext())
    assert check.outcome is RefutationOutcome.NOT_APPLICABLE


def test_definition_not_applicable_to_arithmetic_relation() -> None:
    claims = [claim("a", "10.00", attribute="quantity"), claim("b", "12.00", attribute="rate")]
    cand = candidate("a", "b", family="ARITH-TOTAL", rule="ARITH-TOTAL")
    check = check_definition(cand, claims, SkepticContext())
    assert check.outcome is RefutationOutcome.NOT_APPLICABLE


def test_definition_still_refutes_deck_and_carriageway_width() -> None:
    claims = [
        claim("c", "7.50", attribute="carriageway_width"),
        claim("d", "8.50", attribute="deck_width"),
    ]
    cand = candidate("c", "d", family="ATTR-DRIFT", rule="ATTR-DRIFT")
    check = check_definition(cand, claims, SkepticContext())
    assert check.outcome is RefutationOutcome.RECLASSIFIED


def test_read_refuted_by_unreadable_claim() -> None:
    claims = [claim("a", "10.00"), claim("b", None, empty_state=EmptyState.UNREADABLE)]
    check = check_read(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.DOWNGRADED


def test_read_survives_when_all_readable() -> None:
    claims = [claim("a", "10.00"), claim("b", "12.00")]
    check = check_read(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.CLEARED


def test_read_not_applicable_without_claims() -> None:
    check = check_read(candidate("a"), [], SkepticContext())
    assert check.outcome is RefutationOutcome.NOT_APPLICABLE


def test_provision_refuted_when_no_provision_in_force() -> None:
    ctx = SkepticContext(bid_date=date(2026, 6, 1))
    check = check_provision(candidate("a", reason="BELOW_THRESHOLD"), [claim("a", "10.00")], ctx)
    assert check.outcome is RefutationOutcome.DOWNGRADED


def test_provision_refuted_when_only_expired_provision_exists() -> None:
    expired = provision(effective_to=date(2025, 12, 31))
    ctx = SkepticContext(provisions=(expired,), bid_date=date(2026, 6, 1))
    check = check_provision(candidate("a", reason="BELOW_THRESHOLD"), [claim("a", "10.00")], ctx)
    assert check.outcome is RefutationOutcome.DOWNGRADED


def test_provision_survives_with_provision_in_force() -> None:
    ctx = SkepticContext(provisions=(provision(),), bid_date=date(2026, 6, 1))
    check = check_provision(candidate("a", reason="BELOW_THRESHOLD"), [claim("a", "10.00")], ctx)
    assert check.outcome is RefutationOutcome.CLEARED


def test_provision_not_applicable_to_non_compliance_reason() -> None:
    check = check_provision(candidate("a", "b"), [claim("a", "10.00")], SkepticContext())
    assert check.outcome is RefutationOutcome.NOT_APPLICABLE


def test_subtotal_refuted_when_gap_equals_another_line_item() -> None:
    claims = [
        claim("a", "10.00", derived_from=("c",)),
        claim("b", "7.00"),
        claim("c", "3.00"),
    ]
    check = check_subtotal(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.RECLASSIFIED


def test_subtotal_survives_when_gap_matches_no_line_item() -> None:
    claims = [
        claim("a", "10.00", derived_from=("c",)),
        claim("b", "7.00"),
        claim("c", "4.00"),
    ]
    check = check_subtotal(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.CLEARED


def test_subtotal_not_applicable_without_derived_claims() -> None:
    claims = [claim("a", "10.00"), claim("b", "7.00")]
    check = check_subtotal(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.NOT_APPLICABLE


def test_rounding_refuted_when_values_agree_at_two_dp() -> None:
    claims = [claim("a", "12.00"), claim("b", "12.004")]
    check = check_rounding(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.RECLASSIFIED


def test_rounding_survives_when_values_differ_beyond_cent() -> None:
    claims = [claim("a", "12.00"), claim("b", "12.50")]
    check = check_rounding(candidate("a", "b"), claims, SkepticContext())
    assert check.outcome is RefutationOutcome.CLEARED


def test_single_claim_makes_pairwise_tests_not_applicable() -> None:
    claims = [claim("a", "10.00")]
    ctx = SkepticContext()
    for test in (check_basis, check_revision, check_definition, check_rounding):
        assert test(candidate("a"), claims, ctx).outcome is RefutationOutcome.NOT_APPLICABLE
