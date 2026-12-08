"""Workbook renderers (cost and curve) using openpyxl.

Numbers are written as ``Decimal``; no float is computed here. Properties are pinned so
the same seed produces the same bytes.
"""

from __future__ import annotations

import io
from datetime import UTC, datetime
from decimal import Decimal

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

from roadster.synth import defects as D
from roadster.synth.anchors import Anchor, AnchorSpec, make_sheet_anchor
from roadster.synth.model import ProjectTruth
from roadster.synth.ooxml import normalise

REVISION = "R3"
FIXED_TIME = datetime(2026, 1, 1, tzinfo=UTC)

THIN = Side(style="thin", color="000000")
BOX = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
HEAD_FILL = PatternFill("solid", fgColor="DCEEFF")

BOQ_HEADERS = [
    "Sl.",
    "Item code",
    "Description",
    "Unit",
    "Length (m)",
    "Width (m)",
    "Quantity",
    "Rate (Rs.)",
    "Amount (Rs.)",
    "Remark",
]


def _prepare(ws: Worksheet, headers: list[str], widths: list[float]) -> None:
    for index, (header, width) in enumerate(zip(headers, widths, strict=True), start=1):
        cell = ws.cell(row=1, column=index, value=header)
        cell.font = Font(bold=True, size=10)
        cell.fill = HEAD_FILL
        cell.border = BOX
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        ws.column_dimensions[get_column_letter(index)].width = width
    ws.freeze_panes = "A2"


def _style_row(ws: Worksheet, row: int, columns: int, number_columns: tuple[int, ...]) -> None:
    for column in range(1, columns + 1):
        cell = ws.cell(row=row, column=column)
        cell.border = BOX
        cell.font = Font(size=9, bold=cell.value in {"SUB-TOTAL", "CARRIED-FWD"})
        if column in number_columns and isinstance(cell.value, Decimal):
            cell.number_format = "#,##0.00"


def _properties(wb: Workbook) -> None:
    props = wb.properties
    props.creator = "roadster-synth"
    props.lastModifiedBy = "roadster-synth"
    props.title = "Generated synthetic fixture"
    props.created = FIXED_TIME
    props.modified = FIXED_TIME
    props.revision = "1"


def _save(wb: Workbook) -> bytes:
    _properties(wb)
    buffer = io.BytesIO()
    wb.save(buffer)
    return normalise(buffer.getvalue())


def _boq_rows(truth: ProjectTruth) -> list[tuple[list[object], str, dict[int, AnchorSpec]]]:
    """Rows of the cost sheet, each with its key and the anchors it must carry."""
    rows: list[tuple[list[object], str, dict[int, AnchorSpec]]] = []
    seen: dict[str, int] = {}
    for index, line in enumerate(truth.boq_lines, start=1):
        occurrence = seen.get(line.key, 0) + 1
        seen[line.key] = occurrence
        key = line.key if line.key in {"SUB-TOTAL", "CARRIED-FWD"} else f"{line.key}#{occurrence}"
        anchors: dict[int, AnchorSpec] = {
            2: AnchorSpec("BOQ", key, "boq_item_code", line.key),
            4: AnchorSpec("BOQ", key, "boq_unit", line.unit),
            7: AnchorSpec(
                "BOQ",
                key,
                "boq_quantity",
                f"{line.quantity:.2f}",
                value_decimal=line.quantity,
                unit=line.unit,
            ),
            9: AnchorSpec(
                "BOQ",
                key,
                "boq_amount",
                f"{line.amount:.2f}",
                value_decimal=line.amount,
                unit="INR",
            ),
        }
        if line.rate != 0:
            anchors[8] = AnchorSpec(
                "BOQ",
                key,
                "boq_rate",
                f"{line.rate:.2f}",
                value_decimal=line.rate,
                unit="INR",
            )
        if line.length_m is not None:
            anchors[5] = AnchorSpec(
                "BOQ",
                key,
                "boq_length",
                f"{line.length_m:.2f}",
                value_decimal=line.length_m,
                unit="m",
            )
        if line.width_m is not None:
            anchors[6] = AnchorSpec(
                "BOQ",
                key,
                "boq_width",
                f"{line.width_m:.2f}",
                value_decimal=line.width_m,
                unit="m",
            )
        rows.append(
            (
                [
                    index,
                    line.key,
                    line.description,
                    line.unit,
                    line.length_m,
                    line.width_m,
                    line.quantity,
                    line.rate,
                    line.amount,
                    "",
                ],
                key,
                anchors,
            )
        )
    return rows


def build_cost_workbook(truth: ProjectTruth) -> tuple[bytes, list[Anchor]]:
    wb = Workbook()
    ws = wb.active
    ws.title = "Items"
    _prepare(ws, BOQ_HEADERS, [6, 14, 40, 8, 11, 10, 12, 12, 16, 18])

    anchors: list[Anchor] = []
    rows = _boq_rows(truth)
    for index, (cells, _key, specs) in enumerate(rows, start=2):
        for column, value in enumerate(cells, start=1):
            ws.cell(row=index, column=column, value=value)
        _style_row(ws, index, len(BOQ_HEADERS), (7, 8, 9))
        for column, spec in specs.items():
            anchors.append(
                make_sheet_anchor(
                    spec, D.BOQ, REVISION, ws.title, f"{get_column_letter(column)}{index}"
                )
            )

    # A derived row whose rate cache is broken (D17).
    error_item = truth.plan.boq_error_item
    derived_row = len(rows) + 2
    derived = [
        "-",
        error_item,
        "Drainage items, derived from earlier schedule",
        "LS",
        None,
        None,
        Decimal("1.00"),
        "#REF!",
        "#REF!",
        "Recalculation failed",
    ]
    for column, value in enumerate(derived, start=1):
        ws.cell(row=derived_row, column=column, value=value)
    _style_row(ws, derived_row, len(BOQ_HEADERS), (7, 8, 9))
    anchors.extend(
        [
            make_sheet_anchor(
                AnchorSpec("BOQ", error_item, "boq_rate", "#REF!"),
                D.BOQ,
                REVISION,
                ws.title,
                f"H{derived_row}",
            ),
            make_sheet_anchor(
                AnchorSpec("BOQ", error_item, "boq_amount", "#REF!"),
                D.BOQ,
                REVISION,
                ws.title,
                f"I{derived_row}",
            ),
        ]
    )

    summary = wb.create_sheet("Summary")
    summary["A1"] = "Summary of cost"
    summary["A1"].font = Font(bold=True, size=11)
    summary["A3"] = "Sub total (Rs.)"
    summary["B3"] = Decimal("77363400.00")
    summary["B3"].number_format = "#,##0.00"
    summary["A4"] = "Rounding applied at this stage"
    summary["B4"] = "Clause 1.3, two decimal places, half up"
    summary["A6"] = "Note"
    summary["A6"].font = Font(bold=True)
    summary["A7"] = "Rates are indicative fixture values; no rate is sourced from any project."
    summary.column_dimensions["A"].width = 34
    summary.column_dimensions["B"].width = 44
    return _save(wb), anchors


def build_curve_workbook(truth: ProjectTruth) -> tuple[bytes, list[Anchor]]:
    wb = Workbook()
    ws = wb.active
    ws.title = "Curves"
    headers = ["Sl.", "Curve", "Station (m)", "Radius (m)", "Superelevation"]
    _prepare(ws, headers, [6, 12, 16, 14, 18])

    anchors: list[Anchor] = []
    for index, point in enumerate(truth.curve_points, start=2):
        values: list[object] = [
            index - 1,
            point.key,
            point.station_m,
            point.radius_m,
            point.superelevation,
        ]
        for column, value in enumerate(values, start=1):
            ws.cell(row=index, column=column, value=value)
        _style_row(ws, index, len(headers), (3, 4))
        anchors.append(
            make_sheet_anchor(
                AnchorSpec(
                    "CURVE",
                    point.key,
                    "curve_station",
                    f"{point.station_m:.2f}",
                    value_decimal=point.station_m,
                    unit="m",
                    chainage_m=point.station_m,
                ),
                D.CURVE,
                REVISION,
                ws.title,
                f"C{index}",
            )
        )

    first_total = len(truth.curve_points) + 3
    ws.cell(row=first_total, column=2, value="Total curve length (m)")
    ws.cell(row=first_total, column=3, value=Decimal("12000.004"))
    ws.cell(row=first_total, column=3).number_format = "#,##0.000"
    ws.cell(row=first_total + 1, column=2, value="Design length from chainage limits (m)")
    ws.cell(row=first_total + 1, column=3, value=Decimal("12000.000"))
    ws.cell(row=first_total + 1, column=3).number_format = "#,##0.000"
    ws.cell(row=first_total + 3, column=2, value="Station equation")
    ws.cell(row=first_total + 3, column=3, value="Ex. 2+000 = Dsg. 2+050")
    anchors.extend(
        [
            make_sheet_anchor(
                AnchorSpec(
                    "CURVE",
                    "TOTAL",
                    "curve_length_m",
                    "12000.004",
                    value_decimal=Decimal("12000.004"),
                    unit="m",
                ),
                D.CURVE,
                REVISION,
                ws.title,
                f"C{first_total}",
            ),
            make_sheet_anchor(
                AnchorSpec(
                    "CURVE",
                    "TOTAL",
                    "design_length_m",
                    "12000.000",
                    value_decimal=Decimal("12000.000"),
                    unit="m",
                ),
                D.CURVE,
                REVISION,
                ws.title,
                f"C{first_total + 1}",
            ),
            make_sheet_anchor(
                AnchorSpec(
                    "CURVE",
                    "TOTAL",
                    "alignment_text",
                    "Ex. 2+000 = Dsg. 2+050",
                ),
                D.CURVE,
                REVISION,
                ws.title,
                f"C{first_total + 3}",
            ),
        ]
    )
    return _save(wb), anchors


def build_workbooks(truth: ProjectTruth) -> list[tuple[str, bytes, list[Anchor]]]:
    """Return ``(relative_path, bytes, anchors)`` for every workbook."""
    cost, cost_anchors = build_cost_workbook(truth)
    curve, curve_anchors = build_curve_workbook(truth)
    return [
        ("workbooks/cost_workbook.xlsx", cost, cost_anchors),
        ("workbooks/curve_workbook.xlsx", curve, curve_anchors),
    ]
