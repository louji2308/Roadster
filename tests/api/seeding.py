"""Stores one completed run for an API test, built from synthetic records written in code."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

from contracts.models import (
    Anchor,
    Basis,
    Claim,
    Finding,
    FindingValue,
    Mode,
    ModelStamp,
    PdfLocation,
    Project,
    Severity,
    SheetLocation,
    Verdict,
)
from roadster.api.store import Store
from roadster.workspace.packages import RUN_DIR
from roadster.workspace.view import VIEW_SCHEMA, write_view

SYN_DOC = "SYN-DOC-WB"
SYN_REV = "SYN-REV-1"


def anchor(location: PdfLocation | SheetLocation, doc_id: str = SYN_DOC) -> Anchor:
    return Anchor(
        doc_id=doc_id,
        revision=SYN_REV,
        location=location,
        extractor="SYN-EXT",
        confidence=1.0,
    )


def claim(claim_id: str, location: PdfLocation | SheetLocation, doc_id: str = SYN_DOC) -> Claim:
    return Claim(
        id=claim_id,
        entity_type="asset",
        entity_key="SYN-ASSET-1",
        attribute="width",
        literal="4.5",
        value_decimal=Decimal("4.5"),
        unit="m",
        basis=Basis.EXISTING,
        anchor=anchor(location, doc_id),
    )


def finding(finding_id: str, claim_ids: tuple[str, str]) -> Finding:
    return Finding(
        id=finding_id,
        rule_id="SYN-RULE-W",
        family="SYN-FAMILY-W",
        verdict=Verdict.CONFLICT,
        severity=Severity.MINOR,
        confidence_level="MEDIUM",
        evidence_pair=(anchor(SheetLocation(sheet="SYN", cell="A1")),) * 2,
        values=[
            FindingValue(claim_id=claim_ids[0], literal="4.5"),
            FindingValue(claim_id=claim_ids[1], literal="5.0"),
        ],
        suggested_action="SYN action",
        refutations=[],
        model_stamp=ModelStamp(rule_version="SYN-R1", engine_version="SYN-E1"),
        observation_text="SYN observation",
        mode=Mode.REAL,
    )


def add_project(store: Store, project_id: str) -> None:
    store.projects.append(Project(id=project_id, code=project_id, mode=Mode.REAL))
    store.save_projects()


def seed_run(
    store: Store,
    project_id: str,
    *,
    claims: list[Claim] | tuple[Claim, ...] = (),
    findings: list[Finding] | tuple[Finding, ...] = (),
    documents: dict[str, str] | None = None,
    runtime_seconds: float | None = None,
) -> Path:
    store.write_run_status(
        project_id,
        {"job_id": "SYN-JOB", "state": "COMPLETED", "stage": "store", "error": None},
    )
    payload: dict[str, object] = {
        "schema": VIEW_SCHEMA,
        "project_id": project_id,
        "mode": Mode.REAL.value,
        "run_id": f"run-{project_id}",
        "counts": {"claims": len(claims), "findings": len(findings)},
        "steps": {},
        "notes": [],
        "findings": [item.model_dump(mode="json") for item in findings],
        "claims": [item.model_dump(mode="json") for item in claims],
        "assets": [],
        "documents": dict(documents or {}),
        "coverage": {"records": [], "units": []},
        "unmapped_headers": [],
        "assurance": {"mode": Mode.REAL.value, "status": "unscored"},
        "runtime_seconds": runtime_seconds,
    }
    run = store.workspace_dir(project_id) / RUN_DIR
    write_view(run, payload)
    return run
