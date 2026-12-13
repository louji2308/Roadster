"""Link the same structure across documents (P10-07).

An explicit structure code establishes identity unless the rows disagree about the location or
type. A chainage match also needs a compatible type and basis and one eligible row per document.
Engines use the resulting link before comparing dimensions. Unresolved rows stay visible.

Chainage is compared as Decimal metres. No float is used.
"""

from __future__ import annotations

import re
from collections import defaultdict
from dataclasses import dataclass, replace
from decimal import Decimal
from itertools import combinations

from contracts.models import Basis, Claim, PdfLocation, SheetLocation

from roadster.ledger.keys import is_document_local
from roadster.ledger.units import unit_key
from roadster.ledger.widths import width_abstention
from roadster.match.patterns import pattern

# Table rows carry entity_type table_row; a row is a structure when it has a chainage or a type.
ROW_ENTITY = "table_row"
STRUCTURAL_ENTITIES = frozenset({ROW_ENTITY, "STRUCTURE", "structure_chainage"})
TYPE_ATTRIBUTE = "structure_type"
CHAINAGE_ATTRIBUTE = "chainage"
LINKED = "LINKED"
REVISION = "REVISION"
TYPE_CONFLICT = "TYPE_CONFLICT"
UNLINKED = "UNLINKED"
CHAINAGE_CONFLICT = "CHAINAGE_CONFLICT"
AMBIGUOUS = "AMBIGUOUS"
_TYPE_WORD = re.compile(r"\b(bridge|culvert)s?\b", re.IGNORECASE)
Member = tuple[str, str]
Pair = frozenset[Member]


@dataclass(frozen=True)
class Structure:
    doc_id: str
    key: str
    chainage_m: Decimal | None
    structure_type: str | None
    basis: Basis = Basis.UNKNOWN
    ambiguous: bool = False
    description: str | None = None

    @property
    def code(self) -> str | None:
        match = pattern("structure_code_prefix").regex.fullmatch(self.key)
        return match.group(1) if match else None


@dataclass(frozen=True)
class Link:
    status: str
    keys: tuple[str, ...]
    docs: tuple[str, ...]
    chainage_m: Decimal | None
    reason: str
    members: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class StructureMatches:
    """Join the actual source rows, even when engines use a temporary shared key."""

    accepted: frozenset[Pair]
    rejected: dict[Pair, str]
    original_keys: dict[str, str]
    chainage_conflicts: frozenset[Pair] = frozenset()

    def abstention(self, left: Claim, right: Claim, *, station_equation: bool = False) -> str | None:
        if reason := width_abstention(left, right):
            return reason
        left_structure = left.entity_type in STRUCTURAL_ENTITIES
        right_structure = right.entity_type in STRUCTURAL_ENTITIES
        if not (left_structure or right_structure):
            return None
        if left_structure != right_structure:
            return "structure comparison unresolved: only one source identifies a structure row"
        pair = frozenset(
            (claim.anchor.doc_id, self.original_keys.get(claim.id, claim.entity_key))
            for claim in (left, right)
        )
        # The linker sets this status only for the same explicit code with compatible
        # types and conflicting locations. A declared equation can relate those bases.
        if not (station_equation and pair in self.chainage_conflicts):
            if reason := self.rejected.get(pair):
                return reason
            if pair not in self.accepted:
                return "structure comparison unresolved: no accepted match for these source rows"
        if Basis.UNKNOWN in (left.basis, right.basis):
            return "structure comparison unresolved: measurement basis is unknown on a source row"
        if any(claim.anchor.revision.strip().casefold() in ("", "unknown") for claim in (left, right)):
            return "structure comparison unresolved: source revision is unknown"
        if left.attribute != right.attribute:
            return "structure comparison unresolved: source rows describe different measurements"
        if (
            left.value_decimal is not None and right.value_decimal is not None
            and left.chainage_m is None and right.chainage_m is None
            and bool(unit_key(left.unit)) != bool(unit_key(right.unit))
        ):
            return "structure comparison unresolved: a measurement unit is missing"
        return None


def comparison_matches(
    claims: list[Claim], links: list[Link], rekeyed: list[Claim] | None = None
) -> StructureMatches:
    accepted: set[Pair] = set()
    rejected: dict[Pair, str] = {}
    chainage_conflicts: set[Pair] = set()
    for link in links:
        for left, right in combinations(link.members, 2):
            if left[0] == right[0]:
                continue
            pair = frozenset((left, right))
            if link.status == LINKED:
                accepted.add(pair)
            else:
                rejected[pair] = f"structure comparison unresolved: {link.reason}"
                if link.status == CHAINAGE_CONFLICT:
                    chainage_conflicts.add(pair)
    original_keys = {
        old.id: old.entity_key
        for old, new in zip(claims, rekeyed, strict=True)
        if old.entity_key != new.entity_key
    } if rekeyed is not None and rekeyed is not claims else {}
    return StructureMatches(frozenset(accepted), rejected, original_keys, frozenset(chainage_conflicts))


def matches_for(ctx: object, claims: tuple[Claim, ...]) -> StructureMatches:
    supplied = getattr(ctx, "structure_matches", None)
    if isinstance(supplied, StructureMatches):
        return supplied
    raw = list(claims)
    return comparison_matches(raw, link_structures(structures_of(raw), getattr(ctx, "document_lineage", None)))


def structures_of(claims: list[Claim]) -> list[Structure]:
    """One Structure per (document, key): the chainage and type claims of that key in that document."""
    chainages: dict[Member, set[Decimal]] = defaultdict(set)
    kinds: dict[Member, set[str]] = defaultdict(set)
    hints: dict[Member, set[str]] = defaultdict(set)
    descriptions: dict[Member, set[str]] = defaultdict(set)
    bases: dict[Member, set[Basis]] = defaultdict(set)
    table_locations: dict[Member, set[tuple[int, tuple[float, ...]] | tuple[str, str]]] = defaultdict(set)
    keys: set[Member] = set()
    for claim in claims:
        if claim.entity_type not in STRUCTURAL_ENTITIES or is_document_local(claim.entity_key):
            continue
        pair = (claim.anchor.doc_id, claim.entity_key)
        keys.add(pair)
        if claim.empty_state is not None:
            continue
        if claim.basis is not Basis.UNKNOWN:
            bases[pair].add(claim.basis)
        if claim.attribute == CHAINAGE_ATTRIBUTE and claim.chainage_m is not None:
            chainages[pair].add(claim.chainage_m)
            location = claim.anchor.location
            if claim.entity_type == ROW_ENTITY:
                if isinstance(location, PdfLocation) and location.bbox[0] < location.bbox[2]:
                    table_locations[pair].add((location.page, location.bbox))
                elif isinstance(location, SheetLocation):
                    table_locations[pair].add((location.sheet, location.cell))
        if claim.attribute in (TYPE_ATTRIBUTE, "item_type", "description"):
            label = " ".join((claim.value_text or claim.literal).casefold().split())
            if claim.attribute == "description" and label:
                code = pattern("structure_code_prefix").regex.match(label.upper())
                description = label[code.end():].strip(" -:,.") if code else label
                if description:
                    descriptions[pair].add(description)
            nouns = {m[1].casefold() for m in _TYPE_WORD.finditer(label)}
            if claim.attribute == TYPE_ATTRIBUTE and label:
                kinds[pair].add(next(iter(nouns)) if len(nouns) == 1 else label)
            elif len(nouns) == 1:
                hints[pair].update(nouns)
    out: list[Structure] = []
    for member in sorted(keys):
        places, types, known_bases = chainages[member], kinds[member] or hints[member], bases[member]
        labels = descriptions[member]
        out.append(Structure(
            *member,
            next(iter(places)) if len(places) == 1 else None,
            next(iter(types)) if len(types) == 1 else None,
            next(iter(known_bases)) if len(known_bases) == 1 else Basis.UNKNOWN,
            any(len(group) > 1 for group in (places, types, known_bases, labels, table_locations[member])),
            next(iter(labels)) if len(labels) == 1 else None,
        ))
    return out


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
        if item.code is not None:
            by_key[item.code].append(item)
        if item.chainage_m is not None:
            by_chainage[item.chainage_m].append(item)

    links: list[Link] = []
    used: set[tuple[str, str]] = set()
    blocked: set[Member] = set()

    for key, items in sorted(by_key.items()):
        docs = {item.doc_id for item in items}
        if len(items) < 2 or len(docs) < 2:
            continue
        chainages = {item.chainage_m for item in items if item.chainage_m is not None}
        types = {item.structure_type for item in items if item.structure_type}
        if len(items) != len(docs) or any(item.ambiguous for item in items) or len(types) > 1:
            members = tuple(sorted((item.doc_id, item.key) for item in items))
            links.append(Link(TYPE_CONFLICT if len(types) > 1 else AMBIGUOUS, (key,), tuple(sorted(docs)), None,
                              "same code has conflicting structure types or ambiguous source rows", members))
            blocked.update(members)
            continue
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
            blocked.update((item.doc_id, item.key) for item in items)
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

    excluded = used | blocked
    for chainage, items in sorted(by_chainage.items()):
        pending = [item for item in items if (item.doc_id, item.key) not in excluded]
        docs = {item.doc_id for item in pending}
        if len(pending) < 2 or len(docs) < 2:
            continue
        members = tuple(sorted((item.doc_id, item.key) for item in pending))
        types = {item.structure_type for item in pending if item.structure_type}
        reason = None
        source_docs = [item.doc_id for item in items if item.doc_id in docs]
        if len(source_docs) != len(docs) or any(item.ambiguous for item in pending):
            reason = "more than one eligible row at this chainage in a document"
        elif len({item.code for item in pending if item.code}) > 1:
            reason = "different explicit structure codes at the same chainage"
        elif any(item.structure_type is None for item in pending):
            reason = "structure type is missing on at least one row at this chainage"
        elif len(types) == 1 and (len({item.basis for item in pending}) != 1 or pending[0].basis is Basis.UNKNOWN):
            reason = "chainage basis is missing or differs across these rows"
        elif len(types) == 1 and len({item.description for item in pending if item.description}) > 1:
            reason = "source rows at this chainage have different descriptions"
        if reason:
            links.append(Link(AMBIGUOUS, tuple(sorted(item.key for item in pending)), tuple(sorted(docs)), chainage, reason, members))
            continue
        if len(types) > 1:
            links.append(
                Link(
                    TYPE_CONFLICT,
                    tuple(sorted(item.key for item in pending)),
                    tuple(sorted(docs)),
                    chainage,
                    "same chainage, different structure types: not linked",
                    members,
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
