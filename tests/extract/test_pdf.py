from io import BytesIO

from PIL import Image
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from roadster.extract.pdf import extract_pdf


def test_pdf_word_has_page_and_bounding_box(tmp_path):
    path = tmp_path / "synthetic.pdf"
    writer = canvas.Canvas(str(path))
    writer.drawString(72, 720, "SYNTHETIC")
    writer.save()

    result = extract_pdf(path)

    assert len(result.pages) == 1
    word = result.pages[0].words[0]
    assert word.text == "SYNTHETIC"
    assert word.page == 1
    assert len(word.bbox) == 4
    assert word.bbox[2] > word.bbox[0]
    assert result.pages[0].kind == "text"
    assert result.pages[0].characters[0].text == "S"
    assert result.pages[0].characters[0].page == 1


def test_blank_page_is_unreadable_not_guessed(tmp_path):
    path = tmp_path / "blank.pdf"
    writer = canvas.Canvas(str(path))
    writer.showPage()
    writer.save()

    assert extract_pdf(path).pages[0].kind == "unreadable"
    assert extract_pdf(path).coverage.unreadable_pages == [1]


def test_image_only_page_is_raster_and_unassessed(tmp_path):
    path = tmp_path / "raster.pdf"
    image = BytesIO()
    Image.new("RGB", (8, 8), "black").save(image, format="PNG")
    image.seek(0)
    writer = canvas.Canvas(str(path))
    writer.drawImage(ImageReader(image), 40, 40, width=50, height=50)
    writer.save()

    result = extract_pdf(path)
    assert result.pages[0].kind == "raster"
    assert result.coverage.unreadable_pages == [1]


def test_invalid_pdf_reports_unassessed_instead_of_raising(tmp_path):
    path = tmp_path / "invalid.pdf"
    path.write_bytes(b"not a pdf")

    result = extract_pdf(path)

    assert result.pages == ()
    assert result.coverage.unassessed == 1
    assert result.error == "UNREADABLE"


def test_ruled_table_cells_preserve_row_column_and_bbox(tmp_path):
    path = tmp_path / "table.pdf"
    writer = canvas.Canvas(str(path), pagesize=(300, 300))
    for x in (20, 120, 220):
        writer.line(x, 100, x, 200)
    for y in (100, 150, 200):
        writer.line(20, y, 220, y)
    for x, y, text in ((30, 175, "A"), (130, 175, "B"), (30, 125, "C"), (130, 125, "D")):
        writer.drawString(x, y, text)
    writer.save()

    table = extract_pdf(path).pages[0].tables[0]

    assert [(c.row, c.column, c.text) for c in table.cells] == [
        (0, 0, "A"),
        (0, 1, "B"),
        (1, 0, "C"),
        (1, 1, "D"),
    ]
    assert all(len(c.bbox) == 4 for c in table.cells)
    assert all(c.row_span == 1 and c.column_span == 1 for c in table.cells)


def test_ruled_table_recognizes_merged_cell_span(tmp_path):
    path = tmp_path / "merged.pdf"
    writer = canvas.Canvas(str(path), pagesize=(300, 300))
    for x in (20, 220):
        writer.line(x, 100, x, 200)
    writer.line(120, 100, 120, 150)
    for y in (100, 150, 200):
        writer.line(20, y, 220, y)
    writer.drawString(30, 175, "Merged")
    writer.drawString(30, 125, "Left")
    writer.drawString(130, 125, "Right")
    writer.save()

    cells = extract_pdf(path).pages[0].tables[0].cells

    assert cells[0].text == "Merged"
    assert cells[0].column_span == 2
