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


def run_at(provisions, when: date):  # type: ignore[no-untyped-def]
    return resolve(
        provisions,
        parameter="paved_shoulder_width",
        scope=SCOPE,
        dpr_date=when,
        bid_date=when,
    )


def test_shipped_shoulder_editions_follow_bid_date() -> None:
    shipped = list(load_registry().provisions)
    by_date = {
        date(2018, 6, 1): "PROV-SHOULDER-PAVED-OPEN-SP73-2018",
        date(2020, 9, 1): "PROV-SHOULDER-OPEN-MORTH-2020",
        date(2024, 9, 1): "PROV-SHOULDER-OPEN-MORTH-2024",
    }
    for when, expected in by_date.items():
        result = run_at(shipped, when)
        assert not result.authority_conflict, when
        assert result.winner is not None and result.winner.id == expected, when


def test_shipped_radius_editions_follow_bid_date() -> None:
    from roadster.registry.resolver import resolve as _resolve

    shipped = list(load_registry().provisions)

    def radius(when: date, terrain: str):  # type: ignore[no-untyped-def]
        return _resolve(
            shipped,
            parameter="min_horizontal_radius",
            scope={"terrain": terrain},
            dpr_date=when,
            bid_date=when,
        )

    after = radius(date(2019, 6, 1), "PLAIN_ROLLING")
    assert not after.authority_conflict
    assert after.winner is not None and after.winner.id == "PROV-RADIUS-IRC-SP73-2018-PLAIN-ROLLING"
    before = radius(date(2016, 6, 1), "FLAT")
    assert not before.authority_conflict
    assert before.winner is not None and before.winner.id == "PROV-RADIUS-MORTH-1984-FLAT"
