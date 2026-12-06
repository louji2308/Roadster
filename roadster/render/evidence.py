"""Local PDF crops and workbook neighbourhoods for officer review."""

from io import BytesIO
from pathlib import Path
from typing import Any

import pypdfium2
from openpyxl import load_workbook
from openpyxl.utils.cell import get_column_letter, range_boundaries
from PIL import ImageDraw


def render_pdf_crop(
    path: Path,
    page_number: int,
    bbox: tuple[float, float, float, float],
    scale: float = 2,
) -> bytes:
    if page_number < 1 or scale <= 0:
        raise ValueError("invalid page number or scale")
    document = pypdfium2.PdfDocument(path)
    try:
        page = document[page_number - 1]
        try:
            image = page.render(scale=scale).to_pil()
            x0, y0, x1, y1 = bbox
            if not (0 <= x0 < x1 <= image.width / scale and 0 <= y0 < y1 <= image.height / scale):
                raise ValueError("bounding box outside page")
            padding = 5
            crop = image.crop(
                (
                    max(0, int(x0 * scale) - padding),
                    max(0, int(y0 * scale) - padding),
                    min(image.width, int(x1 * scale) + padding),
                    min(image.height, int(y1 * scale) + padding),
                )
            )
            draw = ImageDraw.Draw(crop)
            draw.rectangle(
                (padding, padding, crop.width - padding - 1, crop.height - padding - 1),
                outline="red",
            )
            output = BytesIO()
            crop.save(output, format="PNG")
            return output.getvalue()
        finally:
            page.close()
    finally:
        document.close()


def workbook_neighbourhood(path: Path, sheet: str, cell: str, radius: int = 1) -> dict[str, Any]:
    if radius < 0 or radius > 100:
        raise ValueError("invalid radius")
    col, row, end_col, end_row = range_boundaries(cell)
    if col != end_col or row != end_row:
        raise ValueError("expected a single cell")
    book = load_workbook(path, read_only=True, data_only=False, keep_links=False)
    try:
        worksheet = book[sheet]
        result = {}
        for row_index in range(max(1, row - radius), row + radius + 1):
            for col_index in range(max(1, col - radius), col + radius + 1):
                address = f"{get_column_letter(col_index)}{row_index}"
                result[address] = worksheet[address].value
        return result
    finally:
        book.close()
