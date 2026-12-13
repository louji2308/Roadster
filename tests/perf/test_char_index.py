"""P11-05: characters inside a box are found by index; table text equals pdfplumber's own."""

from __future__ import annotations

import json
import random
from dataclasses import asdict
from pathlib import Path

import pdfplumber
from reportlab.pdfgen import canvas
from roadster.extract.isolation import PAGE_KEYS, page_from_payload, stored_page
from roadster.extract.pdf import CharIndex, extract_pdf, page_to_dict, table_text


def _chars(count: int, rng: random.Random) -> list[dict]:
    chars = []
    for _ in range(count):
        x0 = rng.uniform(0, 280)
        top = rng.uniform(0, 280)
        chars.append({"x0": x0, "x1": x0 + rng.uniform(1, 9), "top": top, "bottom": top + rng.uniform(2, 11)})
    return chars


def _brute(chars: list[dict], bbox: tuple[float, float, float, float]) -> list[int]:
    x0, top, x1, bottom = bbox
    out = []
    for index, char in enumerate(chars):
        v_mid = (char["top"] + char["bottom"]) / 2
        h_mid = (char["x0"] + char["x1"]) / 2
        if h_mid >= x0 and h_mid < x1 and v_mid >= top and v_mid < bottom:
            out.append(index)
    return out


def test_inside_equals_a_scan_of_every_character() -> None:
    rng = random.Random(7)
    chars = _chars(600, rng)
    index = CharIndex(chars)
    for _ in range(400):
        a, b = sorted(rng.uniform(-10, 300) for _ in range(2))
        c, d = sorted(rng.uniform(-10, 300) for _ in range(2))
        box = (a, c, b, d)
        band = index.inside(box)
        assert band == _brute(chars, box)
        # a cell is searched inside its row's characters
        row = index.inside((a, c, b, d))
        inner = (a + (b - a) / 4, c, b - (b - a) / 4, d)
        assert index.inside(inner, row) == _brute(chars, inner)


def test_a_box_edge_on_a_character_middle_follows_the_half_open_rule() -> None:
    chars = [{"x0": 10.0, "x1": 20.0, "top": 10.0, "bottom": 20.0}]  # middle (15, 15)
    index = CharIndex(chars)
    assert index.inside((15.0, 15.0, 30.0, 30.0)) == [0]  # >= the low edge
    assert index.inside((0.0, 0.0, 15.0, 30.0)) == []  # < the high edge
    assert index.inside((0.0, 0.0, 30.0, 15.0)) == []


def _ruled_table_pdf(path: Path, rows: int, columns: int) -> None:
    writer = canvas.Canvas(str(path), pagesize=(600, 800))
    left, top, width, height = 30, 780, 60, 14
    for r in range(rows + 1):
        writer.line(left, top - r * height, left + columns * width, top - r * height)
    for c in range(columns + 1):
        writer.line(left + c * width, top, left + c * width, top - rows * height)
    for r in range(rows):
        for c in range(columns):
            if (r + c) % 5 != 4:  # some cells stay empty
                writer.drawString(left + c * width + 3, top - r * height - 11, f"R{r}C{c} {r * c}")
    writer.showPage()
    writer.save()


def test_table_text_equals_pdfplumber_extract(tmp_path: Path) -> None:
    path = tmp_path / "ruled.pdf"
    _ruled_table_pdf(path, rows=40, columns=8)
    with pdfplumber.open(path) as pdf:
        page = pdf.pages[0]
        tables = page.find_tables()
        assert tables
        index = CharIndex(page.chars)
        for table in tables:
            assert table_text(table.rows, index) == table.extract()


def test_a_page_read_gives_the_same_cells_as_the_plain_extract(tmp_path: Path) -> None:
    path = tmp_path / "ruled.pdf"
    _ruled_table_pdf(path, rows=12, columns=4)
    cells = extract_pdf(path).pages[0].tables[0].cells
    assert len(cells) == 48
    assert cells[0].text == "R0C0 0" and (cells[0].row, cells[0].column) == (0, 0)


def test_page_to_dict_equals_asdict(tmp_path: Path) -> None:
    path = tmp_path / "ruled.pdf"
    _ruled_table_pdf(path, rows=6, columns=3)
    page = extract_pdf(path).pages[0]
    # asdict keeps tuples where page_to_dict builds lists; what is stored is their JSON, which is equal
    assert json.dumps(page_to_dict(page), sort_keys=True) == json.dumps(asdict(page), sort_keys=True)


def test_stored_page_round_trips_to_the_same_page(tmp_path: Path) -> None:
    path = tmp_path / "ruled.pdf"
    _ruled_table_pdf(path, rows=6, columns=3)
    page = extract_pdf(path).pages[0]
    stored = stored_page(page_to_dict(page))
    assert set(stored) == set(PAGE_KEYS)
    assert page_from_payload(stored) == page_from_payload(asdict(page))
