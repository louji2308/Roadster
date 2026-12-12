from decimal import Decimal
from pathlib import Path

from contracts.models import Basis, DocType, EmptyState, PdfLocation
from reportlab.pdfgen import canvas
from roadster.extract.pdf import Page, extract_pdf
from roadster.extract.prose import EXTRACTOR, claims_from_prose
from roadster.ledger.confidence import EXACT_TEXT
from roadster.pipeline.extract import PackageDocument, extract_document


def _text_pdf(path: Path, lines: list[str]) -> Path:
    writer = canvas.Canvas(str(path), pagesize=(600, 400))
    for index, line in enumerate(lines):
        writer.drawString(40, 360 - 20 * index, line)
    writer.save()
    return path


def _pages(tmp_path: Path, lines: list[str]) -> tuple[Page, ...]:
    return extract_pdf(_text_pdf(tmp_path / "prose.pdf", lines)).pages


def _single(claims, attribute: str):
    found = [claim for claim in claims if claim.attribute == attribute]
    assert len(found) == 1
    return found[0]


def test_stated_values_in_running_text_become_anchored_claims(tmp_path: Path) -> None:
    lines = [
        "Project length 12.5 km",
        "Design speed 100 kmph",
        "Total structures 4",
        "Chainage limits 0+000 to 12+500",
    ]
    pages = _pages(tmp_path, lines)
    claims = claims_from_prose("doc-1", "1", pages)

    length = _single(claims, "project_length_km")
    assert length.value_decimal == Decimal("12.5")
    assert length.unit == "km"
    assert length.entity_type == "PROJECT"
    assert length.entity_key == "PROJECT"
    assert length.basis is Basis.UNKNOWN
    assert length.empty_state is None

    speed = _single(claims, "design_speed")
    assert speed.value_decimal == Decimal("100")
    assert speed.unit == "kmph"

    count = _single(claims, "structure_count")
    assert count.value_decimal == Decimal("4")
    assert count.unit is None

    limits = _single(claims, "chainage_limits")
    assert limits.value_decimal is None
    assert limits.value_text == "0+000 to 12+500"
    assert limits.empty_state is None

    words = {word.text: word for word in pages[0].words}
    for claim in (length, speed, count, limits):
        assert claim.anchor.doc_id == "doc-1"
        assert claim.anchor.revision == "1"
        assert claim.anchor.extractor == EXTRACTOR
        assert claim.anchor.confidence == EXACT_TEXT
        assert isinstance(claim.anchor.location, PdfLocation)
        assert claim.anchor.location.page == 1
        x0, top, x1, bottom = claim.anchor.location.bbox
        assert x1 > x0 and bottom > top

    first, last = words["Project"], words["km"]
    assert length.anchor.location.bbox == (
        first.bbox[0],
        min(first.bbox[1], last.bbox[1]),
        last.bbox[2],
        max(first.bbox[3], last.bbox[3]),
    )


def test_stated_value_that_does_not_parse_is_unreadable_not_skipped(tmp_path: Path) -> None:
    claims = claims_from_prose(
        "doc-1", "1", _pages(tmp_path, ["Lanes: to be confirmed", "Total structures:"])
    )

    lanes = _single(claims, "lanes")
    assert lanes.empty_state is EmptyState.UNREADABLE
    assert lanes.value_decimal is None and lanes.value_text is None
    assert lanes.literal == "to be confirmed"

    count = _single(claims, "structure_count")
    assert count.empty_state is EmptyState.UNREADABLE
    assert count.value_decimal is None and count.value_text is None
    assert count.literal == "Total structures:"


def test_connective_before_a_number_still_states_the_value(tmp_path: Path) -> None:
    lines = ["The project length is 12.5 km.", "Design speed of 100 kmph"]
    claims = claims_from_prose("doc-1", "1", _pages(tmp_path, lines))
    assert _single(claims, "project_length_km").value_decimal == Decimal("12.5")
    assert _single(claims, "design_speed").value_decimal == Decimal("100")


def test_bare_labels_in_narrative_are_not_stated_values(tmp_path: Path) -> None:
    lines = ["Two lanes of traffic are provided", "Design speed of the road is set in Annex"]
    assert claims_from_prose("doc-1", "1", _pages(tmp_path, lines)) == []


def test_project_length_in_brackets_is_left_to_the_derivation_engine(tmp_path: Path) -> None:
    claims = claims_from_prose("doc-1", "1", _pages(tmp_path, ["Project length (km) 12.5"]))
    assert claims == []


def test_text_without_a_label_yields_no_claim(tmp_path: Path) -> None:
    claims = claims_from_prose("doc-1", "1", _pages(tmp_path, ["The road is 12.5 km long"]))
    assert claims == []


def test_pipeline_reads_prose_values_from_a_text_only_pdf(tmp_path: Path) -> None:
    path = _text_pdf(tmp_path / "prose.pdf", ["Project length 12.5 km", "Total structures 4"])
    document = PackageDocument(
        id="doc-1",
        type=DocType.REPORT,
        revision="1",
        path=path,
        relative="prose.pdf",
        format="pdf",
        sha256="0" * 64,
        status="OK",
    )

    claims, status, _ = extract_document(document)

    assert status == "OK"
    stated = [
        claim
        for claim in claims
        if claim.attribute == "project_length_km" and claim.entity_type == "PROJECT"
    ]
    assert [claim.value_decimal for claim in stated] == [Decimal("12.5")]
    assert _single(claims, "structure_count").value_decimal == Decimal("4")
    prose = [
        claim for claim in claims if claim.attribute in {"project_length_km", "structure_count"}
    ]
    assert all(claim.anchor.extractor == EXTRACTOR for claim in prose)
