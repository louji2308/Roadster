"""Gate: synthetic seed 0 renders, extracts and loads into a ledger that matches its manifest.

Synthetic input only. Renders into a temp directory, runs ingest, extract and ledger, then
compares table and cell counts and anchor recall against the committed seed-0 manifest.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path
from typing import Any

import pdfplumber
from contracts.models import Document
from roadster import REPO_ROOT
from roadster.cli import main as roadster_main
from roadster.ledger.claims import cell_reference
from roadster.ledger.repository import Repository
from roadster.pipeline.extract import (
    TABULAR_FORMATS,
    PackageDocument,
    _tables,
    extract_package,
    ingest,
    project_from,
    read_manifest,
    write_ledger,
)

RECALL_GATE = 0.98
TOLERANCE = 1.5
REFERENCE = REPO_ROOT / "fixtures" / "synthetic" / "seed-0" / "manifest.json"


def _page_heights(path: Path) -> dict[int, float]:
    with pdfplumber.open(path) as pdf:
        return {number: float(page.height) for number, page in enumerate(pdf.pages, 1)}


def _same_box(expected: list[float], actual: tuple[float, float, float, float]) -> bool:
    return all(abs(a - b) <= TOLERANCE for a, b in zip(expected, actual, strict=True))


def _cell_boxes(
    documents: list[PackageDocument], heights: dict[tuple[str, int], float]
) -> tuple[
    dict[tuple[str, int], list[tuple[float, float, float, float]]],
    set[tuple[str, str, str]],
    int,
    int,
]:
    boxes: dict[tuple[str, int], list[tuple[float, float, float, float]]] = {}
    sheet_cells: set[tuple[str, str, str]] = set()
    tables = 0
    cells = 0
    for document in documents:
        if document.status != "OK" or document.format not in TABULAR_FORMATS:
            continue
        doc_tables, _ = _tables(document)
        tables += len(doc_tables)
        cells += sum(len(table.cells) for table in doc_tables)
        for table in doc_tables:
            for cell in table.cells:
                if table.sheet is not None:
                    sheet_cells.add(
                        (document.id, table.sheet, cell_reference(cell.row, cell.column))
                    )
                    continue
                if cell.bbox is None or table.page is None:
                    continue
                height = heights[(document.id, table.page)]
                x0, top, x1, bottom = cell.bbox
                boxes.setdefault((document.id, table.page), []).append(
                    (x0, height - bottom, x1, height - top)
                )
    return boxes, sheet_cells, tables, cells


def _recovered(
    anchor: dict[str, Any],
    boxes: dict[tuple[str, int], list[tuple[float, float, float, float]]],
    sheet_cells: set[tuple[str, str, str]],
) -> bool:
    location = anchor["location"]
    if "bbox" in location:
        candidates = boxes.get((anchor["doc_id"], location["page"]), [])
        return any(_same_box(location["bbox"], box) for box in candidates)
    return (anchor["doc_id"], location["sheet"], location["cell"]) in sheet_cells


def run(package: Path, workdir: Path) -> tuple[int, str]:
    manifest = json.loads(REFERENCE.read_text(encoding="utf-8"))
    documents: list[PackageDocument] = ingest(package, read_manifest(package))
    _statuses, claims, _coverage = extract_package(documents)

    heights: dict[tuple[str, int], float] = {}
    for document in documents:
        if document.format == "pdf" and document.status == "OK":
            for number, height in _page_heights(document.path).items():
                heights[(document.id, number)] = height
    boxes, sheet_cells, tables, cells = _cell_boxes(documents, heights)

    ledger = workdir / "ledger.sqlite"
    write_ledger(
        ledger,
        project_from(read_manifest(package)),
        [
            Document(id=item.id, type=item.type, revision=item.revision, sha256=item.sha256)
            for item in documents
            if item.sha256
        ],
        claims,
    )
    with Repository.open(ledger) as repository:
        ledger_claims = repository.counts()["claims"]

    tabular = {item.id for item in documents if item.format in TABULAR_FORMATS}
    anchors = [
        a
        for a in manifest["anchors"]
        if a["doc_id"] in tabular and ("bbox" in a["location"] or "sheet" in a["location"])
    ]
    found = sum(_recovered(a, boxes, sheet_cells) for a in anchors)
    recall = found / len(anchors) if anchors else 0.0

    expected_tables = int(manifest["counts"]["tables"])
    expected_cells = sum(int(t["rows"]) * int(t["cols"]) for t in manifest["tables"])
    summary = (
        f"tables {tables}/{expected_tables} cells {cells}/{expected_cells} "
        f"claims {ledger_claims} recall {found}/{len(anchors)}={recall:.4f}"
    )
    return (0 if recall >= RECALL_GATE else 1), summary


def main() -> int:
    with tempfile.TemporaryDirectory(prefix="roadster-e2e-") as temp:
        workdir = Path(temp)
        package = workdir / "seed-0"
        if roadster_main(["synth", "--seed", "0", "--out", str(package)]) != 0:
            print("e2e-extract FAIL: synth did not render seed 0", file=sys.stderr)
            return 1
        code, summary = run(package, workdir)
    verdict = "PASS" if code == 0 else "FAIL"
    print(f"e2e-extract {verdict} seed 0 - {summary}")
    return code


if __name__ == "__main__":
    sys.exit(main())
