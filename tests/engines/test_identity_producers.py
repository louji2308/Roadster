"""P3-11: project identity is collected from every source and an outlier is reported."""

from decimal import Decimal
from pathlib import Path

from contracts.models import Anchor, Basis, Claim, PdfLocation, SheetLocation
from reportlab.pdfgen import canvas
from roadster.engines.identity.claims import (
    CODE,
    ENTITY_TYPE,
    LENGTH,
    SECTION,
    claims_from_kmz_names,
    claims_from_pdf_pages,
    claims_from_slides,
    claims_from_workbook,
    highway_code,
    length_claim,
    section_name,
)
from roadster.engines.identity.engine import ProjectIdentityEngine
from roadster.extract.pdf import Page, extract_pdf
from roadster.extract.workbook import WorkbookCell
from roadster.pipeline.engines import RunContext


def _text_pdf(path: Path, lines: list[str]) -> Path:
    writer = canvas.Canvas(str(path), pagesize=(600, 400))
    for index, line in enumerate(lines):
        writer.drawString(40, 360 - 20 * index, line)
    writer.save()
    return path


def _pages(tmp_path: Path, lines: list[str]) -> tuple[Page, ...]:
    return extract_pdf(_text_pdf(tmp_path / "identity.pdf", lines)).pages


def test_highway_number_is_normalised_from_every_spelling() -> None:
    assert highway_code("NH-17 Walayar to Vadakkancherry") == "NH-17"
    assert highway_code("Improvement of NH 66") == "NH-66"
    assert highway_code("NH 66/66A") == "NH-66/66A"
    assert highway_code("NH \u2013 206") == "NH-206"
    assert highway_code("no highway here") is None


def test_section_name_is_read_after_the_word_section() -> None:
    assert section_name("Section Walayar - Vadakkancherry") == "Walayar - Vadakkancherry"
    assert section_name("section from km 0 to 12") is None


def test_pdf_pages_yield_code_and_section_claims(tmp_path: Path) -> None:
    pages = _pages(tmp_path, ["NH-17 Section Walayar - Vadakkancherry", "Project length 12.5 km"])
    claims = claims_from_pdf_pages("doc-1", "1", "REPORT", pages)

    by_attribute = {claim.attribute: claim for claim in claims}
    assert by_attribute[CODE].value_text == "NH-17"
    assert by_attribute[SECTION].value_text == "Walayar - Vadakkancherry"
    assert all(claim.entity_type == ENTITY_TYPE for claim in claims)
    assert all(claim.anchor.confidence == 1.0 for claim in claims)


def test_slides_and_workbook_titles_and_kmz_names_yield_claims() -> None:
    slides = [{"slide": 1, "text": "NH-206 Section Tumkur - Honnavar"}]
    cells = [
        WorkbookCell("Cover", "A1", "NH-206", None, None, False),
        WorkbookCell("Cover", "A2", "Section Tumkur - Honnavar", None, None, False),
    ]
    names = ["NH-206.kmz", "Section Tumkur - Honnavar"]

    slide_claims = claims_from_slides("doc-1", "1", "SLIDES", slides)
    cell_claims = claims_from_workbook("doc-1", "1", "BOQ", cells)
    kmz_claims = claims_from_kmz_names("doc-1", "1", "DRAWING", names)

    for claims in (slide_claims, cell_claims, kmz_claims):
        values = {claim.attribute: claim.value_text for claim in claims}
        assert values == {CODE: "NH-206", SECTION: "Tumkur - Honnavar"}
        assert all(claim.anchor.confidence == 1.0 for claim in claims)


def test_stated_length_becomes_an_identity_claim() -> None:
    source = Claim(
        id="length-1",
        entity_type="PROJECT",
        entity_key="PROJECT",
        attribute="project_length_km",
        literal="12.5 km",
        value_decimal=Decimal("12.5"),
        unit="km",
        basis=Basis.UNKNOWN,
        anchor=_anchor(),
    )
    claim = length_claim(source, "REPORT", Decimal("12.5"))

    assert claim.attribute == LENGTH
    assert claim.entity_type == ENTITY_TYPE
    assert claim.value_decimal == Decimal("12.5")
    assert claim.id != source.id


def _anchor() -> Anchor:
    return Anchor(
        doc_id="doc-1",
        revision="1",
        location=PdfLocation(page=1, bbox=(0.0, 0.0, 10.0, 10.0)),
        extractor="test",
        confidence=1.0,
    )


def _claim(doc: str, attribute: str, value: str, entity: str = "REPORT") -> Claim:
    return Claim(
        id=f"{doc}-{attribute}",
        entity_type=ENTITY_TYPE,
        entity_key=entity,
        attribute=attribute,
        literal=value,
        value_text=value,
        basis=Basis.UNKNOWN,
        anchor=_anchor().model_copy(update={"doc_id": doc}),
    )


def _run(*claims: Claim):
    return ProjectIdentityEngine().run(RunContext(claims=tuple(claims)))


def test_one_outlier_document_yields_one_identity_candidate() -> None:
    candidates = _run(
        _claim("doc-a", CODE, "NH-17", "SCHEDULE_A"),
        _claim("doc-b", CODE, "NH-17", "SCHEDULE_B"),
        _claim("doc-c", CODE, "NH-206", "REPORT"),
    )

    assert len(candidates) == 1
    assert candidates[0].reason_code == "PROJECT_CODE_OUTLIER"
    assert candidates[0].claim_ids[0] == "doc-c-project_code"


def test_no_outlier_yields_no_candidate() -> None:
    assert (
        _run(
            _claim("doc-a", CODE, "NH-17", "SCHEDULE_A"),
            _claim("doc-b", CODE, "NH-17", "REPORT"),
        )
        == []
    )


def test_section_name_outlier_is_reported() -> None:
    candidates = _run(
        _claim("doc-a", SECTION, "Walayar - Vadakkancherry", "SCHEDULE_A"),
        _claim("doc-b", SECTION, "Tumkur - Honnavar", "REPORT"),
        _claim("doc-c", SECTION, "Walayar - Vadakkancherry", "REPORT"),
    )

    assert [item.reason_code for item in candidates] == ["SECTION_NAME_OUTLIER"]


def test_no_strict_majority_emits_nothing() -> None:
    assert (
        _run(
            _claim("doc-a", CODE, "NH-17", "REPORT-1"),
            _claim("doc-b", CODE, "NH-206", "REPORT-2"),
        )
        == []
    )


def test_a_schedule_code_is_the_rule_of_record() -> None:
    candidates = _run(
        _claim("doc-a", CODE, "NH-17", "SCHEDULE_A"),
        _claim("doc-b", CODE, "NH-206", "REPORT"),
    )

    assert len(candidates) == 1
    assert candidates[0].claim_ids[0] == "doc-b-project_code"


def test_claim_ids_stay_stable_across_sources() -> None:
    slides = [{"slide": 1, "text": "NH-17 Section A - B"}]
    first = claims_from_slides("doc-1", "1", "REPORT", slides)
    second = claims_from_slides("doc-1", "1", "REPORT", slides)
    assert [claim.id for claim in first] == [claim.id for claim in second]


def test_unreadable_identity_is_not_invented() -> None:
    claims = claims_from_slides("doc-1", "1", "REPORT", [{"slide": 1, "text": "No title"}])
    assert claims == []


def test_location_types_are_carried() -> None:
    claims = claims_from_workbook(
        "doc-1", "1", "BOQ", [WorkbookCell("Cover", "B2", "NH-17", None, None, False)]
    )
    assert isinstance(claims[0].anchor.location, SheetLocation)
    assert claims[0].anchor.location.cell == "B2"
