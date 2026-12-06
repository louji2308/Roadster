from openpyxl import Workbook
from reportlab.pdfgen import canvas
from roadster.render.evidence import render_pdf_crop, workbook_neighbourhood


def test_crop_produces_png_bytes(tmp_path):
    path = tmp_path / "synthetic.pdf"
    writer = canvas.Canvas(str(path), pagesize=(300, 300))
    writer.drawString(50, 250, "SYNTHETIC")
    writer.save()

    data = render_pdf_crop(path, page_number=1, bbox=(40, 30, 150, 65))

    assert data.startswith(b"\x89PNG\r\n\x1a\n")


def test_workbook_neighbourhood_includes_nearby_cells(tmp_path):
    path = tmp_path / "synthetic.xlsx"
    book = Workbook()
    book.active["A1"] = "first"
    book.active["B1"] = "second"
    book.save(path)

    cells = workbook_neighbourhood(path, "Sheet", "A1", radius=1)

    assert cells["A1"] == "first"
    assert cells["B1"] == "second"
