"""Interval coverage (D18) on seed-0 and on hard negatives."""

from __future__ import annotations

from collections import Counter

from roadster.engines.interval import engine
from roadster.engines.interval.claims import claims_from_table
from roadster.extract.pdf import Cell, Table
from support import Ctx, entity_keys, load_seed0_claims

HEADER = ("Sl.", "From (km+m)", "To (km+m)", "Length (m)")


def _table(rows: list[tuple[str, str, str, str]]) -> Table:
    cells: list[Cell] = []
    for r, row in enumerate([HEADER, *rows]):
        for c, text in enumerate(row):
            cells.append(
                Cell(
                    row=r, column=c, text=text, bbox=(0.0, 0.0, 1.0, 1.0), row_span=1, column_span=1
                )
            )
    return Table(cells=tuple(cells))


def _run(rows: list[tuple[str, str, str, str]]):
    claims = claims_from_table("TCS", "R3", 1, _table(rows))
    return engine.run(Ctx(claims)), claims


def test_seed0_finds_one_gap_and_one_overlap():
    claims = list(load_seed0_claims())
    candidates = [c for c in engine.run(Ctx(claims)) if c.family == "D18"]
    assert Counter(c.reason_code for c in candidates) == {
        "INTERVAL_GAP": 1,
        "INTERVAL_OVERLAP": 1,
    }
    keys = entity_keys(claims)
    gap = next(c for c in candidates if c.reason_code == "INTERVAL_GAP")
    overlap = next(c for c in candidates if c.reason_code == "INTERVAL_OVERLAP")
    assert {keys[i] for i in gap.claim_ids} == {"TCS-r2", "TCS-r3"}
    assert {keys[i] for i in overlap.claim_ids} == {"TCS-r3", "TCS-r4"}


def test_contiguous_intervals_are_silent():
    candidates, _ = _run(
        [
            ("TCS-01", "0+00.000", "2+00.000", "2000.00"),
            ("TCS-02", "2+00.000", "4+500.000", "2500.00"),
            ("TCS-03", "4+500.000", "5+000.000", "500.00"),
        ]
    )
    assert candidates == []


def test_length_column_mismatch_is_reported():
    candidates, _ = _run([("TCS-01", "0+00.000", "2+00.000", "2100.00")])
    assert [c.reason_code for c in candidates] == ["INTERVAL_LENGTH_MISMATCH"]


def test_duplicate_interval_id_is_reported():
    candidates, _ = _run(
        [
            ("TCS-01", "0+00.000", "2+00.000", "2000.00"),
            ("TCS-01", "2+00.000", "4+00.000", "2000.00"),
        ]
    )
    assert [c.reason_code for c in candidates] == ["INTERVAL_DUPLICATE_ID"]


def test_unreadable_chainage_row_abstains_without_inventing_a_gap():
    candidates, _ = _run(
        [
            ("TCS-01", "0+00.000", "2+00.000", "2000.00"),
            ("TCS-02", "junk", "junk", "100.00"),
            ("TCS-03", "2+00.000", "3+00.000", "1000.00"),
        ]
    )
    assert candidates == []


def test_touching_boundary_within_tolerance_is_silent():
    candidates, _ = _run(
        [
            ("TCS-01", "0+00.000", "2+00.000", "2000.00"),
            ("TCS-02", "2+00.005", "3+00.000", "999.99"),
        ]
    )
    assert candidates == []
