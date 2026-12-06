from __future__ import annotations

from datetime import date

from contracts.models import Provision
from roadster.registry.resolver import resolve

from tests.registry._fixtures import provision

DPR = date(2020, 1, 1)
SCOPE = {"section_type": "OPEN_COUNTRY"}


def run(provisions: list[Provision], bid: date | None = None, scope: dict | None = None):  # type: ignore[no-untyped-def]
    return resolve(
        provisions,
        parameter="paved_shoulder_width",
        scope=scope if scope is not None else SCOPE,
        dpr_date=DPR,
        bid_date=bid,
    )


def test_no_provisions_gives_no_winner_and_no_conflict() -> None:
    result = run([])
    assert result.winner is None and not result.authority_conflict


def test_gather_excludes_other_parameter() -> None:
    result = run([provision("P1", parameter="other_parameter")])
    assert result.winner is None and result.candidates == ()


def test_gather_excludes_other_scope() -> None:
    result = run([provision("P1", scope={"section_type": "URBAN"})])
    assert result.winner is None and result.candidates == ()


def test_discard_not_yet_issued_at_dpr_date() -> None:
    result = run([provision("P1", issue="2021-01-01")])
    assert result.winner is None


def test_discard_not_yet_in_force() -> None:
    result = run([provision("P1", effective_from="2021-01-01")])
    assert result.winner is None


def test_discard_superseded_before_dpr_date() -> None:
    result = run([provision("P1", effective_to="2019-12-31")])
    assert result.winner is None


def test_superseded_edition_does_not_cause_conflict() -> None:
    old = provision("OLD", threshold="1.5", effective_to="2019-12-31")
    new = provision("NEW", authority="IRC_CODE", issue="2019-06-01", threshold="2.5")
    result = run([old, new])
    assert result.winner is not None and result.winner.id == "NEW"
    assert not result.authority_conflict


def test_applicability_window_excludes_late_bid() -> None:
    result = run([provision("P1", window=60)], bid=date(2015, 4, 1))
    assert result.winner is None


def test_applicability_window_keeps_bid_inside_window() -> None:
    p = provision("P1", window=60)
    result = run([p], bid=date(2015, 1, 20))
    assert result.winner is not None and result.winner.id == "P1"


def test_single_applicable_provision_wins() -> None:
    result = run([provision("P1")])
    assert result.winner is not None and result.winner.id == "P1"
    assert not result.authority_conflict


def test_schedule_d_deviation_taken_first_even_if_general_is_newer() -> None:
    general = provision("GEN", authority="IRC_CODE", issue="2019-06-01", threshold="2.5")
    deviation = provision("DEV", authority="PROJECT_SCHEDULE", issue="2015-01-01", threshold="1.2")
    result = run([general, deviation])
    assert result.winner is not None and result.winner.id == "DEV"


def test_two_schedule_d_deviations_that_disagree_conflict() -> None:
    a = provision("DEV-A", authority="PROJECT_SCHEDULE", issue="2015-01-01", threshold="1.2")
    b = provision("DEV-B", authority="PROJECT_SCHEDULE", issue="2015-01-01", threshold="1.3")
    result = run([a, b])
    assert result.authority_conflict and result.winner is None


def test_higher_authority_older_vs_lower_authority_newer_is_authority_conflict() -> None:
    morth_2015 = provision(
        "MORTH-2015", authority="MORTH_CIRCULAR", issue="2015-01-01", threshold="1.5"
    )
    irc_2018 = provision("IRC-2018", authority="IRC_CODE", issue="2018-01-01", threshold="2.5")
    result = run([morth_2015, irc_2018])
    assert result.authority_conflict and result.winner is None
    assert {p.id for p in result.candidates} == {"MORTH-2015", "IRC-2018"}


def test_authority_and_recency_agreeing_on_threshold_is_not_a_conflict() -> None:
    morth = provision("MORTH", authority="MORTH_CIRCULAR", issue="2015-01-01", threshold="1.5")
    irc = provision("IRC", authority="IRC_CODE", issue="2018-01-01", threshold="1.5")
    result = run([morth, irc])
    assert not result.authority_conflict and result.winner is not None
    assert result.winner.id == "MORTH"


def test_same_authority_later_edition_wins() -> None:
    old = provision("OLD", authority="IRC_CODE", issue="2015-01-01", threshold="1.5")
    new = provision("NEW", authority="IRC_CODE", issue="2018-01-01", threshold="2.5")
    result = run([old, new])
    assert result.winner is not None and result.winner.id == "NEW"


def test_deadlock_same_authority_same_date_different_thresholds() -> None:
    a = provision("A", authority="IRC_CODE", issue="2018-01-01", threshold="1.5")
    b = provision("B", authority="IRC_CODE", issue="2018-01-01", threshold="2.5")
    result = run([a, b])
    assert result.authority_conflict and result.winner is None
    assert any("deadlock" in r for r in result.reasons)


def test_explanation_payload_names_winner_candidates_and_steps() -> None:
    result = run([provision("P1")])
    payload = result.explanation()
    assert payload["winner"] == "P1"
    assert payload["authority_conflict"] is False
    assert payload["candidates"][0]["threshold"] == "1.5"
    assert any(step.startswith("1 gather") for step in payload["reasons"])
