"""Finding rule ids mapped to manifest defect families and hard-negative twins.

A finding is attributed to a family by its `rule_id` through the tables below. The
finding's own `family` field is used only when it already carries a manifest code
(D01-D20 or H01-H07) and its `rule_id` is not in either table. A rule missing from the
tables and without a manifest code is not scored;
it is listed in the scoreboard's `unmapped_rules` so the gap stays visible.

A finding matches a manifest defect when the document id and page agree, or the sheet
and cell agree, between one of its evidence locations and one of the defect's anchors.
"""

from __future__ import annotations

import re
from typing import Any

FAMILY_CODE = re.compile(r"^[DH]\d{2}$")

RULE_FAMILY: dict[str, str | None] = {
    "ARITH-LINE-AMOUNT": "D01",  # line amount differs from quantity x rate
    "ARITH-TOTAL": "D01",  # total differs from the sum of its components
    "PREC-NUMERAL-WORDS": "D02",  # amount in figures differs from amount in words
    "PREC-AMBIGUOUS": None,  # precedence abstention, not a defect family
    "CHAINAGE-TRANSPOSE": "D03",  # chainage digits transposed between documents
    "CONS-TRANSPOSITION": "D03",  # consistency engine: transposed chainage across documents
    "CHAINAGE-LIMITS": "D04",  # chainage outside the project limits
    "FLY-01": "D04",  # flyover marker chainage beyond the limits
    "BASIS-MIX": "D05",  # existing chainage used in a design table
    "ATTR-DRIFT": "D06",  # span arrangement or width differs between documents
    "CONS-ATTRIBUTE-DRIFT": "D06",  # consistency engine: attribute differs between documents
    "COUNT-MISMATCH": "D07",  # stated structure total differs from the schedule
    "STRUCTURE-MISSING": "D08",  # scheduled structure absent from the report
    "CONS-STRUCTURE-ABSENT": "D08",  # consistency engine: scheduled structure absent
    "STRUCTURE-EXTRA": "D09",  # reported structure no schedule proposes
    "EDITION-CITATION": "D10",  # same code cited in two editions
    "BOQ-DUPLICATE": "D12",  # same item billed twice
    "BOQ-UNIT": "D13",  # same item code billed in two units
    "BOQ-QTY-AREA": "D14",  # billed area differs from length x width
    "IDENTITY-MISMATCH": "D15",  # project identity differs between documents
    "SHEET-GAP": "D16",  # page sequence gap in the report footer
    "SLIDE-EMPTY": "D16",  # slide with a title frame and no body content
    "WORKBOOK-ERROR-CELL": "D17",  # error value feeding a computed amount
    "WORKBOOK-HARDCODE": "D17",  # hard-coded subtotal over its components
    "TCS-GAP": "D18",  # traffic control section interval gap
    "TCS-OVERLAP": "D18",  # traffic control section interval overlap
    "CHAIN-SPAN-GAP": "D18",  # consecutive span interval gap (traffic control sections)
    "CHAIN-SPAN-OVERLAP": "D18",  # consecutive span interval overlap (traffic control sections)
    "KMZ-SPACING": "D19",  # KMZ marker chainage differs from the schedule
    "DERIVATION-CHAIN": "D20",  # derived length differs from its limits
}

RULE_HARD_NEGATIVE: dict[str, str] = {
    "ARITH-LINE-AMOUNT": "H02",  # rounding-only difference fired as arithmetic
    "CHAINAGE-TRANSPOSE": "H01",  # station-equation difference fired as transposition
    "FLY-01": "H01",  # station-equation difference fired as a limit breach
    "ATTR-DRIFT": "H04",  # deck width fired as carriageway width drift
    "EDITION-CITATION": "H05",  # governing older edition fired as a citation error
    "STRUCTURE-MISSING": "H06",  # explicit NIL table fired as a missing structure
    "BOQ-DUPLICATE": "H03",  # subtotal or carried-forward line fired as duplicate
    "BOQ-QTY-AREA": "H04",  # deck width fired as an area error
}


def families_of(finding: dict[str, Any]) -> tuple[str | None, str | None]:
    """Return (defect family, hard-negative family) for one finding."""
    rule = finding.get("rule_id")
    if rule in RULE_FAMILY or rule in RULE_HARD_NEGATIVE:
        return RULE_FAMILY.get(rule), RULE_HARD_NEGATIVE.get(rule)
    code = str(finding.get("family", ""))
    if FAMILY_CODE.match(code):
        return (code, None) if code.startswith("D") else (None, code)
    return None, None


def overlaps(finding: dict[str, Any], anchors: list[dict[str, Any]]) -> bool:
    """True when an evidence location of the finding hits one of the anchors."""
    for evidence in finding.get("evidence_pair") or []:
        loc = evidence.get("location") or {}
        for anchor in anchors:
            if evidence.get("doc_id") != anchor.get("doc_id"):
                continue
            aloc = anchor.get("location") or {}
            if loc.get("sheet") and loc.get("cell") and aloc.get("sheet") and aloc.get("cell"):
                if (loc["sheet"], loc["cell"]) == (aloc["sheet"], aloc["cell"]):
                    return True
            elif loc.get("page") is not None and loc.get("page") == aloc.get("page"):
                return True
    return False
