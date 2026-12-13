"""Project eligible structure evidence into rows using the same matcher as the engines."""

from __future__ import annotations

from collections import defaultdict
from decimal import Decimal
from hashlib import sha256

from contracts.models import (
    Claim,
    StructureMatrixCell,
    StructureMatrixResponse,
    StructureMatrixRow,
    StructureMatrixStatus,
)
from roadster.ledger.chainage import format_chainage
from roadster.ledger.keys import LOCAL_ROW_ATTRIBUTES
from roadster.match.structure_links import (
    LINKED,
    REVISION,
    STRUCTURAL_ENTITIES,
    Member,
    Structure,
    link_structures,
    structures_of,
)
from roadster.pipeline.preflight import package_refusal
from roadster.workspace.overview import run_lineage
from roadster.workspace.view import WorkspaceView


def _identified(structure: Structure) -> bool:
    if structure.ambiguous:
        return False
    has_type = structure.structure_type is not None
    has_code = structure.code is not None
    has_chainage = structure.chainage_m is not None
    return (has_type and (has_code or has_chainage)) or (has_code and has_chainage)


def build_structure_matrix(view: WorkspaceView) -> StructureMatrixResponse:
    structures = structures_of(view.claims)
    identified = {(item.doc_id, item.key): item for item in structures if _identified(item)}
    if not identified:
        return StructureMatrixResponse(mode=view.mode, rows=[])

    grouped_claims: dict[Member, list[Claim]] = defaultdict(list)
    for claim in view.claims:
        member = (claim.anchor.doc_id, claim.entity_key)
        if (
            member in identified
            and claim.entity_type in STRUCTURAL_ENTITIES
            and claim.attribute not in LOCAL_ROW_ATTRIBUTES
        ):
            grouped_claims[member].append(claim)

    rows: list[tuple[Decimal | None, StructureMatrixRow]] = []
    placed: set[Member] = set()
    refused: dict[Member, str] = {}

    def append_row(
        members: tuple[Member, ...],
        chainage: Decimal | None,
        status: StructureMatrixStatus,
        reason: str | None = None,
    ) -> None:
        primary = identified[members[0]]
        code = next((identified[member].code for member in members if identified[member].code), None)
        label = code or (primary.structure_type or "Structure").capitalize()
        rows.append((chainage, StructureMatrixRow(
            id=sha256(repr(members).encode("utf-8")).hexdigest(),
            label=label,
            chainage=format_chainage(chainage) if chainage is not None else None,
            status=status,
            reason=reason,
            cells=[
                StructureMatrixCell(doc_id=member[0], claims=grouped_claims[member])
                for member in members
            ],
        )))

    package_error = package_refusal(view.claims)
    if package_error is None:
        for link in link_structures(structures, run_lineage(view)):
            members = tuple(member for member in link.members if member in identified)
            if link.status not in (LINKED, REVISION):
                refused.update((member, link.reason) for member in members)
            elif len(members) >= 2:
                append_row(members, link.chainage_m, "LINKED" if link.status == LINKED else "REVISION")
                placed.update(members)

    for member, item in identified.items():
        if member in placed:
            continue
        reason = (
            "The package contains conflicting project identities or disjoint project limits."
            if package_error else refused.get(member)
        )
        append_row((member,), item.chainage_m, "UNRESOLVED" if reason else "SINGLE_SOURCE", reason)

    rows.sort(key=lambda entry: (entry[0] is None, entry[0], entry[1].label, entry[1].id))
    return StructureMatrixResponse(mode=view.mode, rows=[row for _, row in rows])
