from zipfile import ZipFile

import pytest
from pptx import Presentation
from roadster.extract.kmz import extract_placemarks
from roadster.extract.slides import extract_slide_text


def test_kmz_extracts_local_placemark_coordinates(tmp_path):
    path = tmp_path / "synthetic.kmz"
    with ZipFile(path, "w") as archive:
        archive.writestr(
            "doc.kml",
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            "<Placemark><name>Synthetic</name><Point><coordinates>"
            "77.1,28.1,0</coordinates></Point></Placemark></Document></kml>",
        )

    placemark = extract_placemarks(path)[0]
    assert placemark.name == "Synthetic"
    assert placemark.coordinates == "77.1,28.1,0"


def test_slide_text_has_slide_number(tmp_path):
    path = tmp_path / "synthetic.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "Synthetic title"
    presentation.save(path)

    assert (1, "Synthetic title") in extract_slide_text(path)


def test_kmz_rejects_utf16_document_type_declaration(tmp_path):
    path = tmp_path / "unsafe.kmz"
    xml = '<?xml version="1.0"?><!DOCTYPE kml [<!ENTITY a "x">]><kml>&a;</kml>'
    with ZipFile(path, "w") as archive:
        archive.writestr("doc.kml", xml.encode("utf-16"))

    with pytest.raises(ValueError):
        extract_placemarks(path)
