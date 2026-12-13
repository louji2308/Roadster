from __future__ import annotations

import re

from contracts.models import Candidate
from contracts.protocols import RunContext, register_engine

from roadster.ledger.references import DOCUMENT_LOCAL, LABEL, TARGET_ATTRIBUTES, reference_key
from roadster.pipeline.engines import record_abstention

RULE = "XREF-DANGLING"
_LABEL = re.compile(LABEL, re.IGNORECASE)


@register_engine("xref", (RULE,))
class XrefEngine:
    def run(self, ctx: RunContext) -> list[Candidate]:
        targets = set()
        attributes = set(TARGET_ATTRIBUTES.values())
        for claim in ctx.claims:
            if claim.attribute not in attributes or not claim.value_text:
                continue
            label = _LABEL.fullmatch(claim.value_text.strip())
            if label:
                kind = label["kind"].casefold()
                scope = claim.anchor.doc_id if kind in DOCUMENT_LOCAL else None
                targets.add((scope, reference_key(kind, label["number"])))
            elif claim.attribute == "drawing_number":
                targets.add((None, reference_key("drawing", claim.value_text.strip())))
        unresolved: dict[tuple[str | None, str], list[str]] = {}
        for claim in ctx.claims:
            if claim.attribute != "cross_reference" or not claim.value_text:
                continue
            match = _LABEL.fullmatch(claim.value_text.strip())
            if not match:
                continue
            kind = match["kind"].casefold()
            target = (claim.anchor.doc_id if kind in DOCUMENT_LOCAL else None, reference_key(kind, match["number"]))
            if target not in targets:
                unresolved.setdefault(target, []).append(claim.id)
        for (_, reference), ids in unresolved.items():
            record_abstention(
                RULE, f"reference {reference} could not be resolved in the extracted captions and titles", ids
            )
        return []


engine = XrefEngine()
