"""KMZ chainage spacing (D19) on seed-0 and on hard negatives."""

from __future__ import annotations

from roadster.engines.kmz import engine
from roadster.engines.kmz.claims import claims_from_placemarks, claims_from_structure_table
from roadster.extract.kmz import Placemark
from roadster.extract.pdf import Cell, Table
from support import Ctx, entity_keys, load_seed0_claims

SCHEDULED = {"BR-01": 1000, "BR-02": 2000, "BR-03": 3500, "BR-04": 4000, "BR-05": 6000}


def _coordinates(metres: float, shift: float = 0.0) -> str:
    m = metres + shift
    return f"{77 + m * 1e-6:.6f},{28 + m * 5e-7:.6f},0"


def _schedule_table(entries: dict[str, int]) -> Table:
    header = ("Sl.", "Type", "Description", "Ch. (m)")
    cells: list[Cell] = []
    rows = [header] + [
        (str(i), "BRIDGE", f"{key} - Minor bridge", f"{metres // 1000}+{metres % 1000:03d}.000")
        for i, (key, metres) in enumerate(entries.items(), 1)
    ]
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            cells.append(
                Cell(
                    row=r, column=c, text=text, bbox=(0.0, 0.0, 1.0, 1.0), row_span=1, column_span=1
                )
            )
    return Table(cells=tuple(cells))


def _claims(markers: dict[str, float]):
    schedule = claims_from_structure_table("SCH_B", "R3", 1, _schedule_table(SCHEDULED))
    placemarks = [
        Placemark(name=key, coordinates=_coordinates(metres)) for key, metres in markers.items()
    ]
    return schedule + claims_from_placemarks("KMZ", "R3", placemarks)


def test_seed0_flags_the_offset_marker_only():
    claims = list(load_seed0_claims())
    candidates = [c for c in engine.run(Ctx(claims)) if c.family == "D19"]
    assert [c.reason_code for c in candidates] == ["KMZ_SPACING_OFFSET"]
    assert [entity_keys(claims)[c.claim_ids[0]] for c in candidates] == ["BR-02"]


def test_markers_on_their_scheduled_chainage_are_silent():
    claims = _claims({key: float(metres) for key, metres in SCHEDULED.items()})
    assert engine.run(Ctx(claims)) == []


def test_small_uniform_offset_is_silent_because_the_reference_moves_with_it():
    claims = _claims({key: float(metres) + 4.0 for key, metres in SCHEDULED.items()})
    assert engine.run(Ctx(claims)) == []


def test_offset_above_ten_metres_is_flagged():
    markers = {key: float(metres) for key, metres in SCHEDULED.items()}
    markers["BR-03"] += 25.0
    candidates = engine.run(Ctx(_claims(markers)))
    assert [c.reason_code for c in candidates] == ["KMZ_SPACING_OFFSET"]


def test_too_few_matched_markers_abstains():
    claims = claims_from_placemarks(
        "KMZ", "R3", [Placemark(name="BR-01", coordinates=_coordinates(1000.0))]
    ) + claims_from_structure_table("SCH_B", "R3", 1, _schedule_table({"BR-01": 1000}))
    assert engine.run(Ctx(claims)) == []
