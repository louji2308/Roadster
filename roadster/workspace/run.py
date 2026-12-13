"""Runs the real pipeline on one workspace package and keeps the result in the workspace run folder.

The pipeline reads a manifest and a folder of documents. The staged folder holds only the files
the pipeline reads, under neutral names, so file names never reach its logs. Every readable file
is passed to the pipeline; the others are recorded in the coverage, not dropped.
"""

from __future__ import annotations

import os
import shutil
import time
from collections.abc import Callable
from pathlib import Path
from typing import Any

from contracts.models import Mode, Project
from roadster.match.lineage import lineage_groups
from roadster.pipeline.cache import write_json
from roadster.pipeline.run import run_pipeline
from roadster.workspace.classify import READABLE
from roadster.workspace.errors import WorkspaceError
from roadster.workspace.packages import (
    PACKAGE_DIR,
    PAGE_STORE_DIR,
    RUN_DIR,
    InventoryItem,
    apply_confirmed_types,
    inventory,
    package_mode,
    read_confirmed_types,
)
from roadster.workspace.view import build_view, write_view

STAGING_DIR = ".run-staging"
STEP_PERCENT = {"ingest": 5.0, "extract": 20.0, "ledger": 40.0, "engines": 55.0, "skeptic": 80.0}
STORE_PERCENT = 92.0
Reporter = Callable[[str, float], None]


def run_workspace(workspace: Path, project: Project, report: Reporter) -> dict[str, Any]:
    """Run the pipeline on the stored package and replace the workspace run with the result."""
    started = time.perf_counter()
    package_dir = workspace / PACKAGE_DIR
    items = apply_confirmed_types(inventory(package_dir), read_confirmed_types(workspace))
    readable = [item for item in items if item.status == READABLE]
    if not readable:
        raise WorkspaceError(
            "NO_READABLE_DOCUMENTS",
            f"none of the {len(items)} file(s) is a PDF, XLSX, KMZ or PPTX the pipeline reads",
        )
    mode = package_mode(package_dir)
    staging = workspace / STAGING_DIR
    shutil.rmtree(staging, ignore_errors=True)
    stage = staging / "stage"
    out = staging / "out"
    try:
        _stage(package_dir, readable, stage, project, mode)
        current = {"step": "ingest"}

        def on_step(step: str) -> None:
            current["step"] = step
            report(step, STEP_PERCENT.get(step, 0.0))

        try:
            result = run_pipeline(
                package=stage,
                out=out,
                progress=on_step,
                page_store=workspace / PAGE_STORE_DIR,
            )
        except Exception as exc:
            raise WorkspaceError(
                "PIPELINE_ERROR",
                f"the pipeline stopped during {current['step']} ({type(exc).__name__}); "
                "nothing from this run was kept",
            ) from exc
        report("store", STORE_PERCENT)
        payload = build_view(
            out,
            project,
            items,
            mode,
            result.steps,
            list(result.notes),
            result.counts,
        )
        payload["runtime_seconds"] = round(time.perf_counter() - started, 1)
        write_view(out, payload)
        target = workspace / RUN_DIR
        shutil.rmtree(target, ignore_errors=True)
        out.rename(target)
        return payload["counts"]
    finally:
        shutil.rmtree(staging, ignore_errors=True)


def _stage(
    package_dir: Path,
    readable: list[InventoryItem],
    stage: Path,
    project: Project,
    mode: Mode,
) -> None:
    stage.mkdir(parents=True, exist_ok=False)
    documents: list[dict[str, Any]] = []
    for index, item in enumerate(readable):
        name = f"{index:04d}{item.extension}"
        _link_or_copy(package_dir / item.path, stage / name)
        documents.append(
            {
                "id": item.doc_id,
                "path": name,
                "sha256": item.sha256,
                "type": item.document_type,
                "revision": item.revision,
            }
        )
    limits = project.chainage_limits_m
    lineage = lineage_groups(
        (item.doc_id, item.path, item.document_type or "OTHER") for item in readable if item.doc_id
    )
    manifest = {
        "mode": mode.value,
        "project": {
            "code": project.code,
            "bid_date": project.bid_date.isoformat() if project.bid_date else None,
            "chainage_limits_m": [str(limits[0]), str(limits[1])] if limits else None,
        },
        "documents": documents,
    }
    if lineage:
        manifest["lineage"] = lineage
    write_json(stage / "manifest.json", manifest)


def _link_or_copy(source: Path, target: Path) -> None:
    try:
        os.link(source, target)
    except OSError:
        shutil.copyfile(source, target)
