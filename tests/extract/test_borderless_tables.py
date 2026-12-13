"""A table drawn with no ruling is read as an inferred grid, only where the guard agrees (D-63).

Every page is built in code. Nothing here is a product result.
"""

from __future__ import annotations

from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from roadster.extract.pdf import accept_grid, read_pages

HEADER = ["Structure Code", "Structure Type", "Chainage", "Span (m)"]
ROWS = [
    ["BR-01", "Bridge", "10+250", "30"],
    ["BR-02", "Bridge", "12+480", "45"],
    ["BR-03", "Bridge", "15+900", "60"],
    ["BR-04", "Bridge", "18+300", "25"],
]


def _borderless(path: Path, rows: list[list[str]] | None = None) -> None:
    pdf = canvas.Canvas(str(path), pagesize=A4)
    y = 780
    for row in [HEADER, *(rows or ROWS)]:
        for column, text in enumerate(row):
            pdf.drawString(72 + column * 110, y, text)
        y -= 18
    pdf.save()


def _tables(path: Path):
    return [table for page in read_pages(path, [1]).pages for table in page.tables]


def test_borderless_table_is_read_as_one_inferred_grid(tmp_path: Path) -> None:
    path = tmp_path / "borderless.pdf"
    _borderless(path)
    (table,) = _tables(path)
    assert table.inferred is True
    cells = {(cell.row, cell.column): cell.text for cell in table.cells}
    assert len(cells) == 20
    assert [cells[0, column] for column in range(4)] == HEADER
    assert [cells[3, column] for column in range(4)] == ROWS[2]


def test_empty_separator_rows_are_not_kept(tmp_path: Path) -> None:
    path = tmp_path / "borderless.pdf"
    _borderless(path)
    (table,) = _tables(path)
    assert {cell.row for cell in table.cells} == {0, 1, 2, 3, 4}
    assert all(cell.text.strip() for cell in table.cells)


def test_prose_page_gets_no_table(tmp_path: Path) -> None:
    path = tmp_path / "prose.pdf"
    pdf = canvas.Canvas(str(path), pagesize=A4)
    text = (
        "The consultant shall carry out the survey and investigation of the project road "
        "and submit the report to the authority within the period stated in the agreement."
    )
    for line in range(12):
        pdf.drawString(72, 780 - line * 16, text[line * 3 :] if line * 3 < len(text) else text)
    pdf.save()
    assert _tables(path) == []


def test_two_column_columns_of_prose_do_not_make_a_table(tmp_path: Path) -> None:
    path = tmp_path / "columns.pdf"
    pdf = canvas.Canvas(str(path), pagesize=A4)
    words = "the road shall be designed for the traffic and the axle loads stated in the schedule"
    for line in range(14):
        pdf.drawString(50, 780 - line * 14, words)
        pdf.drawString(320, 780 - line * 14, words)
    pdf.save()
    assert _tables(path) == []


def test_ruled_table_is_not_marked_inferred(tmp_path: Path) -> None:
    path = tmp_path / "ruled.pdf"
    table = Table([HEADER, *ROWS])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black)]))
    SimpleDocTemplate(str(path), pagesize=A4).build([table])
    (read,) = _tables(path)
    assert read.inferred is False
    assert len(read.cells) == 20


def test_guard_refuses_ragged_and_short_grids() -> None:
    assert accept_grid([["a", "b", "c"]] * 3)
    assert not accept_grid([["a", "b", "c"]] * 2)
    assert not accept_grid([["a", "b"]] * 5)
    assert not accept_grid([["a", "", ""], ["", "b", ""], ["", "", "c"], ["a", "b", "c"]])
    assert not accept_grid([["x" * 60, "y" * 60, "z" * 60]] * 4)


def test_claims_from_an_inferred_table_read_at_lower_confidence() -> None:
    from roadster.ledger.claims import Table as LedgerTable
    from roadster.ledger.claims import TableContext, table_to_claims
    from roadster.ledger.confidence import INFERRED_GRID, TEXT_WITHOUT_POSITION

    assert INFERRED_GRID < TEXT_WITHOUT_POSITION
    table = LedgerTable.from_rows([HEADER, *ROWS])
    context = TableContext(doc_id="d", revision="r", extractor="pdfplumber", confidence=INFERRED_GRID)
    batch = table_to_claims(table, context)
    assert batch.claims
    assert all(claim.anchor.confidence == INFERRED_GRID for claim in batch.claims)


def test_a_cell_edge_through_a_word_refuses_the_grid() -> None:
    from roadster.extract.pdf import _splits_a_word

    def char(x0: float, x1: float) -> dict[str, float]:
        return {"x0": x0, "x1": x1, "size": 10.0}

    boxes = [(0.0, 0.0, 50.0, 10.0), (50.0, 0.0, 100.0, 10.0)]
    touching = [char(40, 46), char(50.5, 56)]  # "Pave|ment": no space between the two cells
    spaced = [char(40, 46), char(60, 66)]  # a real column gap
    assert _splits_a_word(boxes, touching) is True
    assert _splits_a_word(boxes, spaced) is False
