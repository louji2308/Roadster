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


def test_blank_page_is_unreadable_not_guessed(tmp_path):
    path = tmp_path / "blank.pdf"
    writer = canvas.Canvas(str(path))
    writer.showPage()
    writer.save()

    assert extract_pdf(path).pages[0].kind == "unreadable"
