"""Cross-document consistency on the chainage spine (length, count, attribute drift).

Basis-aware: an EXISTING chainage and a DESIGN chainage that differ are a legitimate difference
(station equation), so they are silent. Equal values across the two bases are a basis-mixing
finding. Counts and citations are compared against the majority value, and abstain on a tie.
Emits Candidates only.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from datetime import date
from decimal import Decimal
from itertools import combinations

from contracts.models import Basis, Candidate, Claim, EmptyState, Mode, Provision
from contracts.protocols import RunContext, register_engine

from roadster.ledger.keys import LOCAL_ROW_ATTRIBUTES, is_document_local
from roadster.ledger.stations import STATION_EQUATION, STATION_MISMATCH
from roadster.ledger.units import values_differ
from roadster.match.structure_links import STRUCTURAL_ENTITIES, StructureMatches, matches_for
from roadster.pipeline.engines import record_abstention
from roadster.registry.edition import find_citations, in_force_on

RULE_BASIS = "BASIS-MIX"
RULE_TRANSPOSITION = "ATTR-DRIFT"
RULE_CHAINAGE = "ATTR-DRIFT"
RULE_MISSING = "COUNT-MISMATCH"
RULE_COUNT = "COUNT-MISMATCH"
RULE_EDITION = "EDITION-CITE"
RULE_DRIFT = "ATTR-DRIFT"

CHAINAGE_ATTRS = frozenset({"chainage", "kmz_marker"})
COUNT_ATTRS = frozenset({"structure_count"})
EDITION_ATTRS = frozenset({"edition_citation"})
DRIFT_EXCLUDED_ATTRIBUTES = CHAINAGE_ATTRS | COUNT_ATTRS | EDITION_ATTRS | LOCAL_ROW_ATTRIBUTES
_EDITION = re.compile(r"^(?P<standard>.+?)-(?P<year>\d{4})$")


def _value(claim: Claim) -> Decimal | str | None:
    if claim.chainage_m is not None:
        return claim.chainage_m
    if claim.value_decimal is not None:
        return claim.value_decimal
    if claim.value_text is None:
        return None
    text = " ".join(claim.value_text.split()).lower()
    return text or None


def _candidate(rule_id: str, claims: list[Claim], reason: str, mode: Mode) -> Candidate:
    return Candidate(
        rule_id=rule_id,
        family=rule_id,
        claim_ids=[claim.id for claim in claims],
        reason_code=reason,
        mode=mode,
    )


def _basis_differs(left: Claim, right: Claim) -> bool:
    return {left.basis, right.basis} == {Basis.DESIGN, Basis.EXISTING}


def _integer_digits(claim: Claim) -> list[str]:
    assert claim.chainage_m is not None
    return sorted(str(int(claim.chainage_m)))


def _chainage_pairs(
    claims: tuple[Claim, ...], mode: Mode, lineage: dict[str, str], matches: StructureMatches
) -> list[Candidate]:
    by_key: dict[str, list[Claim]] = defaultdict(list)
    stations: dict[tuple[str, Decimal], list[Claim]] = defaultdict(list)
    for claim in claims:
        if claim.attribute == STATION_EQUATION and claim.chainage_m is not None:
            stations[(claim.anchor.doc_id, claim.chainage_m)].append(claim)
        if (
            claim.attribute in CHAINAGE_ATTRS
            and claim.chainage_m is not None
            and not is_document_local(claim.entity_key)
        ):
            by_key[claim.entity_key].append(claim)

    out: list[Candidate] = []
    for key in sorted(by_key):
        for left, right in combinations(by_key[key], 2):
            if left.anchor.doc_id == right.anchor.doc_id:
                continue
            if lineage and lineage.get(left.anchor.doc_id) and lineage.get(left.anchor.doc_id) == lineage.get(right.anchor.doc_id):
                continue
            equal = left.chainage_m == right.chainage_m
            if _basis_differs(left, right):
                existing, design = (left, right) if left.basis is Basis.EXISTING else (right, left)
                assert existing.chainage_m is not None
                point = existing.chainage_m
                equations = (
                    stations.get((design.anchor.doc_id, point), [])
                    + stations.get((existing.anchor.doc_id, point), [])
                )
                if equations:
                    evidence = (existing.id, design.id, *(equation.id for equation in equations))
                    expected = {equation.value_decimal for equation in equations}
                    if len(expected) != 1 or None in expected or any(e.empty_state is not None for e in equations):
                        record_abstention(RULE_BASIS, "station equations at this location disagree or are unreadable", evidence)
                    elif reason := matches.abstention(existing, design, station_equation=True):
                        record_abstention(RULE_BASIS, reason, evidence)
                    elif design.chainage_m not in expected:
                        out.append(_candidate(RULE_BASIS, [existing, design, equations[0]], STATION_MISMATCH, mode))
                    continue
                if not equal and not matches.abstention(existing, design, station_equation=True):
                    record_abstention(
                        RULE_BASIS, "no station equation links the existing and design chainages at this location",
                        (existing.id, design.id),
                    )
                if equal:
                    if reason := matches.abstention(left, right):
                        record_abstention(RULE_BASIS, reason, (left.id, right.id))
                        continue
                    out.append(
                        _candidate(
                            RULE_BASIS,
                            [left, right],
                            "EXISTING CHAINAGE LOCATED IN DESIGN TABLE",
                            mode,
                        )
                    )
                continue
            if equal:
                continue
            if not values_differ(left, right, left.chainage_m, right.chainage_m):
                continue
            if reason := matches.abstention(left, right):
                record_abstention(RULE_CHAINAGE, reason, (left.id, right.id))
                continue
            if _integer_digits(left) == _integer_digits(right):
                out.append(
                    _candidate(
                        RULE_TRANSPOSITION, [left, right], "CHAINAGE DIGITS TRANSPOSED", mode
                    )
                )
            else:
                out.append(
                    _candidate(
                        RULE_CHAINAGE, [left, right], "CHAINAGE DIFFERS ACROSS DOCUMENTS", mode
                    )
                )
    return out


def _structure_sets(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    per_doc: dict[str, dict[str, Claim]] = defaultdict(dict)
    for claim in claims:
        if (
            claim.attribute == "chainage"
            and claim.entity_type == "STRUCTURE"
            and claim.basis is Basis.DESIGN
            and claim.chainage_m is not None
        ):
            per_doc[claim.anchor.doc_id].setdefault(claim.entity_key, claim)

    out: list[Candidate] = []
    for doc_a, doc_b in combinations(sorted(per_doc), 2):
        only_a = per_doc[doc_a].keys() - per_doc[doc_b].keys()
        only_b = per_doc[doc_b].keys() - per_doc[doc_a].keys()
        for key in sorted(only_a):
            out.append(
                _candidate(
                    RULE_MISSING, [per_doc[doc_a][key]], f"STRUCTURE ABSENT FROM {doc_b}", mode
                )
            )
        for key in sorted(only_b):
            out.append(
                _candidate(
                    RULE_MISSING, [per_doc[doc_b][key]], f"STRUCTURE ABSENT FROM {doc_a}", mode
                )
            )
    return out


def _count_value(claim: Claim) -> Decimal | str | None:
    if claim.empty_state is EmptyState.NIL:
        return Decimal(0)
    return _value(claim)


def _counts(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    out: list[Candidate] = []
    items = [c for c in claims if c.attribute in COUNT_ATTRS and _count_value(c) is not None]
    if len(items) < 2:
        return out
    ranked = Counter(_count_value(c) for c in items).most_common()
    top_count = ranked[0][1]
    if sum(1 for _, n in ranked if n == top_count) > 1:
        # No majority: abstain and let precedence decide, but say so rather than skip silently.
        record_abstention(
            RULE_COUNT,
            "structure counts tie; no majority count to compare against",
            [claim.id for claim in items],
        )
        return out
    majority = ranked[0][0]
    anchor = next(c for c in items if _count_value(c) == majority)
    for claim in items:
        if _count_value(claim) != majority:
            out.append(
                _candidate(
                    RULE_COUNT, [claim, anchor], "STRUCTURE COUNT DIFFERS FROM MAJORITY", mode
                )
            )
    return out


def _editions_in_force(provisions: tuple[Provision, ...], bid_date: date) -> dict[str, set[int]]:
    years: dict[str, set[int]] = defaultdict(set)
    for provision in provisions:
        if in_force_on(provision, bid_date):
            for citation in find_citations(provision.citation):
                years[citation.key].add(citation.year)
    return years


def _editions(
    claims: tuple[Claim, ...],
    provisions: tuple[Provision, ...],
    bid_date: date | None,
    mode: Mode,
) -> list[Candidate]:
    items = [c for c in claims if c.attribute == "edition_citation" and c.value_text]
    in_force = None if bid_date is None else _editions_in_force(provisions, bid_date)
    out: list[Candidate] = []
    for left, right in combinations(items, 2):
        if left.anchor.doc_id == right.anchor.doc_id:
            continue
        match_left = _EDITION.match((left.value_text or "").strip().upper())
        match_right = _EDITION.match((right.value_text or "").strip().upper())
        if not match_left or not match_right:
            continue
        if (
            match_left["standard"] == match_right["standard"]
            and match_left["year"] != match_right["year"]
        ):
            if bid_date is None:
                record_abstention(
                    RULE_EDITION, "no bid date; edition citation not compared", [left.id, right.id]
                )
                continue
            if in_force is not None:
                # Both editions must have been in force at the bid date; otherwise the
                # difference is a later or superseded edition, and this engine abstains.
                both = {int(match_left["year"]), int(match_right["year"])}
                missing = sorted(both - in_force.get(match_left["standard"], set()))
                if missing:
                    years = ", ".join(str(year) for year in missing)
                    record_abstention(
                        RULE_EDITION,
                        f"no provision in force for {match_left['standard']} in {years}",
                        [left.id, right.id],
                    )
                    continue
            out.append(
                _candidate(
                    RULE_EDITION, [left, right], "SAME STANDARD CITED IN DIFFERENT EDITIONS", mode
                )
            )
    return out


def _descriptions(claims: tuple[Claim, ...]) -> dict[tuple[str, str], str]:
    """The row description a chainage-keyed entity carries in one document (P3-23)."""

    written: dict[tuple[str, str], str] = {}
    for claim in claims:
        if claim.attribute != "description":
            continue
        text = claim.value_text if claim.value_text is not None else claim.literal
        text = " ".join(str(text).split()).lower()
        if text:
            written.setdefault((claim.anchor.doc_id, claim.entity_key), text)
    return written


def _different_items(left: Claim, right: Claim, descriptions: dict[tuple[str, str], str]) -> bool:
    """True when both documents describe the same key, and the descriptions disagree.

    A chainage key says two rows at one location are the same entity. Two rows at one chainage
    in different documents can still be different items (a culvert and a bridge); their
    descriptions then differ and no drift is reported.
    """

    left_text = descriptions.get((left.anchor.doc_id, left.entity_key))
    right_text = descriptions.get((right.anchor.doc_id, right.entity_key))
    if left_text is None or right_text is None:
        return False
    return left_text != right_text


def _attribute_drift(
    claims: tuple[Claim, ...], mode: Mode, lineage: dict[str, str], matches: StructureMatches
) -> list[Candidate]:
    groups: dict[tuple[str, str], list[Claim]] = defaultdict(list)
    for claim in claims:
        if claim.attribute in DRIFT_EXCLUDED_ATTRIBUTES or is_document_local(claim.entity_key):
            continue
        if _value(claim) is None:
            continue
        groups[(claim.entity_key, claim.attribute)].append(claim)

    descriptions = _descriptions(claims)
    out: list[Candidate] = []
    for key in sorted(groups):
        for left, right in combinations(groups[key], 2):
            if left.anchor.doc_id == right.anchor.doc_id or _basis_differs(left, right):
                continue
            if lineage and lineage.get(left.anchor.doc_id) and lineage.get(left.anchor.doc_id) == lineage.get(right.anchor.doc_id):
                continue
            if values_differ(left, right, _value(left), _value(right)):
                if reason := matches.abstention(left, right):
                    record_abstention(RULE_DRIFT, reason, (left.id, right.id))
                    continue
                if left.entity_type not in STRUCTURAL_ENTITIES and _different_items(left, right, descriptions):
                    continue
                out.append(
                    _candidate(
                        RULE_DRIFT,
                        [left, right],
                        f"{key[1].upper()} DIFFERS ACROSS DOCUMENTS",
                        mode,
                    )
                )
    return out


def _mode(ctx: RunContext) -> Mode:
    return ctx.mode


@register_engine("consistency", (RULE_BASIS, RULE_DRIFT, RULE_COUNT, RULE_EDITION))
class Consistency:
    def run(self, ctx: RunContext) -> list[Candidate]:
        mode = _mode(ctx)
        claims = tuple(ctx.claims)
        lineage = getattr(ctx, "document_lineage", {}) or {}
        matches = matches_for(ctx, claims)
        return [
            *_chainage_pairs(claims, mode, lineage, matches),
            *_structure_sets(claims, mode),
            *_counts(claims, mode),
            *_editions(claims, tuple(ctx.provisions), ctx.bid_date, mode),
            *_attribute_drift(claims, mode, lineage, matches),
        ]


engine = Consistency()
