import subprocess

from openpyxl import Workbook
from reportlab.pdfgen import canvas
from tools.recon import inventory


def test_recon_reports_structure_not_document_text(tmp_path):
    pdf = tmp_path / "document.pdf"
    writer = canvas.Canvas(str(pdf))
    writer.drawString(30, 700, "SECRET SYNTHETIC CONTENT")
    writer.save()
    workbook = tmp_path / "workbook.xlsx"
    book = Workbook()
    book.active.title = "SECRET SHEET"
    book.active["A1"] = "=1+1"
    book.save(workbook)

    summary = inventory([pdf, workbook])

    assert summary["pdf_pages"] == 1
    assert summary["text_pages"] == 1
    assert summary["sheets"] == 1
    assert summary["formulas"] == 1
    assert "SECRET" not in str(summary)


def test_recon_timeout_counts_unreadable_not_exception(tmp_path, monkeypatch):
    path = tmp_path / "synthetic.pdf"
    writer = canvas.Canvas(str(path))
    writer.drawString(30, 700, "SYNTHETIC")
    writer.save()

    def timed_out(*args, **kwargs):
        raise subprocess.TimeoutExpired(cmd="worker", timeout=1)

    monkeypatch.setattr(subprocess, "run", timed_out)
    assert inventory([path])["unreadable"] == 1
