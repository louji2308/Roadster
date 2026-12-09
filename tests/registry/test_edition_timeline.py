from __future__ import annotations

from datetime import date

from roadster.registry.loader import load_registry
from roadster.registry.resolver import resolve

from tests.registry._fixtures import provision

DPR = date(2019, 1, 1)
SCOPE = {"section_type": "OPEN_COUNTRY"}


def run(provisions, bid: date):  # type: ignore[no-untyped-def]
    return resolve(
        provisions,
        parameter="paved_shoulder_width",
        scope=SCOPE,
        dpr_date=DPR,
        bid_date=bid,
    )


def _pair(morth_window: int | None, irc_window: int | None):  # type: ignore[no-untyped-def]
    morth = provision(
        "MORTH-2015",
        authority="MORTH_CIRCULAR",
        issue="2015-01-01",
        threshold="1.5",
        window=morth_window,
    )
    irc = provision(
        "IRC-2018",
        authority="IRC_CODE",
        issue="2018-01-01",
        threshold="2.5",
        window=irc_window,
    )
    return [morth, irc]


def test_disagreeing_provisions_with_bid_inside_both_windows_conflict() -> None:
    result = run(_pair(1500, 1000), date(2018, 6, 1))
    assert result.authority_conflict and result.winner is None
    assert {p.id for p in result.candidates} == {"MORTH-2015", "IRC-2018"}


def test_only_the_morth_edition_governs_when_bid_is_inside_its_window_alone() -> None:
    result = run(_pair(1500, 1000), date(2016, 6, 1))
    assert result.winner is not None and result.winner.id == "MORTH-2015"
    assert not result.authority_conflict


def test_only_the_irc_edition_governs_when_bid_is_after_the_morth_window() -> None:
    result = run(_pair(1500, 1000), date(2019, 6, 1))
    assert result.winner is not None and result.winner.id == "IRC-2018"
    assert not result.authority_conflict


def test_bid_outside_both_windows_gives_no_winner_and_no_conflict() -> None:
    result = run(_pair(1500, 1000), date(2021, 1, 1))
    assert result.winner is None and not result.authority_conflict


def test_shipped_records_without_verified_windows_stay_in_authority_conflict() -> None:
    result = run(list(load_registry().provisions), date(2018, 6, 1))
    assert result.authority_conflict and result.winner is None
