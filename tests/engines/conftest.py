"""Synthetic seed-0 claims for the L2A engines. Built from the public synthetic manifest only."""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from contracts.models import (
    Anchor,
    Basis,
    Claim,
    Mode,
    PdfLocation,
    Provision,
    SheetLocation,
)
from roadster.ledger.numbers import read_decimal

SEED0 = Path(__file__).resolve().parents[2] / "fixtures" / "synthetic" / "seed-0" / "manifest.json"


@dataclass
class SeedContext:
    claims: tuple[Claim, ...]
    provisions: tuple[Provision, ...] = ()
    project_code: str = "NH-000"
    bid_date: date | None = None
    document_types: dict[str, str] = field(default_factory=dict)
    mode: Mode = Mode.SYNTHETIC


def _location(raw: dict[str, Any]) -> PdfLocation | SheetLocation:
    if "page" in raw:
        return PdfLocation(page=raw["page"], bbox=tuple(raw["bbox"]))
    return SheetLocation(sheet=raw["sheet"], cell=raw["cell"])


def _claim(raw: dict[str, Any]) -> Claim:
    # The literal is what the officer sees; read it with the ledger reader rather than trusting
    # the manifest's stored value (a stale value_decimal exists for a D06-01 anchor).
    value = raw["value_decimal"]
    decimal = Decimal(str(value)) if value is not None else None
    if decimal is not None:
        read = read_decimal(raw["literal"])
        if isinstance(read, Decimal):
            decimal = read
    chainage = raw["chainage_m"]
    return Claim(
        id=raw["id"],
        entity_type=raw["entity_type"],
        entity_key=raw["entity_key"],
        attribute=raw["attribute"],
        literal=raw["literal"],
        value_decimal=decimal,
        value_text=None if decimal is not None else raw["literal"],
        unit=raw["unit"],
        chainage_m=Decimal(str(chainage)) if chainage is not None else None,
        basis=Basis(raw["basis"]) if raw["basis"] else Basis.UNKNOWN,
        anchor=Anchor(
            doc_id=raw["doc_id"],
            revision=raw["revision"],
            location=_location(raw["location"]),
            extractor=raw["extractor"],
            confidence=raw["confidence"],
        ),
    )


def load_seed0() -> SeedContext:
    # parse_float=Decimal keeps numeric literals exact (AGENTS §2.2: never float).
    manifest = json.loads(SEED0.read_text(encoding="utf-8"), parse_float=Decimal)
    claims = tuple(_claim(raw) for raw in manifest["anchors"])
    ids = [claim.id for claim in claims]
    assert len(ids) == len(set(ids)), "anchor ids must be unique"
    document_types = {doc["id"]: doc["type"] for doc in manifest["documents"]}
    return SeedContext(claims=claims, document_types=document_types)


@pytest.fixture(scope="session")
def seed0() -> SeedContext:
    return load_seed0()


def rule_counts(candidates: list[Any]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for candidate in candidates:
        counts[candidate.rule_id] = counts.get(candidate.rule_id, 0) + 1
    return dict(sorted(counts.items()))
