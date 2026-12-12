"""A run writes a page map, and reads each PDF once rather than once per extraction path."""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.pdfgen import canvas
from roadster.pipeline.cache import read_json
from roadster.pipeline.run import PAGE_MAP_FILE, run_pipeline
from roadster.workspace.packages import sha256_of


def _package(tmp_path: Path, pages: int = 2) -> Path:
    package = tmp_path / "package"
    package.mkdir()
    pdf = package / "a.pdf"
    writer = canvas.Canvas(str(pdf))
    for number in range(pages):
        writer.drawString(72, 720, f"SCHEDULE PAGE {number + 1}")
        writer.showPage()
    writer.save()
    (package / "manifest.json").write_text(
        json.dumps(
            {
                "mode": "REAL",
                "project": {"code": "PAGE-MAP-TEST", "bid_date": None, "chainage_limits_m": None},
                "documents": [
                    {
                        "id": "doc-a",
                        "path": "a.pdf",
                        "sha256": sha256_of(pdf),
                        "type": "OTHER",
                        "revision": "unknown",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return package


def test_run_writes_a_page_map_for_every_page(tmp_path: Path) -> None:
    out = tmp_path / "out"

    run_pipeline(package=_package(tmp_path, pages=3), out=out)

    payload = read_json(out / PAGE_MAP_FILE)
    assert payload["summary"]["pages"] == 3
    assert payload["summary"]["classes"] == {"DIGITAL_TEXT": 3}
    assert [page["page_index"] for page in payload["pages"]] == [1, 2, 3]


def test_each_pdf_page_is_read_once_per_run(tmp_path: Path) -> None:
    out = tmp_path / "out"

    run_pipeline(package=_package(tmp_path, pages=2), out=out)

    payload = read_json(out / PAGE_MAP_FILE)
    artifacts = [path for path in (out / "page-store").rglob("*.json") if "-facts" not in path.name]
    assert payload["summary"]["read_from_pdf"] == 2
    assert len(artifacts) == 2


def test_a_second_run_reuses_the_page_store(tmp_path: Path) -> None:
    package = _package(tmp_path, pages=2)
    store = tmp_path / "shared-store"

    run_pipeline(package=package, out=tmp_path / "first", page_store=store)
    run_pipeline(package=package, out=tmp_path / "second", page_store=store)

    payload = read_json(tmp_path / "second" / PAGE_MAP_FILE)
    assert payload["summary"]["pages"] == 2
    assert payload["summary"].get("documents_from_store", 0) >= 1
