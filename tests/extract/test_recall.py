"""Measure extraction against generated synthetic cell anchors, not real inputs."""

from importlib import import_module

import pdfplumber
from roadster.extract.isolation import extract_pdf_isolated


def test_seed_zero_pdf_cell_recall(tmp_path):
    synth = import_module("roadster.synth.package")
    package = synth.build_package(seed=0, out=tmp_path)
    manifest = package.manifest
    docs = {doc["id"]: doc for doc in manifest["documents"] if doc["path"].endswith(".pdf")}
    pdf_tables = [table for table in manifest["tables"] if "page" in table]
    expected = []
    for anchor in manifest["anchors"]:
        doc_id = anchor["doc_id"]
        location = anchor["location"]
        if doc_id not in docs or "bbox" not in location or "page" not in location:
            continue
        x0, y0, x1, y1 = location["bbox"]
        for table in pdf_tables:
            if table["doc_id"] != doc_id or table["page"] != location["page"]:
                continue
            tx0, ty0, tx1, ty1 = table["bbox"]
            if tx0 - 1 <= x0 and x1 <= tx1 + 1 and ty0 - 1 <= y0 and y1 <= ty1 + 1:
                expected.append(anchor)
                break
    assert expected, "synthetic manifest must contain PDF table-cell anchors"

    extracted = {}
    for doc_id, document in docs.items():
        path = package.root / document["path"]
        result = extract_pdf_isolated(path)
        assert result.error is None
        with pdfplumber.open(path) as pdf:
            heights = {number: page.height for number, page in enumerate(pdf.pages, 1)}
        for page in result.pages:
            extracted[(doc_id, page.number)] = [
                (
                    cell.bbox[0],
                    heights[page.number] - cell.bbox[3],
                    cell.bbox[2],
                    heights[page.number] - cell.bbox[1],
                )
                for table in page.tables
                for cell in table.cells
            ]

    found = 0
    for anchor in expected:
        box = anchor["location"]["bbox"]
        candidates = extracted.get((anchor["doc_id"], anchor["location"]["page"]), [])
        found += any(
            all(abs(a - b) <= 1.5 for a, b in zip(box, candidate, strict=True))
            for candidate in candidates
        )
    assert found * 100 >= len(expected) * 98, (
        f"synthetic PDF cell recall {found}/{len(expected)} is below 0.98"
    )
