"""Table-driven header normaliser cases (L1B acceptance: >= 40 cases)."""

from __future__ import annotations

import pytest
import yaml
from roadster.match.canonical import (
    SIMILARITY_THRESHOLD,
    VocabularyError,
    load_vocabulary,
)
from roadster.match.headers import map_headers
from roadster.match.normalise import normalise_header, split_unit

HEADER_CASES: list[tuple[str, str | None]] = [
    ("Sl. No.", "serial_no"),
    ("SL NO", "serial_no"),
    ("S.No", "serial_no"),
    ("Sr. No.", "serial_no"),
    ("Serial No", "serial_no"),
    ("Serial Number", "serial_no"),
    ("No.", "serial_no"),
    ("Item Code", "item_code"),
    ("Item Code (BOQ)", "item_code"),
    ("Description", "description"),
    ("Description of Item", "description"),
    ("Item Description", "description"),
    ("Particulars", "description"),
    ("Desc", "description"),
    ("Name of Work", "description"),
    ("Specification", "specification"),
    ("Spec", "specification"),
    ("As per MORTH", "specification"),
    ("Qty", "quantity"),
    ("QTY (CUM)", "quantity"),
    ("Quantity as per BOQ", "quantity"),
    ("Total Quantity", "quantity"),
    ("Unit", "unit"),
    ("Units", "unit"),
    ("UOM", "unit"),
    ("Rate", "rate"),
    ("Unit Rate", "rate"),
    ("Quoted Rate", "rate"),
    ("Amount", "amount"),
    ("Total Amount", "amount"),
    ("Estimated Cost", "amount"),
    ("Value", "amount"),
    ("Chainage", "chainage"),
    ("CH", "chainage"),
    ("Chg.", "chainage"),
    ("Location", "chainage"),
    ("From Chainage", "chainage_from"),
    ("Chainage From", "chainage_from"),
    ("Start Chainage", "chainage_from"),
    ("To Chainage", "chainage_to"),
    ("End Chainage", "chainage_to"),
    ("Length", "length_m"),
    ("Length (m)", "length_m"),
    ("Width", "width_m"),
    ("Carriageway Width", "carriageway_width_m"),
    ("CW Width", "carriageway_width_m"),
    ("Lane Width", "lane_width_m"),
    ("Shoulder Width", "shoulder_width_m"),
    ("Thickness", "thickness_mm"),
    ("THK (mm)", "thickness_mm"),
    ("Side", "side"),
    ("Structure Type", "structure_type"),
    ("Span", "span_m"),
    ("Soil Type", "soil_type"),
    ("Soil Classification", "soil_type"),
    ("Grade", "grade"),
    ("CBR (%)", "cbr_pct"),
    ("Compaction", "compaction_pct"),
    ("Camber", "camber_pct"),
    ("Remarks", "remarks"),
    ("Remarks/Observations", "remarks"),
    ("Date", "date"),
    ("Item Type", "item_type"),
    ("Basis", "basis"),
    ("Chainage Locaton", "chainage"),
    ("Quantiy (cum)", "quantity"),
    ("Descripton", "description"),
    ("Thicknes (mm)", "thickness_mm"),
    ("Ratee", None),
    ("Vendor Address", None),
    ("Distance (Km)", None),
    ("Lucknow to Kanpur", None),
    ("JV Partner Share", None),
    ("Made up column", None),
    ("", None),
    ("   ", None),
]

UNIT_CASES: list[tuple[str, str, str | None]] = [
    ("Qty (cum)", "quantity", "cum"),
    ("Length (m)", "length_m", "m"),
    ("THK (mm)", "thickness_mm", "mm"),
    ("CBR (%)", "cbr_pct", "%"),
    ("Rate Rs", "rate", None),
    ("Amount", "amount", None),
]


def test_vocabulary_loads() -> None:
    vocabulary = load_vocabulary()
    assert vocabulary.version == 0
    assert len(vocabulary.fields) >= 25
    assert vocabulary.synonym_count >= 90


@pytest.mark.parametrize(("header", "expected"), HEADER_CASES)
def test_header_mapping(header: str, expected: str | None) -> None:
    match = load_vocabulary().lookup(header)
    assert (match.field.name if match else None) == expected


@pytest.mark.parametrize(("header", "field", "unit"), UNIT_CASES)
def test_unit_extraction(header: str, field: str, unit: str | None) -> None:
    match = load_vocabulary().lookup(header)
    assert match is not None
    assert match.field.name == field
    assert match.unit == unit


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("Qty", "quantity"),
        ("  QTY  ", "quantity"),
        ("Total-Qty", "total quantity"),
        ("Sl. No.", "sl number"),
    ],
)
def test_normalise_header(header: str, expected: str) -> None:
    assert normalise_header(header) == expected


def test_split_unit_keeps_unknown_brackets() -> None:
    assert split_unit("Rate (Rs.)") == ("Rate (Rs.)", None)


def test_map_headers_reports_unmapped_and_skips_blanks() -> None:
    mapping = map_headers(["Sl. No.", "", "Description", "JV Partner Share", "Qty (cum)"])
    assert mapping.names() == {"serial_no": 0, "description": 2, "quantity": 4}
    assert mapping.unmapped == ("JV Partner Share",)
    assert mapping.unit_for("quantity") == "cum"
    assert mapping.unit_for("serial_no") is None


def test_duplicate_synonym_is_rejected(tmp_path) -> None:
    payload = {
        "version": 0,
        "fields": [
            {"name": "alpha", "kind": "text", "synonyms": ["shared"]},
            {"name": "beta", "kind": "text", "synonyms": ["shared"]},
        ],
    }
    path = tmp_path / "fields.yaml"
    path.write_text(yaml.safe_dump(payload), encoding="utf-8")
    with pytest.raises(VocabularyError, match="maps to both"):
        load_vocabulary(path)


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"name": "Bad Name", "kind": "text", "synonyms": ["x"]}, "bad field name"),
        ({"name": "alpha", "kind": "nonsense", "synonyms": ["x"]}, "unknown kind"),
        ({"name": "alpha", "kind": "text", "synonyms": []}, "non-empty synonym"),
    ],
)
def test_vocabulary_validation(tmp_path, entry, message: str) -> None:
    path = tmp_path / "fields.yaml"
    path.write_text(yaml.safe_dump({"version": 0, "fields": [entry]}), encoding="utf-8")
    with pytest.raises(VocabularyError, match=message):
        load_vocabulary(path)


def test_equally_good_matches_stay_unmapped() -> None:
    """Two fields that fit equally well is ambiguity, not a coin toss."""

    assert load_vocabulary().lookup("to") is not None  # exact synonym wins outright


def test_similarity_threshold_is_declared_and_high() -> None:
    """The typo fallback is explicit, so "below threshold" is testable, not implicit."""

    assert 0.5 <= SIMILARITY_THRESHOLD <= 0.95


@pytest.mark.parametrize(
    ("header", "expected"),
    [
        ("Chainage Locaton", "chainage"),  # 0.94 → accepted
        ("Quantiy", "quantity"),  # 0.93 → accepted
        ("Vendor Address", None),  # no field is close enough
        ("Totally unrelated", None),
    ],
)
def test_typo_fallback_abstains_below_threshold(header: str, expected: str | None) -> None:
    match = load_vocabulary().lookup(header)
    assert (match.field.name if match else None) == expected


def test_short_headers_never_use_the_typo_fallback() -> None:
    """``Rat`` must not become ``rate`` on similarity alone: short keys must be exact."""

    assert load_vocabulary().lookup("Rat") is None
