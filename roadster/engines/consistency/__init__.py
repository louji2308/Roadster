"""Cross-document consistency on the chainage spine (length, count, attribute drift).

Basis-aware: an EXISTING chainage and a DESIGN chainage that differ are a legitimate difference
(station equation), so they are silent. Equal values across the two bases are a basis-mixing
finding. Counts and citations are compared against the majority value, and abstain on a tie.
Emits Candidates only.
"""

from __future__ import annotations

import re
from collections import Counter, defaultdict
from decimal import Decimal
from itertools import combinations

from contracts.models import Basis, Candidate, Claim, Mode
from contracts.protocols import RunContext, register_engine

FAMILY = "consistency"
RULE_BASIS = "CONS-BASIS-MIXING"
RULE_TRANSPOSITION = "CONS-TRANSPOSITION"
RULE_CHAINAGE = "CONS-CHAINAGE-MISMATCH"
RULE_MISSING = "CONS-STRUCTURE-ABSENT"
RULE_COUNT = "CONS-COUNT-MISMATCH"
RULE_EDITION = "CONS-EDITION-MISMATCH"
RULE_DRIFT = "CONS-ATTRIBUTE-DRIFT"

CHAINAGE_ATTRS = frozenset({"chainage", "kmz_marker"})
COUNT_ATTRS = frozenset({"structure_count"})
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
        family=FAMILY,
        claim_ids=[claim.id for claim in claims],
        reason_code=reason,
        mode=mode,
    )


def _basis_differs(left: Claim, right: Claim) -> bool:
    return {left.basis, right.basis} == {Basis.DESIGN, Basis.EXISTING}


def _integer_digits(claim: Claim) -> list[str]:
    assert claim.chainage_m is not None
    return sorted(str(int(claim.chainage_m)))


def _chainage_pairs(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    by_key: dict[str, list[Claim]] = defaultdict(list)
    for claim in claims:
        if claim.attribute in CHAINAGE_ATTRS and claim.chainage_m is not None:
            by_key[claim.entity_key].append(claim)

    out: list[Candidate] = []
    for key in sorted(by_key):
        for left, right in combinations(by_key[key], 2):
            if left.anchor.doc_id == right.anchor.doc_id:
                continue
            equal = left.chainage_m == right.chainage_m
            if _basis_differs(left, right):
                if equal:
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


def _counts(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    out: list[Candidate] = []
    items = [c for c in claims if c.attribute in COUNT_ATTRS and _value(c) is not None]
    if len(items) < 2:
        return out
    ranked = Counter(_value(c) for c in items).most_common()
    top_count = ranked[0][1]
    if sum(1 for _, n in ranked if n == top_count) > 1:
        return out  # no majority: abstain and let precedence decide
    majority = ranked[0][0]
    anchor = next(c for c in items if _value(c) == majority)
    for claim in items:
        if _value(claim) != majority:
            out.append(
                _candidate(
                    RULE_COUNT, [claim, anchor], "STRUCTURE COUNT DIFFERS FROM MAJORITY", mode
                )
            )
    return out


def _editions(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    items = [c for c in claims if c.attribute == "edition_citation" and c.value_text]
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
            out.append(
                _candidate(
                    RULE_EDITION, [left, right], "SAME STANDARD CITED IN DIFFERENT EDITIONS", mode
                )
            )
    return out


def _attribute_drift(claims: tuple[Claim, ...], mode: Mode) -> list[Candidate]:
    groups: dict[tuple[str, str], list[Claim]] = defaultdict(list)
    for claim in claims:
        if claim.attribute in CHAINAGE_ATTRS or claim.attribute in COUNT_ATTRS:
            continue
        if _value(claim) is None:
            continue
        groups[(claim.entity_key, claim.attribute)].append(claim)

    out: list[Candidate] = []
    for key in sorted(groups):
        for left, right in combinations(groups[key], 2):
            if left.anchor.doc_id == right.anchor.doc_id or _basis_differs(left, right):
                continue
            if _value(left) != _value(right):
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
    # RunContext carries no mode yet; default to SYNTHETIC so an unlabelled run is never shown as real.
    return getattr(ctx, "mode", Mode.SYNTHETIC)


@register_engine("consistency", (FAMILY,))
class Consistency:
    def run(self, ctx: RunContext) -> list[Candidate]:
        mode = _mode(ctx)
        claims = tuple(ctx.claims)
        return [
            *_chainage_pairs(claims, mode),
            *_structure_sets(claims, mode),
            *_counts(claims, mode),
            *_editions(claims, mode),
            *_attribute_drift(claims, mode),
        ]


engine = Consistency()
