"""Link the same structure across documents (P10-07).

Two STRUCTURE entities in different documents link when they name the same structure code, or
stand at the same chainage in metres. A link is accepted only when the structure type does not
contradict it: two different types at one chainage are reported as a type conflict, not linked.
Dimensions are compared by the existing attribute-drift engine; this module links, it does not
judge. Anything that links nothing is listed as unlinked, so no structure disappears silently.

Chainage is compared as Decimal metres. No float is used.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, replace
from decimal import Decimal

from contracts.models import Claim

# Table rows carry entity_type table_row; a row is a structure when it has a chainage or a type.
ROW_ENTITY = "table_row"
TYPE_ATTRIBUTE = "structure_type"
CHAINAGE_ATTRIBUTE = "chainage"
LINKED = "LINKED"
REVISION = "REVISION"
TYPE_CONFLICT = "TYPE_CONFLICT"
UNLINKED = "UNLINKED"
CHAINAGE_CONFLICT = "CHAINAGE_CONFLICT"


@dataclass(frozen=True)
class Structure:
    doc_id: str
    key: str
    chainage_m: Decimal | None
    structure_type: str | None


@dataclass(frozen=True)
class Link:
    status: str
    keys: tuple[str, ...]
    docs: tuple[str, ...]
    chainage_m: Decimal | None
    reason: str
    members: tuple[tuple[str, str], ...] = ()


def structures_of(claims: list[Claim]) -> list[Structure]:
    """One Structure per (document, key): the chainage and type claims of that key in that document."""
    chainage: dict[tuple[str, str], Decimal] = {}
    kinds: dict[tuple[str, str], str] = {}
    keys: set[tuple[str, str]] = set()
    for claim in claims:
        if claim.entity_type != ROW_ENTITY:
            continue
        pair = (claim.anchor.doc_id, claim.entity_key)
        if claim.attribute in (CHAINAGE_ATTRIBUTE, TYPE_ATTRIBUTE):
            keys.add(pair)
        if claim.attribute == CHAINAGE_ATTRIBUTE and claim.chainage_m is not None:
            chainage.setdefault(pair, claim.chainage_m)
        if claim.attribute == TYPE_ATTRIBUTE and (claim.value_text or claim.literal):
            kinds.setdefault(pair, (claim.value_text or claim.literal).strip().casefold())
    return [
        Structure(doc, key, chainage.get((doc, key)), kinds.get((doc, key)))
        for doc, key in sorted(keys)
    ]


def link_structures(
    structures: list[Structure], lineage: dict[str, str] | None = None
) -> list[Link]:
    """Group structures across documents by code or by chainage; report type conflicts and the unlinked.

    `lineage` maps a document id to the id of its revision series. A link whose documents are all
    in one series is a REVISION link (the same structure in two revisions of one document), not an
    agreement between two documents.
    """
    links = _link(structures)
    if not lineage:
        return links
    marked: list[Link] = []
    for link in links:
        series = {lineage.get(doc) for doc in link.docs}
        if link.status == LINKED and len(link.docs) >= 2 and len(series) == 1 and None not in series:
            link = replace(link, status=REVISION, reason="same structure in revisions of one document")
        marked.append(link)
    return marked


def _link(structures: list[Structure]) -> list[Link]:
    by_key: dict[str, list[Structure]] = defaultdict(list)
    by_chainage: dict[Decimal, list[Structure]] = defaultdict(list)
    for item in structures:
        by_key[item.key].append(item)
        if item.chainage_m is not None:
            by_chainage[item.chainage_m].append(item)

    links: list[Link] = []
    used: set[tuple[str, str]] = set()

    for key, items in sorted(by_key.items()):
        docs = {item.doc_id for item in items}
        if len(items) < 2 or len(docs) < 2:
            continue
        chainages = {item.chainage_m for item in items if item.chainage_m is not None}
        if len(chainages) > 1:
            # The same code at different chainages names different places: not one structure (abstain).
            links.append(
                Link(
                    CHAINAGE_CONFLICT,
                    (key,),
                    tuple(sorted(docs)),
                    None,
                    "same structure code at different chainages: not linked",
                    tuple(sorted((item.doc_id, item.key) for item in items)),
                )
            )
            continue
        for item in items:
            used.add((item.doc_id, item.key))
        links.append(
            Link(
                LINKED,
                (key,),
                tuple(sorted(docs)),
                next(iter(chainages), None),
                "same structure code across documents",
                tuple(sorted((item.doc_id, item.key) for item in items)),
            )
        )

    for chainage, items in sorted(by_chainage.items()):
        pending = [item for item in items if (item.doc_id, item.key) not in used]
        docs = {item.doc_id for item in pending}
        if len(pending) < 2 or len(docs) < 2:
            continue
        if any(item.structure_type is None for item in pending):
            # Chainage alone is not enough evidence: each structure must carry a type (abstain).
            continue
        types = {item.structure_type for item in pending if item.structure_type}
        if len(types) > 1:
            links.append(
                Link(
                    TYPE_CONFLICT,
                    tuple(sorted(item.key for item in pending)),
                    tuple(sorted(docs)),
                    chainage,
                    "same chainage, different structure types: not linked",
                )
            )
            continue
        for item in pending:
            used.add((item.doc_id, item.key))
        links.append(
            Link(
                LINKED,
                tuple(sorted(item.key for item in pending)),
                tuple(sorted(docs)),
                chainage,
                "same chainage across documents",
                tuple(sorted((item.doc_id, item.key) for item in pending)),
            )
        )

    for item in structures:
        if (item.doc_id, item.key) not in used:
            links.append(
                Link(
                    UNLINKED,
                    (item.key,),
                    (item.doc_id,),
                    item.chainage_m,
                    "no matching structure in another document",
                )
            )
    return links


def rekey_for_engines(claims: list[Claim], links: list[Link]) -> list[Claim]:
    """Copies of the claims, with linked rows keyed by their shared chainage key (P10-03).

    A row that has a code in one document and none in another is keyed differently by the ledger.
    For a link made by chainage, every member takes the chainage key, so the cross-document engines
    compare them. The stored claims are not changed; only the copies given to the engines are.
    A link made by code already shares its key and is left alone.
    """
    from roadster.ledger.chainage import format_chainage

    canonical: dict[tuple[str, str], str] = {}
    for link in links:
        if link.status not in (LINKED, REVISION) or link.chainage_m is None or not link.members:
            continue
        if len({key for _, key in link.members}) == 1:
            continue
        shared = format_chainage(link.chainage_m)
        for member in link.members:
            canonical[member] = shared
    if not canonical:
        return claims
    out: list[Claim] = []
    for claim in claims:
        target = canonical.get((claim.anchor.doc_id, claim.entity_key))
        out.append(claim.model_copy(update={"entity_key": target}) if target else claim)
    return out
