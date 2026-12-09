"""The run record in view.json: versions, registry counts, mode and input digests, with no document text."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from contracts.models import Mode, Project
from roadster.registry.loader import load_registry
from roadster.skeptic.policy import load_policy
from roadster.workspace.classify import READABLE
from roadster.workspace.packages import InventoryItem
from roadster.workspace.view import build_view

DIGEST = "ab" * 32


def _write_out(out: Path) -> None:
    out.mkdir(parents=True)
    (out / "findings.json").write_text(json.dumps({"findings": []}), encoding="utf-8")
    (out / "claims.json").write_text(json.dumps({"claims": []}), encoding="utf-8")
    (out / "extraction.json").write_text(
        json.dumps({"records": [], "unmapped": []}), encoding="utf-8"
    )


def _items() -> list[InventoryItem]:
    readable = InventoryItem(
        path="SECRET-NAME.pdf",
        size=10,
        sha256=DIGEST,
        extension=".pdf",
        status=READABLE,
        reason=None,
        doc_id="SYN-DOC-A",
        document_type="OTHER",
        revision="SYN-REV-1",
        page_count=1,
    )
    unreadable = InventoryItem(
        path="broken.pdf",
        size=5,
        sha256="cd" * 32,
        extension=".pdf",
        status="UNREADABLE",
        reason="UNREADABLE",
        doc_id="SYN-DOC-B",
        document_type=None,
        revision="SYN-REV-2",
        page_count=None,
    )
    return [readable, unreadable]


def _build(tmp_path: Path) -> dict[str, Any]:
    out = tmp_path / "out"
    _write_out(out)
    project = Project.model_validate(
        {"id": "run-record-test", "code": "RR-TEST-01", "mode": "REAL", "bid_date": None}
    )
    return build_view(out, project, _items(), Mode.REAL, {"ingest": "ran"}, [], {})


def test_run_record_carries_mode_versions_and_registry(tmp_path: Path) -> None:
    record = _build(tmp_path)["run_record"]
    assert record["mode"] == "REAL"
    assert set(record["versions"]) == {"ingest", "extract", "ledger", "engines", "skeptic"}
    assert all(isinstance(value, str) for value in record["versions"].values())
    assert isinstance(record["engines"], list)
    assert record["registry"]["severity_policy_version"] == load_policy().version
    loaded = load_registry()
    assert record["registry"]["provisions"] == len(loaded.provisions)
    assert record["registry"]["rule_cards"] == len(loaded.cards)
    assert record["registry"]["records"] == len(loaded.provisions) + len(loaded.cards)


def test_inputs_carry_sha256_for_each_readable_document_only(tmp_path: Path) -> None:
    inputs = _build(tmp_path)["run_record"]["inputs"]
    assert inputs == [
        {"doc_id": "SYN-DOC-A", "document_type": "OTHER", "revision": "SYN-REV-1", "sha256": DIGEST}
    ]


def test_run_record_has_no_file_names_or_document_text(tmp_path: Path) -> None:
    payload = _build(tmp_path)
    serialised = json.dumps(payload["run_record"])
    assert "SECRET-NAME" not in serialised
    assert "broken.pdf" not in serialised
    assert set(payload["run_record"]) == {
        "mode",
        "engines",
        "versions",
        "skeptic_source_sha256",
        "registry",
        "inputs",
    }
