"""P11-08: the child's reply is clean JSON even when a library prints, and OCR fields survive transport."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

from reportlab.pdfgen import canvas
from roadster.extract.isolation import page_from_payload, stored_page
from roadster.extract.pdf import Page, Word, page_to_dict

NOISY_WORKER = """
import os, sys
import roadster.extract.pdf as pdf
from roadster.extract import worker

real = pdf.read_pages
def noisy(path, numbers=None, *, stitch=True):
    print("ppocr DEBUG: Namespace(help='==SUPPRESS==')")      # a library printing
    os.write(1, b"native code writing to fd 1\\n")             # native output
    return real(path, numbers, stitch=stitch)
pdf.read_pages = noisy
raise SystemExit(worker.main())
"""


def test_output_from_a_library_does_not_reach_the_reply(tmp_path: Path) -> None:
    path = tmp_path / "doc.pdf"
    writer = canvas.Canvas(str(path))
    writer.drawString(72, 720, "HELLO")
    writer.save()
    request = json.dumps({"path": str(path), "kind": "pdf", "pages": [1], "stitch": False})

    process = subprocess.run(
        [sys.executable, "-c", NOISY_WORKER],
        input=request,
        capture_output=True,
        text=True,
        check=False,
    )

    assert process.returncode == 0
    reply = json.loads(process.stdout)  # nothing but the JSON reply
    assert reply["pages"][0]["words"][0]["text"] == "HELLO"
    assert "ppocr DEBUG" in process.stderr and "native code" in process.stderr


def _word(text: str) -> Word:
    return Word(text=text, page=1, bbox=(1.0, 2.0, 3.0, 4.0))


def test_the_ocr_fields_of_a_page_survive_transport_and_storage() -> None:
    page = Page(
        number=1,
        words=(_word("DR-12"),),
        kind="text",
        tables=(),
        characters=(_word("DR-12"),),
        ocr=True,
        ocr_engine="tesseract-ocr",
        second_words=(_word("DR-12"),),
        ocr_errors=("paddle-ocr failed: ImportError",),
    )

    rebuilt = page_from_payload(stored_page(page_to_dict(page)))

    assert rebuilt == page
    assert replace(rebuilt, ocr=False) != page
