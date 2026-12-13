from decimal import Decimal

from contracts.models import DocType
from openpyxl import Workbook
from roadster.engines.workbook.claims import claims_from_workbook
from roadster.extract.workbook import WorkbookCell, extract_workbook
from roadster.pipeline.extract import PackageDocument, extract_document


def test_workbook_preserves_formula_and_cell_addresses(tmp_path):
    path = tmp_path / "synthetic.xlsx"
    book = Workbook()
    book.active.title = "Synthetic"
    book.active["A1"] = 4
    book.active["A2"] = "=A1*2"
    book.active["A3"] = "#DIV/0!"
    book.save(path)

    result = extract_workbook(path)
    cells = {cell.cell: cell for cell in result}

    assert cells["A1"].value == 4
    assert cells["A2"].formula == "=A1*2"
    assert cells["A2"].cached_value is None
    assert cells["A3"].is_error
    assert all(cell.sheet == "Synthetic" for cell in result)


def test_cached_value_and_cached_error_become_claims():
    cells = [
        WorkbookCell("COST", "D4", None, "=SUM(D2:D3)", 250, False),
        WorkbookCell("COST", "E4", None, "=1/0", "#DIV/0!", False),
        WorkbookCell("COST", "D2", 100, None, None, False),
    ]

    claims = claims_from_workbook("doc-1", "1", cells)
    by_cell: dict[str, list[str]] = {}
    for claim in claims:
        by_cell.setdefault(claim.entity_key, []).append(claim.attribute)

    assert by_cell["COST!D4"] == ["formula", "cached"]
    assert by_cell["COST!E4"] == ["formula", "error"]
    assert by_cell["COST!D2"] == ["value"]
    cached = next(claim for claim in claims if claim.attribute == "cached")
    assert cached.value_decimal == Decimal("250")


def test_the_extraction_path_produces_workbook_cell_claims(tmp_path):
    path = tmp_path / "cost.xlsx"
    book = Workbook()
    book.active.title = "COST"
    book.active.append(["Sl. No.", "Description", "Amount"])
    book.active.append(["1", "Earthworks", 100])
    book.save(path)
    document = PackageDocument(
        id="doc-1",
        type=DocType.COST_WORKBOOK,
        revision="1",
        path=path,
        relative="cost.xlsx",
        format="xlsx",
        sha256="0" * 64,
        status="OK",
    )

    claims, status, _ = extract_document(document)

    assert status == "OK"
    assert [claim.attribute for claim in claims if claim.entity_type == "workbook_cell"]


def test_a_merged_header_cell_fills_every_column_it_covers(tmp_path) -> None:  # type: ignore[no-untyped-def]
    from openpyxl import Workbook
    from roadster.extract.workbook import extract_workbook

    book = Workbook()
    sheet = book.active
    sheet.title = "Schedule"
    sheet["A1"] = "Structure"
    sheet["B1"] = "Chainage"
    sheet.merge_cells("B1:C1")
    sheet["B2"] = "Km"
    sheet["C2"] = "Ref"
    sheet["A3"] = "BR-01"
    sheet["B3"] = "12+480"
    path = tmp_path / "schedule.xlsx"
    book.save(path)

    cells = {(item.sheet, item.cell): item.value for item in extract_workbook(path)}
    assert cells[("Schedule", "B1")] == "Chainage"
    assert cells[("Schedule", "C1")] == "Chainage"
    assert cells[("Schedule", "B3")] == "12+480"
    assert ("Schedule", "C3") not in cells
