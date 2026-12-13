"""Build the ablation package and the layout stress set in code (P10-10), run them, print counts.

Nothing here is sample content or a product result: every document is generated from the lists
below, and the report shows counts only. It exists to show that (a) switching a rule family off
removes exactly that family's candidates, and (b) which layouts the table reader reads fully,
partly or not at all. Outputs go to the folder given, which should be outside the repository.

Usage: uv run python tools/stress_set.py <output folder>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle
from roadster.extract.pdf import read_pages
from roadster.pipeline.cache import read_json
from roadster.pipeline.run import run_pipeline
from roadster.workspace.packages import sha256_of

HEADER = ["Structure Code", "Structure Type", "Chainage", "Span (m)"]
SCHEDULE_ROWS = [
    ["BR-01", "Bridge", "10+250", "30"],
    ["BR-02", "Bridge", "12+480", "45"],
    ["BR-03", "Bridge", "15+900", "60"],
    ["BR-04", "Bridge", "18+300", "25"],
]
# The report repeats the list with one span changed and BR-04 left out.
REPORT_ROWS = [
    ["BR-01", "Bridge", "10+250", "30"],
    ["BR-02", "Bridge", "12+480", "48"],
    ["BR-03", "Bridge", "15+900", "60"],
    ["BR-05", "Bridge", "21+000", "35"],
    ["BR-06", "Bridge", "23+500", "40"],
]


def _ruled_table(path: Path, rows: list[list[str]]) -> None:
    table = Table([HEADER, *rows])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black)]))
    SimpleDocTemplate(str(path), pagesize=A4).build([table])


def build_findings_package(root: Path) -> Path:
    package = root / "findings-package"
    package.mkdir(parents=True, exist_ok=True)
    documents = []
    for name, doc_type, rows in (
        ("schedule.pdf", "SCHEDULE_B", SCHEDULE_ROWS),
        ("report.pdf", "REPORT", REPORT_ROWS),
    ):
        _ruled_table(package / name, rows)
        documents.append(
            {
                "id": name.removesuffix(".pdf"),
                "path": name,
                "sha256": sha256_of(package / name),
                "type": doc_type,
                "revision": "unknown",
            }
        )
    manifest = {
        "mode": "REAL",
        "project": {"code": "STRESS-BUILT-IN-CODE", "bid_date": None, "chainage_limits_m": None},
        "documents": documents,
    }
    (package / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return package


# -- layouts ------------------------------------------------------------------------------------

EXPECTED_CELLS = (len(SCHEDULE_ROWS) + 1) * len(HEADER)


def _layout_ruled(path: Path) -> None:
    _ruled_table(path, SCHEDULE_ROWS)


def _layout_rotated(path: Path) -> None:
    _ruled_table(path, SCHEDULE_ROWS)
    # Re-draw as a page that carries a /Rotate flag: the table is read from a turned page.
    table = Table([HEADER, *SCHEDULE_ROWS])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black)]))
    pdf = canvas.Canvas(str(path), pagesize=A4)
    pdf.setPageRotation(90)
    table.wrapOn(pdf, 400, 600)
    table.drawOn(pdf, 72, 600)
    pdf.save()


def _layout_two_column(path: Path) -> None:
    pdf = canvas.Canvas(str(path), pagesize=A4)
    for x in (40, 320):
        table = Table([HEADER, *SCHEDULE_ROWS], colWidths=[48, 52, 52, 44])
        table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.black), ("FONTSIZE", (0, 0), (-1, -1), 7)]))
        table.wrapOn(pdf, 250, 600)
        table.drawOn(pdf, x, 600)
    pdf.save()


def _layout_borderless(path: Path) -> None:
    pdf = canvas.Canvas(str(path), pagesize=A4)
    y = 780
    for row in [HEADER, *SCHEDULE_ROWS]:
        for column, text in enumerate(row):
            pdf.drawString(72 + column * 110, y, text)
        y -= 18
    pdf.save()


LAYOUTS = {
    "ruled (baseline)": (_layout_ruled, EXPECTED_CELLS),
    "rotated page": (_layout_rotated, EXPECTED_CELLS),
    "two columns": (_layout_two_column, 2 * EXPECTED_CELLS),
    "borderless": (_layout_borderless, EXPECTED_CELLS),
}


def read_layout(path: Path) -> tuple[int, int]:
    """(tables found, non-empty cells read) for a one-page PDF."""
    result = read_pages(path, [1])
    tables = [table for page in result.pages for table in page.tables]
    cells = sum(1 for table in tables for cell in table.cells if (cell.text or "").strip())
    return len(tables), cells


def main(argv: list[str]) -> int:
    if len(argv) != 1:
        print(__doc__)
        return 2
    root = Path(argv[0])
    root.mkdir(parents=True, exist_ok=True)

    print("layout stress (cells expected / read, tables found)")
    for name, (build, expected) in LAYOUTS.items():
        path = root / f"layout-{name.split()[0]}.pdf"
        build(path)
        tables, cells = read_layout(path)
        verdict = "full" if cells >= expected else ("partial" if cells else "none")
        print(f"  {name:<18} expected {expected:>3} read {cells:>3} tables {tables}  -> {verdict}")

    from tools.ablate import family_names, table

    package = build_findings_package(root)
    full_result = run_pipeline(package=package, out=root / "run" / "full")
    full = {"candidates": full_result.counts["candidates"], "findings": full_result.counts["findings"]}
    rows = []
    for family in family_names(root / "run" / "full" / "candidates.json"):
        result = run_pipeline(
            package=package, out=root / "run" / f"without-{family}", disabled_families=frozenset({family})
        )
        rows.append((family, {"candidates": result.counts["candidates"], "findings": result.counts["findings"]}))
    print("\nablation on the constructed package")
    print(table(full, rows))
    print(f"\nfull-run candidate families: {sorted({str(c['family']) for c in read_json(root / 'run' / 'full' / 'candidates.json')})}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
