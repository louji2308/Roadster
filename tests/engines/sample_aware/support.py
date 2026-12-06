"""Seed-0 claim loader and a RunContext stub for the sample-aware engine tests.

Synthetic package only: every path resolves under fixtures/synthetic/seed-0.
"""

from __future__ import annotations

import json
from datetime import date
from functools import lru_cache
from pathlib import Path

from contracts.models import Claim, Provision
from roadster.engines.derivation.claims import claims_from_pages as derivation_claims
from roadster.engines.identity.claims import claims_from_pdf_pages, claims_from_slides
from roadster.engines.interval.claims import claims_from_table as interval_claims
from roadster.engines.kmz.claims import claims_from_placemarks, claims_from_structure_table
from roadster.engines.workbook.claims import claims_from_workbook
from roadster.extract.isolation import extract_document_isolated, extract_pdf_isolated
from roadster.extract.kmz import extract_placemarks
from roadster.extract.workbook import extract_workbook

SEED0 = Path(__file__).resolve().parents[3] / "fixtures" / "synthetic" / "seed-0"


class Ctx:
    """Read-only RunContext stand-in (structural protocol, no provisions needed here)."""

    def __init__(self, claims: list[Claim] | tuple[Claim, ...]) -> None:
        self.claims = tuple(claims)
        self.provisions: tuple[Provision, ...] = ()
        self.project_code = "NH-000"
        self.bid_date: date | None = None


def _pdf_claims(doc_id: str, revision: str, doc_type: str, path: Path) -> list[Claim]:
    result = extract_pdf_isolated(path)
    claims: list[Claim] = []
    claims += claims_from_pdf_pages(doc_id, revision, doc_type, result.pages)
    claims += derivation_claims(doc_id, revision, result.pages)
    for page in result.pages:
        for table in page.tables:
            if doc_type == "TCS_SCHEDULE":
                claims += interval_claims(doc_id, revision, page.number, table)
            if doc_type == "SCHEDULE_B":
                claims += claims_from_structure_table(doc_id, revision, page.number, table)
    return claims


@lru_cache(maxsize=1)
def load_seed0_claims() -> tuple[Claim, ...]:
    manifest = json.loads((SEED0 / "manifest.json").read_text(encoding="utf-8"))
    claims: list[Claim] = []
    for doc in manifest["documents"]:
        path = SEED0 / doc["path"]
        doc_id, revision, doc_type = doc["id"], doc["revision"], doc["type"]
        if path.suffix == ".pdf":
            claims += _pdf_claims(doc_id, revision, doc_type, path)
        elif path.suffix == ".xlsx":
            claims += claims_from_workbook(doc_id, revision, extract_workbook(path))
        elif path.suffix == ".kmz":
            claims += claims_from_placemarks(doc_id, revision, extract_placemarks(path))
        elif path.suffix == ".pptx":
            slides = extract_document_isolated(path).items
            claims += claims_from_slides(doc_id, revision, doc_type, slides)
    return tuple(claims)


def entity_keys(claims: tuple[Claim, ...] | list[Claim]) -> dict[str, str]:
    return {claim.id: claim.entity_key for claim in claims}
