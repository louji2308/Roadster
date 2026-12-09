"""KMZ and PPTX are read, not skipped: inputs are built in code, never shipped as project data."""

from __future__ import annotations

import io
import zipfile
from pathlib import Path

from contracts.models import DocType
from roadster.pipeline.extract import extract_document
from roadster.pipeline.run import PackageDocument


def _kmz(path: Path) -> Path:
    kml = (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
        "<Placemark><name>BR-01</name><description>Bridge at 12+480</description>"
        "<Point><coordinates>72.5,23.1,0</coordinates></Point></Placemark>"
        "</Document></kml>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("doc.kml", kml)
    path.write_bytes(buffer.getvalue())
    return path


def _pptx(path: Path) -> Path:
    from pptx import Presentation

    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[5])
    slide.shapes.title.text = "NH-100 Project status"
    presentation.save(str(path))
    return path


def _document(path: Path, doc_type: DocType, fmt: str) -> PackageDocument:
    return PackageDocument(
        id="D-1",
        type=doc_type,
        revision="R1",
        path=path,
        relative=path.name,
        format=fmt,
        sha256="0" * 64,
        status="OK",
    )


def test_kmz_is_read_and_not_skipped(tmp_path: Path) -> None:
    document = _document(_kmz(tmp_path / "align.kmz"), DocType.KMZ, "kmz")
    claims, status, records = extract_document(document)
    assert status == "OK"
    assert claims
    assert all(record["reason"] != "NOT_TABULAR" for record in records)


def test_pptx_is_read_and_not_skipped(tmp_path: Path) -> None:
    document = _document(_pptx(tmp_path / "deck.pptx"), DocType.SLIDES, "pptx")
    claims, status, records = extract_document(document)
    assert status == "OK"
    assert claims
    assert all(record["reason"] != "NOT_TABULAR" for record in records)