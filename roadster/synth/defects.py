"""Defect families and hard negatives for the synthetic package.

Family list mirrors ``docs/IMPLEMENTATION_PLAN.md`` Appendix A (``contracts/defects.yaml``
is not present yet). Each instance names the anchors a detector must compare so the
manifest can point a test at real cells. Hard negatives carry ``must_stay_silent`` and
no expected verdict.
"""

from __future__ import annotations

from dataclasses import dataclass

# Document identifiers used by the renderers and the manifest.
SCH_A = "SCH_A"
SCH_B = "SCH_B"
SCH_C = "SCH_C"
SCH_D = "SCH_D"
TCS = "TCS"
REPORT = "REPORT"
BOQ = "BOQ"
CURVE = "CURVE"
KMZ = "KMZ"
SLIDES = "SLIDES"
DRAWING = "DRAWING"

DOC_TITLES: dict[str, str] = {
    SCH_A: "Schedule A - Existing site facts",
    SCH_B: "Schedule B - Proposed works",
    SCH_C: "Schedule C - Facilities",
    SCH_D: "Schedule D - Standards and deviations",
    TCS: "Traffic control section schedule",
    REPORT: "DPR Volume I - Report",
    BOQ: "Cost workbook",
    CURVE: "Curve workbook",
    KMZ: "KMZ alignment markers",
    SLIDES: "DPR presentation deck",
    DRAWING: "Drawing-lite general arrangement",
}

DOC_TYPES: dict[str, str] = {
    SCH_A: "SCHEDULE_A",
    SCH_B: "SCHEDULE_B",
    SCH_C: "SCHEDULE_C",
    SCH_D: "SCHEDULE_D",
    TCS: "TCS_SCHEDULE",
    REPORT: "REPORT",
    BOQ: "COST_WORKBOOK",
    CURVE: "CURVE_WORKBOOK",
    KMZ: "KMZ",
    SLIDES: "SLIDES",
    DRAWING: "DRAWING",
}

#: Family, expected verdict and severity of every injected defect. The severity is the
#: fixture's expectation, not a policy output; policy stays in ``policy/severity.yaml``.
FAMILIES: dict[str, tuple[str, str, str]] = {
    "D01": ("Arithmetic/total error", "CONFLICT", "MAJOR"),
    "D02": ("Numerals not equal to words", "CONFLICT", "MINOR"),
    "D03": ("Chainage transposition", "CONFLICT", "MAJOR"),
    "D04": ("Chainage outside project limits", "CONFLICT", "MAJOR"),
    "D05": ("Basis mixing (existing vs design)", "CONFLICT", "MAJOR"),
    "D06": ("Attribute drift (span arrangement, width)", "CONFLICT", "MAJOR"),
    "D07": ("Count mismatch", "CONFLICT", "MAJOR"),
    "D08": ("Missing structure", "CONFLICT", "MAJOR"),
    "D09": ("Extra structure", "CONFLICT", "MINOR"),
    "D10": ("Inconsistent edition citation", "CONFLICT", "MINOR"),
    "D11": ("Code-limit violation (rule cards)", "NON_COMPLIANT", "MAJOR"),
    "D12": ("BOQ duplicate", "CONFLICT", "MAJOR"),
    "D13": ("BOQ unit error", "CONFLICT", "MAJOR"),
    "D14": ("BOQ quantity vs length", "CONFLICT", "MAJOR"),
    "D15": ("Project-identity mismatch", "CONFLICT", "CRITICAL"),
    "D16": ("Sheet gap / empty slide", "CONFLICT", "MINOR"),
    "D17": ("Workbook error cell / hard-coded override", "CONFLICT", "MAJOR"),
    "D18": ("TCS interval gap/overlap", "CONFLICT", "MAJOR"),
    "D19": ("KMZ marker spacing vs chainage", "CONFLICT", "MINOR"),
    "D20": ("Derivation-chain mismatch", "CONFLICT", "MAJOR"),
}

HARD_NEGATIVES: dict[str, str] = {
    "H01": "Existing vs design chainage difference explained by station equation",
    "H02": "Difference fully explained by Clause 1.3 rounding",
    "H03": "Subtotal / carried-forward line mistaken for duplicate",
    "H04": "Different width or length definition (deck vs carriageway)",
    "H05": "Older edition cited where it governed at the bid date",
    "H06": "Explicit NIL table (not missing)",
    "H07": "Schedule D deviation overriding the general standard",
}


@dataclass(frozen=True)
class EvidenceRef:
    """Points at one rendered anchor by document, entity key and attribute."""

    doc_id: str
    entity_key: str
    attribute: str


@dataclass(frozen=True)
class DefectInstance:
    id: str
    family: str
    title: str
    evidence: tuple[EvidenceRef, ...]
    note: str
    expected_verdict: str | None = None
    expected_severity: str | None = None
    must_stay_silent: bool = False


def _instances() -> tuple[DefectInstance, ...]:
    def defect(
        cid: str, family: str, evidence: tuple[EvidenceRef, ...], note: str
    ) -> DefectInstance:
        _, verdict, severity = FAMILIES[family]
        return DefectInstance(
            id=cid,
            family=family,
            title=FAMILIES[family][0],
            evidence=evidence,
            note=note,
            expected_verdict=verdict,
            expected_severity=severity,
        )

    def negative(nid: str, evidence: tuple[EvidenceRef, ...], note: str) -> DefectInstance:
        family = nid.split("-")[0]
        return DefectInstance(
            id=nid,
            family=family,
            title=HARD_NEGATIVES[family],
            evidence=evidence,
            note=note,
            must_stay_silent=True,
        )

    return (
        defect(
            "D01-01",
            "D01",
            (
                EvidenceRef(BOQ, "RCC-M30#1", "boq_quantity"),
                EvidenceRef(BOQ, "RCC-M30#1", "boq_rate"),
                EvidenceRef(BOQ, "RCC-M30#1", "boq_amount"),
            ),
            "Quantity x rate = 4349700.00 but the amount cell states 4394700.00.",
        ),
        defect(
            "D02-01",
            "D02",
            (
                EvidenceRef(REPORT, "COST", "cost_in_words"),
                EvidenceRef(REPORT, "COST", "cost_in_figures"),
            ),
            "Words say three crore fifty lakh; figures say 3,80,00,000.",
        ),
        defect(
            "D03-01",
            "D03",
            (
                EvidenceRef(SCH_B, "BR-03", "chainage"),
                EvidenceRef(REPORT, "BR-03", "chainage"),
            ),
            "Schedule B 6+800; report transposes the digits to 8+600.",
        ),
        defect(
            "D04-01",
            "D04",
            (
                EvidenceRef(SCH_B, "FLY-01", "chainage"),
                EvidenceRef(SCH_B, "PROJECT", "chainage_limits"),
            ),
            "FLY-01 at 12+900 lies beyond the 0+000 to 12+000 project limits.",
        ),
        defect(
            "D05-01",
            "D05",
            (
                EvidenceRef(SCH_A, "BR-02", "chainage"),
                EvidenceRef(REPORT, "BR-02", "chainage"),
            ),
            "Report locates BR-02 by its existing chainage 5+150 in a design table.",
        ),
        defect(
            "D06-01",
            "D06",
            (
                EvidenceRef(SCH_B, "BR-03", "carriageway_width"),
                EvidenceRef(REPORT, "BR-03", "carriageway_width"),
            ),
            "Carriageway 7.50 m in Schedule B, 10.50 m in the report.",
        ),
        defect(
            "D06-02",
            "D06",
            (
                EvidenceRef(SCH_B, "BR-04", "span_arrangement"),
                EvidenceRef(REPORT, "BR-04", "span_arrangement"),
            ),
            "Span arrangement 4 x 20 m in Schedule B, 5 x 20 m in the report.",
        ),
        defect(
            "D07-01",
            "D07",
            (
                EvidenceRef(SCH_B, "PROJECT", "structure_count"),
                EvidenceRef(REPORT, "SUMMARY", "structure_count"),
            ),
            "Schedule B totals 25 structures; the report summary states 24.",
        ),
        defect(
            "D08-01",
            "D08",
            (
                EvidenceRef(SCH_B, "CD-04", "chainage"),
                EvidenceRef(REPORT, "TABLE6", "structure_count"),
            ),
            "CD-04 appears in Schedule B but not in the report structures table.",
        ),
        defect(
            "D09-01",
            "D09",
            (
                EvidenceRef(REPORT, "BR-07", "chainage"),
                EvidenceRef(SCH_B, "PROJECT", "structure_count"),
            ),
            "The report table lists BR-07, which no schedule proposes.",
        ),
        defect(
            "D10-01",
            "D10",
            (
                EvidenceRef(SCH_D, "DEV-02", "edition_citation"),
                EvidenceRef(REPORT, "CH6", "edition_citation"),
            ),
            "Schedule D cites IRC:112-2011; report Chapter 6 cites IRC:112-2020.",
        ),
        defect(
            "D12-01",
            "D12",
            (
                EvidenceRef(BOQ, "RCC-M30#1", "boq_item_code"),
                EvidenceRef(BOQ, "RCC-M30#2", "boq_item_code"),
            ),
            "Item RCC-M30 is billed twice with identical quantity and rate.",
        ),
        defect(
            "D13-01",
            "D13",
            (
                EvidenceRef(BOQ, "WMM-01#1", "boq_unit"),
                EvidenceRef(BOQ, "WMM-01#2", "boq_unit"),
            ),
            "The same item code is billed once in SQM and once in CUM.",
        ),
        defect(
            "D14-01",
            "D14",
            (
                EvidenceRef(BOQ, "WMM-01#1", "boq_length"),
                EvidenceRef(BOQ, "WMM-01#1", "boq_quantity"),
            ),
            "Length 1250.00 m x 7.50 m needs 9375.00 SQM; 9000.00 is billed.",
        ),
        defect(
            "D15-01",
            "D15",
            (
                EvidenceRef(REPORT, "COVER", "project_identity"),
                EvidenceRef(SCH_B, "COVER", "project_identity"),
            ),
            "Report cover says NH-048 / Testpur-Bypur Bypass; schedules say NH-000.",
        ),
        defect(
            "D16-01",
            "D16",
            (
                EvidenceRef(REPORT, "PAGE-07", "page_number"),
                EvidenceRef(REPORT, "PAGE-08", "page_number"),
            ),
            "Report footer jumps from page 7 to page 9 of 18.",
        ),
        defect(
            "D16-02",
            "D16",
            (EvidenceRef(SLIDES, "S4", "slide_content"),),
            "Slide 4 carries a title frame but no body content.",
        ),
        defect(
            "D17-01",
            "D17",
            (
                EvidenceRef(BOQ, "DR-01", "boq_rate"),
                EvidenceRef(BOQ, "DR-01", "boq_amount"),
            ),
            "Rate cell holds #REF! so the amount cannot be recomputed.",
        ),
        defect(
            "D17-02",
            "D17",
            (
                EvidenceRef(BOQ, "SUB-TOTAL", "boq_amount"),
                EvidenceRef(BOQ, "EW-01#1", "boq_amount"),
            ),
            "Sub total is hard-coded 100.00 above the sum of its components.",
        ),
        defect(
            "D18-01",
            "D18",
            (
                EvidenceRef(TCS, "TCS-02", "tcs_to"),
                EvidenceRef(TCS, "TCS-03", "tcs_from"),
            ),
            "A 500 m reach between 4+500 and 5+000 has no surface interval.",
        ),
        defect(
            "D18-02",
            "D18",
            (
                EvidenceRef(TCS, "TCS-03", "tcs_to"),
                EvidenceRef(TCS, "TCS-04", "tcs_from"),
            ),
            "Intervals 5+000-7+500 and 7+000-9+000 overlap by 500 m.",
        ),
        defect(
            "D19-01",
            "D19",
            (
                EvidenceRef(KMZ, "BR-02", "kmz_marker"),
                EvidenceRef(SCH_B, "BR-02", "chainage"),
            ),
            "The BR-02 marker sits at 5+250 while Schedule B says 5+200.",
        ),
        defect(
            "D20-01",
            "D20",
            (
                EvidenceRef(REPORT, "SUMMARY", "project_length_km"),
                EvidenceRef(SCH_B, "PROJECT", "chainage_limits"),
            ),
            "Report derives 12.500 km from limits that give 12.000 km.",
        ),
        negative(
            "H01-01",
            (
                EvidenceRef(SCH_A, "BR-01", "chainage"),
                EvidenceRef(SCH_B, "BR-01", "chainage"),
                EvidenceRef(SCH_A, "ANNEX-I", "station_equation"),
            ),
            "Existing 2+500 and design 2+550 differ exactly by the Annex-I equation.",
        ),
        negative(
            "H02-01",
            (
                EvidenceRef(CURVE, "TOTAL", "curve_length_m"),
                EvidenceRef(SCH_B, "PROJECT", "chainage_limits"),
            ),
            "12000.004 m and 12000.000 m are equal at 2 dp under Clause 1.3.",
        ),
        negative(
            "H03-01",
            (
                EvidenceRef(BOQ, "SUB-TOTAL", "boq_amount"),
                EvidenceRef(BOQ, "CARRIED-FWD", "boq_amount"),
            ),
            "Equal subtotal and carried-forward amounts are not a duplicate item.",
        ),
        negative(
            "H04-01",
            (
                EvidenceRef(SCH_B, "BR-02", "carriageway_width"),
                EvidenceRef(SCH_B, "BR-02", "deck_width"),
            ),
            "Deck width exceeds carriageway width by the footway; both are correct.",
        ),
        negative(
            "H05-01",
            (
                EvidenceRef(SCH_D, "DEV-02", "edition_citation"),
                EvidenceRef(SCH_B, "COVER", "bid_date"),
            ),
            "IRC:112-2011 governed at the 2019 bid date; the newer edition is not required.",
        ),
        negative(
            "H06-01",
            (EvidenceRef(SCH_C, "NIL-TABLE", "facility_list"),),
            "An explicit NIL table states that no further facility is proposed.",
        ),
        negative(
            "H07-01",
            (
                EvidenceRef(SCH_D, "DEV-01", "shoulder_width"),
                EvidenceRef(SCH_C, "FAC-01", "facility_location"),
            ),
            "The 1.20 m shoulder is a Schedule D deviation, so the general standard is overridden.",
        ),
    )


INSTANCES: tuple[DefectInstance, ...] = _instances()


def injected_families() -> tuple[str, ...]:
    """Defect families that at least one instance exercises, in family order."""
    seen: list[str] = []
    for instance in INSTANCES:
        if not instance.must_stay_silent and instance.family not in seen:
            seen.append(instance.family)
    return tuple(seen)


def negative_families() -> tuple[str, ...]:
    seen: list[str] = []
    for instance in INSTANCES:
        if instance.must_stay_silent and instance.family not in seen:
            seen.append(instance.family)
    return tuple(seen)
