"""A package's own manifest.json cannot set identity, type, revision or page count (PLAN D-51)."""

from __future__ import annotations

import json
from pathlib import Path

from reportlab.pdfgen import canvas
from roadster.workspace.packages import inventory


def _pdf(path: Path, pages: int = 1) -> Path:
    writer = canvas.Canvas(str(path))
    for number in range(pages):
        writer.drawString(72, 720, f"PAGE {number + 1}")
        writer.showPage()
    writer.save()
    return path


def _package(tmp_path: Path) -> Path:
    package = tmp_path / "package"
    package.mkdir()
    _pdf(package / "a.pdf", pages=2)
    (package / "manifest.json").write_text(
        json.dumps(
            {
                "mode": "REAL",
                "documents": [
                    {
                        "path": "a.pdf",
                        "id": "declared-id",
                        "type": "SCHEDULE_B",
                        "revision": "R9",
                        "pages": 99,
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return package


def test_declared_identity_is_not_used(tmp_path: Path) -> None:
    item = next(entry for entry in inventory(_package(tmp_path)) if entry.path == "a.pdf")

    assert item.doc_id != "declared-id"
    assert item.document_type == "OTHER"
    assert item.revision == "unknown"
    assert item.page_count == 2
