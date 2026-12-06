"""Read-back verification of a generated package.

``verify_package`` re-opens every generated file and checks that the value recorded in
the manifest really is what a reader sees at the recorded location. It is the acceptance
test for "anchors read back" and the basis of the ``--check`` CLI flag.
"""

from __future__ import annotations

import json
import zipfile
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import pdfplumber
from openpyxl import load_workbook
from pptx import Presentation

from roadster.synth.manifest import validate

KML_NS = "{http://www.opengis.net/kml/2.2}"


@dataclass
class Report:
    checked: int = 0
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems

    def add(self, message: str) -> None:
        self.problems.append(message)


def _normalise(text: str) -> str:
    return " ".join(text.replace("\u2026", "").split()).strip().lower()


def _numbers_match(left: str, right: str) -> bool:
    try:
        return Decimal(left.replace(",", "")) == Decimal(right.replace(",", ""))
    except (InvalidOperation, AttributeError):
        return False


def _values_match(reported: str, literal: str) -> bool:
    """True when the cell text states the literal; numbers compare by value."""
    if _normalise(reported) == _normalise(literal):
        return True
    return _numbers_match(reported, literal)


def _pdf_page_words(pdf: Any, page_number: int) -> list[dict[str, Any]]:
    """Words of a page in PDF coordinates (origin bottom-left). Used by tests/diagnostics."""
    page = pdf.pages[page_number - 1]
    height = float(page.height)
    words = []
    for word in page.extract_words(use_text_flow=True):
        words.append(
            {
                "text": word["text"],
                "x0": float(word["x0"]),
                "x1": float(word["x1"]),
                "y0": height - float(word["bottom"]),
                "y1": height - float(word["top"]),
            }
        )
    return words


def _without_watermark(page: Any) -> Any:
    """Drop the rotated SYNTHETIC watermark glyphs before reading a cell.

    The watermark is drawn at 32 degrees, so its glyph bounding boxes are large and
    skewed; they are not table content. Axis-aligned glyphs (the printed text) stay.
    """

    def keep(obj: dict[str, Any]) -> bool:
        if obj.get("object_type") != "char":
            return True
        matrix = obj.get("matrix") or (1, 0, 0, 1, 0, 0)
        return abs(matrix[1]) < 1e-6 and abs(matrix[2]) < 1e-6

    return page.filter(keep)


def _check_pdf_anchor(pdf: Any, anchor: dict[str, Any], report: Report) -> None:
    location = anchor["location"]
    page_number = int(location["page"])
    x0, y0, x1, y1 = (float(part) for part in location["bbox"])
    page = _without_watermark(pdf.pages[page_number - 1])
    height = float(page.height)
    # Crop to the cell so only characters printed inside it are read; pdfplumber clips
    # characters by their own bounding box, so a neighbouring cell cannot leak in.
    crop = page.crop((x0, height - y1, x1, height - y0))
    text = " ".join((crop.extract_text() or "").split())
    if not _values_match(text, anchor["literal"]):
        report.add(
            f"{anchor['doc_id']} {anchor['entity_key']}/{anchor['attribute']} "
            f"page {page_number} bbox {location['bbox']}: read {text!r}, "
            f"expected {anchor['literal']!r}"
        )


def _check_sheet_anchor(workbook: Any, anchor: dict[str, Any], report: Report) -> None:
    location = anchor["location"]
    sheet = location["sheet"]
    if sheet not in workbook.sheetnames:
        report.add(f"{anchor['doc_id']}: no sheet {sheet!r}")
        return
    value = workbook[sheet][location["cell"]].value
    reported = "" if value is None else str(value)
    literal = anchor["literal"]
    if anchor["empty_state"] is not None and reported == "":
        return
    if not _values_match(reported, literal):
        report.add(
            f"{anchor['doc_id']} {anchor['entity_key']}/{anchor['attribute']} "
            f"{sheet}!{location['cell']}: read {reported!r}, expected {literal!r}"
        )


def _check_kmz(
    root: Path, documents: list[dict[str, Any]], anchors: list[dict[str, Any]], report: Report
) -> None:
    for document in documents:
        if document["type"] != "KMZ":
            continue
        with zipfile.ZipFile(root / document["path"]) as archive:
            kml = ElementTree.fromstring(archive.read("doc.kml"))
        placemarks = {
            element.findtext(f"{KML_NS}name") or "": element.findtext(f"{KML_NS}description") or ""
            for element in kml.iter(f"{KML_NS}Placemark")
        }
        for anchor in anchors:
            if anchor["doc_id"] != document["id"]:
                continue
            name = anchor["location"]["cell"]
            if name not in placemarks:
                report.add(f"KMZ: no placemark {name!r}")
                continue
            if anchor["literal"] not in placemarks[name]:
                report.add(f"KMZ placemark {name!r} does not state {anchor['literal']!r}")


def _check_slides(
    root: Path, documents: list[dict[str, Any]], anchors: list[dict[str, Any]], report: Report
) -> None:
    for document in documents:
        if document["type"] != "SLIDES":
            continue
        presentation = Presentation(str(root / document["path"]))
        slides = list(presentation.slides)
        for anchor in anchors:
            if anchor["doc_id"] != document["id"]:
                continue
            index = int(anchor["location"]["sheet"].split("-")[1]) - 1
            if index >= len(slides):
                report.add(f"SLIDES: missing slide {index + 1}")
                continue
            slide = slides[index]
            titles = [shape.text for shape in slide.shapes if shape.has_text_frame]
            title = slide.shapes.title.text if slide.shapes.title is not None else ""
            if anchor["empty_state"] is not None:
                body = " ".join(text for text in titles if text != title).strip()
                if body:
                    report.add(f"SLIDES slide {index + 1} should be empty, states {body!r}")
            elif not _values_match(title, anchor["literal"]):
                report.add(
                    f"SLIDES slide {index + 1}: title {title!r}, expected {anchor['literal']!r}"
                )


def verify_package(root: Path | str, manifest: dict[str, Any] | None = None) -> Report:
    root = Path(root)
    if manifest is None:
        manifest = json.loads((root / "manifest.json").read_text(encoding="utf-8"))
    report = Report()
    try:
        validate(manifest)
    except Exception as error:  # jsonschema.ValidationError, without importing it here
        report.add(f"manifest does not match the schema: {error}")
        return report

    by_document: dict[str, list[dict[str, Any]]] = {}
    for anchor in manifest["anchors"]:
        by_document.setdefault(anchor["doc_id"], []).append(anchor)

    for document in manifest["documents"]:
        path = root / document["path"]
        if not path.is_file():
            report.add(f"missing document {document['path']}")
            continue
        if document["type"] in {
            "REPORT",
            "SCHEDULE_A",
            "SCHEDULE_B",
            "SCHEDULE_C",
            "SCHEDULE_D",
            "TCS_SCHEDULE",
            "DRAWING",
        }:
            with pdfplumber.open(path) as pdf:
                page_count = len(pdf.pages)
                if document["pages"] != page_count:
                    report.add(
                        f"{document['id']}: manifest says {document['pages']} pages, "
                        f"file has {page_count}"
                    )
                for anchor in by_document.get(document["id"], []):
                    report.checked += 1
                    _check_pdf_anchor(pdf, anchor, report)
        elif document["type"] in {"COST_WORKBOOK", "CURVE_WORKBOOK"}:
            workbook = load_workbook(path, data_only=False)
            for anchor in by_document.get(document["id"], []):
                report.checked += 1
                _check_sheet_anchor(workbook, anchor, report)
        else:
            report.checked += len(by_document.get(document["id"], []))

    _check_kmz(root, manifest["documents"], manifest["anchors"], report)
    _check_slides(root, manifest["documents"], manifest["anchors"], report)
    return report
