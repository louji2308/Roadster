"""Turn project-identity mentions into C1 claims (entity type ``project_identity``).

A package states which road it is for in four places: report text, workbook titles, slide
titles and KMZ names. Each source is read here for the highway number, the section name and
the stated length; the identity engine compares the values across documents (P3-11). Only the
first mention of each attribute in a document is kept, because a repeated mention adds no
evidence. ``entity_key`` carries the document type so the engine can tell schedules (rules of
record) from other documents.
"""

from __future__ import annotations

import re
from collections.abc import Iterable, Sequence
from decimal import Decimal
from hashlib import sha256

from contracts.models import Anchor, Basis, Claim, PdfLocation, SheetLocation

from roadster.extract.pdf import Page, Word
from roadster.extract.workbook import WorkbookCell
from roadster.ledger.confidence import EXACT_TEXT, TEXT_WITHOUT_POSITION
from roadster.match.patterns import pattern

ENTITY_TYPE = "project_identity"
CODE = "project_code"
SECTION = "section_name"
LENGTH = "project_length_km"
ATTRIBUTES = (CODE, SECTION, LENGTH)


def _claim(
    doc_id: str,
    revision: str,
    doc_type: str,
    attribute: str,
    value_text: str,
    location,
    extractor: str,
    *,
    value_decimal: Decimal | None = None,
    unit: str | None = None,
    bbox: tuple[float, float, float, float] | None = None,
) -> Claim:
    claim_id = sha256(
        "\0".join([doc_id, revision, ENTITY_TYPE, doc_type, attribute]).encode("utf-8")
    ).hexdigest()
    return Claim(
        id=claim_id,
        entity_type=ENTITY_TYPE,
        entity_key=doc_type,
        attribute=attribute,
        literal=value_text,
        value_decimal=value_decimal,
        value_text=None if value_decimal is not None else value_text,
        unit=unit,
        basis=Basis.UNKNOWN,
        anchor=Anchor(
            doc_id=doc_id,
            revision=revision,
            location=location,
            extractor=extractor,
            confidence=(
                EXACT_TEXT
                if bbox is not None or isinstance(location, SheetLocation)
                else TEXT_WITHOUT_POSITION
            ),
        ),
    )


def highway_code(text: str) -> str | None:
    """The highway number in ``text``, normalised: ``NH 66/66A`` and ``NH-66`` -> ``NH-66``."""

    found = pattern("nh_number_identity").regex.search(text)
    if found is None:
        return None
    number = re.sub(r"\s+", "", found.group(1)).upper()
    return f"NH-{number}"


def section_name(text: str) -> str | None:
    found = pattern("section_name_identity").regex.search(text)
    if found is None:
        return None
    name = " ".join(found.group(1).split())
    return name or None


def _values(text: str) -> dict[str, str]:
    values: dict[str, str] = {}
    code = highway_code(text)
    if code is not None:
        values[CODE] = code
    section = section_name(text)
    if section is not None:
        values[SECTION] = section
    return values


LINE_TOLERANCE = 3.0


def _word_lines(words: Iterable[Word]) -> list[list[Word]]:
    """Words grouped into printed lines, so a value never runs into the next line."""

    rows: list[list[Word]] = []
    for word in sorted(words, key=lambda w: (w.bbox[1], w.bbox[0])):
        if rows and abs(word.bbox[1] - rows[-1][0].bbox[1]) <= LINE_TOLERANCE:
            rows[-1].append(word)
        else:
            rows.append([word])
    return [sorted(row, key=lambda w: w.bbox[0]) for row in rows]


def _word_marks(words: Sequence[Word]) -> tuple[str, list[tuple[int, Word]]]:
    text = ""
    marks: list[tuple[int, Word]] = []
    for word in words:
        marks.append((len(text), word))
        text += word.text + " "
    return text.rstrip(), marks


def _word_at(marks: Sequence[tuple[int, Word]], offset: int) -> Word | None:
    chosen: Word | None = None
    for at, word in marks:
        if at > offset:
            break
        chosen = word
    return chosen


def claims_from_pdf_pages(
    doc_id: str, revision: str, doc_type: str, pages: Iterable[Page]
) -> list[Claim]:
    """Identity values in the words of a PDF, anchored to the word the value starts at."""

    claims: list[Claim] = []
    seen: set[str] = set()
    for page in pages:
        for line in _word_lines(page.words):
            text, marks = _word_marks(line)
            for attribute, value in _values(text).items():
                if attribute in seen:
                    continue
                found = (
                    pattern("nh_number_identity").regex.search(text)
                    if attribute == CODE
                    else pattern("section_name_identity").regex.search(text)
                )
                word = _word_at(marks, found.start()) if found is not None else None
                bbox = word.bbox if word is not None else None
                location = PdfLocation(
                    page=page.number, bbox=bbox if bbox is not None else (0.0, 0.0, 0.0, 0.0)
                )
                claims.append(
                    _claim(
                        doc_id,
                        revision,
                        doc_type,
                        attribute,
                        value,
                        location,
                        "pdfplumber",
                        bbox=bbox,
                    )
                )
                seen.add(attribute)
        if seen == {CODE, SECTION}:
            break
    return claims


def claims_from_slides(
    doc_id: str, revision: str, doc_type: str, slides: Iterable[dict[str, object]]
) -> list[Claim]:
    claims: list[Claim] = []
    seen: set[str] = set()
    for item in slides:
        for attribute, value in _values(str(item.get("text", ""))).items():
            if attribute in seen:
                continue
            location = SheetLocation(sheet=f"slide {item.get('slide')}", cell="text")
            claims.append(
                _claim(doc_id, revision, doc_type, attribute, value, location, "python-pptx")
            )
            seen.add(attribute)
        if len(seen) == 2:
            break
    return claims


def claims_from_workbook(
    doc_id: str, revision: str, doc_type: str, cells: Iterable[WorkbookCell]
) -> list[Claim]:
    """Identity values from workbook titles: the leading cells of the first sheet."""

    claims: list[Claim] = []
    seen: set[str] = set()
    for cell in cells:
        text = "" if cell.value is None else str(cell.value)
        for attribute, value in _values(text).items():
            if attribute in seen:
                continue
            location = SheetLocation(sheet=cell.sheet, cell=cell.cell)
            claims.append(
                _claim(doc_id, revision, doc_type, attribute, value, location, "openpyxl")
            )
            seen.add(attribute)
        if len(seen) == 2:
            break
    return claims


def claims_from_kmz_names(
    doc_id: str, revision: str, doc_type: str, names: Iterable[str]
) -> list[Claim]:
    """Identity values from KMZ placemark names and the archive name, in order."""

    claims: list[Claim] = []
    seen: set[str] = set()
    for index, name in enumerate(names):
        for attribute, value in _values(name).items():
            if attribute in seen:
                continue
            location = SheetLocation(sheet="placemarks", cell=f"row {index + 1}")
            claims.append(_claim(doc_id, revision, doc_type, attribute, value, location, "kmz"))
            seen.add(attribute)
        if len(seen) == 2:
            break
    return claims


def length_claim(source: Claim, doc_type: str, value: Decimal) -> Claim:
    """A distinct identity view of a stated length claim read elsewhere in the same document."""

    return _claim(
        source.anchor.doc_id,
        source.anchor.revision,
        doc_type,
        LENGTH,
        source.literal,
        source.anchor.location,
        source.anchor.extractor,
        value_decimal=value,
        unit=source.unit,
        bbox=_bbox_of(source),
    )


def _bbox_of(claim: Claim) -> tuple[float, float, float, float] | None:
    location = claim.anchor.location
    return getattr(location, "bbox", None)
