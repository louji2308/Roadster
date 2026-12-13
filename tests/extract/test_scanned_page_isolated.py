"""P11-08: a scanned page built in code is read by both OCR engines through the isolated reader."""

from __future__ import annotations

import importlib.util
import shutil
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import pytest
from contracts.models import DocType
from PIL import Image, ImageDraw, ImageFont
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas
from roadster.extract import ocr
from roadster.extract.pages import PageReader
from roadster.pagemap.store import PageStore
from roadster.pipeline.extract import PackageDocument, extract_package

FONT = Path("C:/Windows/Fonts/arial.ttf")

pytestmark = pytest.mark.skipif(
    not (
        importlib.util.find_spec("paddleocr")
        and (shutil.which("tesseract") or Path(ocr._tesseract_cmd()).is_file())
        and FONT.is_file()
    ),
    reason="needs Tesseract, PaddleOCR and a system font",
)


def test_both_engines_read_a_scanned_page_through_the_child_process(tmp_path: Path) -> None:
    image = Image.new("RGB", (1700, 400), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.truetype(str(FONT), 56)
    draw.text((40, 60), "Chainage limits 0+000 to 5+000", fill="black", font=font)
    draw.text((40, 200), "Project length (km) 4.999", fill="black", font=font)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    buffer.seek(0)
    path = tmp_path / "scan.pdf"
    page = canvas.Canvas(str(path), pagesize=(612, 200))
    page.drawImage(ImageReader(buffer), 0, 0, width=612, height=200)
    page.save()
    document = PackageDocument(
        id="d", type=DocType.REPORT, revision="1", path=path, relative="scan.pdf",
        format="pdf", sha256=sha256(path.read_bytes()).hexdigest(), status="OK",
    )
    reader = PageReader(PageStore(tmp_path / "store"))

    statuses, claims, _records = extract_package([document], [], reader=reader)

    assert statuses == {"d": "OK"} and reader.failures == []
    engines = {claim.anchor.extractor for claim in claims if claim.attribute == "length_km"}
    assert engines == {ocr.PRIMARY_ENGINE, ocr.SECOND_ENGINE}
