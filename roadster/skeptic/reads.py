"""Corroborate each material value at its original document location."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass
from decimal import Decimal

from contracts.models import Claim, EmptyState, PdfLocation, SheetLocation

from roadster.ledger.stations import STATION_EQUATION
from roadster.ledger.units import source_unit, unit_key

Area = tuple[str, str, str, int | str, str]
Reading = tuple[str, Decimal | str]
RegionRead = Callable[[Claim], bool | None]


def _area(claim: Claim) -> Area:
    anchor = claim.anchor
    location = anchor.location
    if isinstance(location, SheetLocation):
        return (anchor.doc_id, anchor.revision, claim.attribute, location.sheet, location.cell)
    return (anchor.doc_id, anchor.revision, claim.attribute, location.page, "")


def _same_span(left: PdfLocation | SheetLocation, right: PdfLocation | SheetLocation) -> bool:
    if not isinstance(left, PdfLocation) or not isinstance(right, PdfLocation):
        return left == right
    ax, ay, bx, by = left.bbox
    cx, cy, dx, dy = right.bbox
    overlap = max(0, min(bx, dx) - max(ax, cx)) * max(0, min(by, dy) - max(ay, cy))
    union = (bx - ax) * (by - ay) + (dx - cx) * (dy - cy) - overlap
    # OCR engines place slightly different boxes around the same token. Empty boxes
    # and boxes that only touch or cover different amounts of the page cannot verify it.
    return overlap > 0 and overlap * 2 >= union


def _extractor(claim: Claim) -> str:
    method = claim.anchor.extractor.strip().casefold()
    if method in {"pdfplumber-text", "title-block"}:
        return "pdfplumber"
    return method


def _reading(claim: Claim) -> Reading | None:
    if claim.empty_state is EmptyState.NIL:
        return ("nil", "")
    if claim.empty_state is not None:
        return None
    if claim.attribute == STATION_EQUATION:
        if claim.chainage_m is None or claim.value_decimal is None:
            return None
        return (STATION_EQUATION, f"{claim.chainage_m.normalize()}={claim.value_decimal.normalize()}")
    if claim.chainage_m is not None:
        return ("m", claim.chainage_m)
    if claim.value_decimal is not None:
        unit = source_unit(claim)
        if unit is not None:
            return (unit.canonical, claim.value_decimal * unit.factor)
        return (unit_key(claim.unit), claim.value_decimal)
    words = " ".join((claim.value_text or "").casefold().split())
    return ("text", words) if words else None


def _source_claims(
    claims: Iterable[Claim], ledger: Mapping[str, Claim], seen: frozenset[str] = frozenset()
) -> Iterable[Claim | None]:
    for claim in claims:
        if claim.id in seen:
            yield None
        elif not claim.derived_from:
            yield claim
        else:
            path = seen | {claim.id}
            for claim_id in claim.derived_from:
                source = ledger.get(claim_id)
                if source is None:
                    yield None
                else:
                    yield from _source_claims((source,), ledger, path)


@dataclass(frozen=True)
class ReadEvidence:
    minimum: int
    disputed: bool = False
    unreadable: bool = False
    region_read: bool = False


class ReadIndex:
    def __init__(
        self,
        ledger: Mapping[str, Claim],
        material_ids: Iterable[str],
        region_reader: RegionRead | None = None,
    ) -> None:
        self.ledger = ledger
        self.region_reader = region_reader
        material = (ledger[cid] for cid in set(material_ids) if cid in ledger)
        areas = {_area(claim) for claim in _source_claims(material, ledger) if claim is not None}
        self.alternatives: dict[Area, list[Claim]] = defaultdict(list)
        if areas:
            for claim in ledger.values():
                if claim.derived_from:
                    continue
                area = _area(claim)
                if area in areas:
                    self.alternatives[area].append(claim)
        self.verified: dict[str, ReadEvidence] = {}
        self.region_reads: dict[str, bool | None] = {}

    def _verify(self, claim: Claim) -> ReadEvidence:
        if cached := self.verified.get(claim.id):
            return cached
        reading = _reading(claim)
        method = _extractor(claim)
        methods = {method} if reading is not None and method else set()
        disputed = False
        if methods:
            for other in self.alternatives.get(_area(claim), ()):
                reader = _extractor(other)
                if reader == method or not reader:
                    continue
                if not _same_span(claim.anchor.location, other.anchor.location):
                    continue
                alternate = _reading(other)
                if alternate is not None and alternate != reading:
                    disputed = True
                elif alternate == reading:
                    methods.add(reader)
        result = ReadEvidence(len(methods), disputed, claim.empty_state is EmptyState.UNREADABLE)
        self.verified[claim.id] = result
        return result

    def _read_region(self, claim: Claim, evidence: ReadEvidence, *, reread: bool) -> ReadEvidence:
        if (
            self.region_reader is None
            or evidence.minimum != 1
            or evidence.disputed
            or _extractor(claim) != "pdfplumber"
        ):
            return evidence
        if reread and claim.id not in self.region_reads:
            self.region_reads[claim.id] = self.region_reader(claim)
        result = self.region_reads.get(claim.id)
        if result is None:
            return evidence
        return ReadEvidence(2 if result else 1, disputed=not result, region_read=True)

    def for_claims(self, claims: Sequence[Claim], *, reread: bool = False) -> ReadEvidence:
        evidence = []
        for source in _source_claims(claims, self.ledger):
            read = self._verify(source) if source is not None else ReadEvidence(0, unreadable=True)
            if source is not None:
                read = self._read_region(source, read, reread=reread)
            evidence.append(read)
        return ReadEvidence(
            min((read.minimum for read in evidence), default=0),
            any(read.disputed for read in evidence),
            any(read.unreadable for read in evidence),
            any(read.region_read for read in evidence),
        )
