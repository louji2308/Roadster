"""Build one synthetic package into a directory and write its manifest."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from roadster.synth import defects as D
from roadster.synth import manifest as M
from roadster.synth.anchors import Anchor
from roadster.synth.documents import REVISION, build_pdf_documents
from roadster.synth.model import ProjectTruth, build_truth, split_for_seed
from roadster.synth.plan import DefectPlan
from roadster.synth.render_kmz import build_kmz
from roadster.synth.render_pptx import build_slides
from roadster.synth.render_xlsx import build_workbooks
from roadster.synth.variant import CANONICAL, Variant, variant_text

PDF_PATHS: dict[str, str] = {
    D.SCH_A: "schedules/schedule_a.pdf",
    D.SCH_B: "schedules/schedule_b.pdf",
    D.SCH_C: "schedules/schedule_c.pdf",
    D.SCH_D: "schedules/schedule_d.pdf",
    D.TCS: "schedules/tcs_schedule.pdf",
    D.REPORT: "report/dpr_report.pdf",
    D.DRAWING: "drawings/br04_general_arrangement.pdf",
}

KMZ_PATH = "kmz/alignment_markers.kmz"
SLIDES_PATH = "slides/dpr_deck.pptx"
MANIFEST_NAME = "manifest.json"


@dataclass(frozen=True)
class PackageResult:
    root: Path
    manifest: dict[str, Any]

    def file(self, relative: str) -> Path:
        return self.root / relative


def _write(root: Path, relative: str, data: bytes) -> str:
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return hashlib.sha256(data).hexdigest()


def _document(
    doc_id: str, relative: str, sha256: str, pages: int | None, sheets: int | None = None
) -> dict[str, Any]:
    record: dict[str, Any] = {
        "id": doc_id,
        "type": D.DOC_TYPES[doc_id],
        "title": D.DOC_TITLES[doc_id],
        "path": relative,
        "revision": REVISION,
        "sha256": sha256,
        "pages": pages,
    }
    if sheets is not None:
        record["sheets"] = sheets
    return record


def build_package(
    seed: int, out: Path | str, variant: Variant = CANONICAL, transform: str | None = None
) -> PackageResult:
    """Render the full package for ``seed`` into ``out`` and return the manifest."""
    truth = build_truth(seed)
    root = Path(out)
    root.mkdir(parents=True, exist_ok=True)

    documents: list[dict[str, Any]] = []
    anchors: list[Anchor] = []
    tables: list[dict[str, Any]] = []

    for document in build_pdf_documents(truth, variant):
        rendered = document.build()
        relative = PDF_PATHS[document.doc_id]
        digest = _write(root, relative, rendered.data)
        documents.append(_document(document.doc_id, relative, digest, rendered.pages))
        anchors.extend(rendered.anchors)
        tables.extend(rendered.tables)

    for relative, data, workbook_anchors in build_workbooks(truth):
        doc_id = D.BOQ if "cost" in relative else D.CURVE
        digest = _write(root, relative, data)
        documents.append(_document(doc_id, relative, digest, pages=None, sheets=2))
        anchors.extend(workbook_anchors)
        tables.extend(_workbook_tables(doc_id, workbook_anchors))

    kmz, kmz_anchors = build_kmz(truth, variant)
    documents.append(_document(D.KMZ, KMZ_PATH, _write(root, KMZ_PATH, kmz), pages=None))
    anchors.extend(kmz_anchors)

    slides, slide_anchors = build_slides(truth)
    documents.append(
        _document(D.SLIDES, SLIDES_PATH, _write(root, SLIDES_PATH, slides), pages=None, sheets=6)
    )
    anchors.extend(slide_anchors)

    index: dict[tuple[str, str, str], Anchor] = {}
    for anchor in anchors:
        index.setdefault(anchor.key, anchor)

    manifest: dict[str, Any] = {
        "schema_version": M.SCHEMA_VERSION,
        "mode": "SYNTHETIC",
        "watermark": "SYNTHETIC",
        "generator": {
            "name": M.GENERATOR_NAME,
            "version": "1",
            "seed": seed,
            "split": split_for_seed(seed),
            "revision": REVISION,
        },
        "seed": seed,
        "split": split_for_seed(seed),
        "variant": {
            "label": variant.label,
            "transform": transform,
            "note": variant_text(variant) if transform else "Canonical presentation.",
        },
        "project": {
            "code": truth.project_code,
            "name": truth.project_name,
            "package": truth.package_name,
            "district": truth.district,
            "state": truth.state,
            "bid_date": "2019-03-15",
            "chainage_limits_m": ["0", "12000"],
            "length_m": "12000",
            "report_total_length_km": truth.report_total_length_km,
        },
        "documents": documents,
        "anchors": [M.anchor_json(anchor) for anchor in anchors],
        "tables": [M.table_json(table) for table in tables],
        "defects": _resolve_defects(index, truth.plan),
        "counts": _counts(documents, anchors, tables, truth.plan),
        "notes": list(truth.notes),
    }
    M.validate(manifest)
    # Write bytes, not text: text mode would translate "\n" to os.linesep and make the
    # manifest differ between Windows and Linux for the same seed.
    (root / MANIFEST_NAME).write_bytes(M.dumps(manifest).encode("utf-8"))
    return PackageResult(root=root, manifest=manifest)


def _resolve_defects(
    index: dict[tuple[str, str, str], Anchor], plan: DefectPlan
) -> list[dict[str, Any]]:
    resolved: list[dict[str, Any]] = []
    missing: list[str] = []
    for instance in D.instances_for(plan):
        anchor_ids: list[str] = []
        for reference in instance.evidence:
            anchor = index.get((reference.doc_id, reference.entity_key, reference.attribute))
            if anchor is None:
                missing.append(
                    f"{instance.id}: {reference.doc_id}/{reference.entity_key}"
                    f"/{reference.attribute}"
                )
            else:
                anchor_ids.append(anchor.id)
        resolved.append(
            {
                "id": instance.id,
                "family": instance.family,
                "title": instance.title,
                "expected_verdict": instance.expected_verdict,
                "expected_severity": instance.expected_severity,
                "must_stay_silent": instance.must_stay_silent,
                "anchor_ids": anchor_ids,
                "note": instance.note,
            }
        )
    if missing:
        raise ValueError("manifest references anchors no renderer produced: " + "; ".join(missing))
    return resolved


def _counts(
    documents: list[dict[str, Any]],
    anchors: list[Anchor],
    tables: list[dict[str, Any]],
    plan: DefectPlan,
) -> dict[str, int]:
    instances = D.instances_for(plan)
    return {
        "documents": len(documents),
        "pages": sum(int(doc["pages"] or 0) for doc in documents),
        "sheets": sum(int(doc.get("sheets") or 0) for doc in documents),
        "anchors": len(anchors),
        "tables": len(tables),
        "cells": sum(int(table["rows"]) * int(table["cols"]) for table in tables),
        "defects": sum(1 for defect in instances if not defect.must_stay_silent),
        "hard_negatives": sum(1 for defect in instances if defect.must_stay_silent),
        "injected_families": len(D.injected_families()),
    }


def _workbook_tables(doc_id: str, anchors: list[Anchor]) -> list[dict[str, Any]]:
    """One table record per worksheet that carries anchors (rows/cols from the sheet)."""
    sheets: dict[str, set[int]] = {}
    for anchor in anchors:
        if anchor.sheet is None or anchor.cell is None:
            continue
        rows = sheets.setdefault(anchor.sheet, set())
        row_number = "".join(ch for ch in anchor.cell if ch.isdigit())
        if row_number:
            rows.add(int(row_number))
    tables: list[dict[str, Any]] = []
    for sheet, rows in sheets.items():
        tables.append(
            {
                "doc_id": doc_id,
                "sheet": sheet,
                "rows": max(rows) if rows else 0,
                "cols": 10 if doc_id == D.BOQ else 5,
            }
        )
    return tables


def project_truth(seed: int) -> ProjectTruth:
    """Convenience for tests that need the model without rendering."""
    return build_truth(seed)
