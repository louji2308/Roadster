from reportlab.pdfgen import canvas
from roadster.extract.cache import PdfReadCache
from roadster.extract.pdf import extract_pdf


def test_cache_is_keyed_by_file_content_not_filename(tmp_path):
    original = tmp_path / "a.pdf"
    writer = canvas.Canvas(str(original))
    writer.drawString(30, 700, "SYNTHETIC")
    writer.save()
    duplicate = tmp_path / "b.pdf"
    duplicate.write_bytes(original.read_bytes())
    calls = []

    def reader(path):
        calls.append(path)
        return extract_pdf(path)

    cache = PdfReadCache(reader=reader)
    assert cache.read(original) == cache.read(duplicate)
    assert len(calls) == 1


def test_second_read_is_explicit_and_not_cached(tmp_path):
    path = tmp_path / "a.pdf"
    writer = canvas.Canvas(str(path))
    writer.drawString(30, 700, "SYNTHETIC")
    writer.save()
    calls = []

    def second(path):
        calls.append(path)
        return extract_pdf(path)

    cache = PdfReadCache(second_reader=second)
    primary, alternative = cache.read_with_second(path)
    assert primary == alternative
    assert len(calls) == 1
