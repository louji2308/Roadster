"""P3-03: a header that names its basis still maps to the field it names."""

from roadster.match.headers import load_vocabulary
from roadster.match.normalise import strip_basis


def _name(header: str) -> str | None:
    match = load_vocabulary().lookup(header)
    return match.field.name if match else None


def test_design_chainage_maps_to_chainage() -> None:
    assert _name("Design Chainage") == "chainage"
    assert _name("Existing Chainage") == "chainage"


def test_a_multi_line_header_with_a_unit_maps_and_keeps_the_unit() -> None:
    match = load_vocabulary().lookup("Design\nChainage\n(km)")

    assert match is not None
    assert match.field.name == "chainage"
    assert match.unit == "km"


def test_the_qualifier_is_dropped_only_when_it_leads() -> None:
    assert strip_basis("design chainage") == "chainage"
    assert strip_basis("chainage design") == ""
    assert strip_basis("design") == ""


def test_a_qualified_header_with_no_bare_field_stays_unmapped() -> None:
    assert _name("Design Speed (kmph)") is None


def test_a_plain_header_is_unchanged() -> None:
    assert _name("Chainage") == "chainage"
    assert _name("Design Width (m)") == "width_m"
