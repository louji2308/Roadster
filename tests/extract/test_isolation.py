import os
import subprocess
import sys
from zipfile import ZipFile

from openpyxl import Workbook
from pptx import Presentation
from reportlab.pdfgen import canvas
from roadster.extract.isolation import extract_document_isolated, extract_pdf_isolated


def test_socket_guard_blocks_socket_creation():
    code = (
        "from roadster.extract.worker import install_socket_guard; "
        "install_socket_guard(); import socket; socket.socket()"
    )
    result = subprocess.run(
        [sys.executable, "-c", code], capture_output=True, text=True, check=False
    )
    assert result.returncode != 0
    assert "network disabled" in result.stderr


def test_isolated_pdf_extraction_reads_synthetic_document(tmp_path):
    path = tmp_path / "synthetic.pdf"
    writer = canvas.Canvas(str(path))
    writer.drawString(72, 720, "SYNTHETIC")
    writer.save()

    result = extract_pdf_isolated(path)

    assert result.pages[0].words[0].text == "SYNTHETIC"
    assert result.coverage.checked == 1


def test_timeout_is_unreadable_coverage(tmp_path, monkeypatch):
    def timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="worker", timeout=1)

    monkeypatch.setattr(subprocess, "run", timeout)
    result = extract_pdf_isolated(tmp_path / "synthetic.pdf")

    assert result.error == "UNREADABLE"
    assert result.coverage.unassessed == 1


def test_worker_environment_strips_proxies(monkeypatch):
    from roadster.extract.isolation import worker_environment

    monkeypatch.setenv("HTTPS_PROXY", "http://example.invalid")
    monkeypatch.setenv("http_proxy", "http://example.invalid")
    env = worker_environment()
    assert "HTTPS_PROXY" not in env
    assert "http_proxy" not in env
    assert env.get("PATH") == os.environ.get("PATH")


def test_other_supported_formats_are_parsed_in_guarded_children(tmp_path):
    workbook_path = tmp_path / "book.xlsx"
    book = Workbook()
    book.active["A1"] = "SYNTHETIC"
    book.save(workbook_path)
    kmz_path = tmp_path / "shapes.kmz"
    with ZipFile(kmz_path, "w") as archive:
        archive.writestr(
            "doc.kml",
            '<kml xmlns="http://www.opengis.net/kml/2.2">'
            "<Placemark><name>SYNTHETIC</name><Point>"
            "<coordinates>77,28</coordinates></Point></Placemark></kml>",
        )
    pptx_path = tmp_path / "slides.pptx"
    presentation = Presentation()
    slide = presentation.slides.add_slide(presentation.slide_layouts[1])
    slide.shapes.title.text = "SYNTHETIC"
    presentation.save(pptx_path)

    workbook = extract_document_isolated(workbook_path)
    kmz = extract_document_isolated(kmz_path)
    slides = extract_document_isolated(pptx_path)

    assert workbook.error is None and workbook.items[0]["value"] == "SYNTHETIC"
    assert kmz.error is None and kmz.items[0]["coordinates"] == "77,28"
    assert slides.error is None and slides.items[0]["text"] == "SYNTHETIC"


def test_unsupported_format_explicitly_abstains(tmp_path):
    result = extract_document_isolated(tmp_path / "unknown.txt")
    assert result.error == "UNREADABLE"
    assert result.items == ()
