"""Deterministic, contract-valid synthetic repository for the P1 mock API.

Everything here is synthetic (identifiers start with ``SYN-``). The data exists so the
workbench can be developed and smoke-tested before the extraction and ledger lanes land.
It is not sample data and never mixes with a real run: ``Store.mode`` stays SYNTHETIC and
the UI watermarks it.
"""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from contracts.models import (
    Anchor,
    Asset,
    Basis,
    Claim,
    CoverageRecord,
    DocType,
    Document,
    EmptyState,
    Finding,
    FindingValue,
    Mode,
    ModelStamp,
    NotUsefulReason,
    PdfLocation,
    Project,
    Provenance,
    Refutation,
    RefutationOutcome,
    RefutationTest,
    ReviewStatus,
    RuleCard,
    Severity,
    SheetLocation,
    Verdict,
)

MODE = Mode.SYNTHETIC

PROJECT = Project(
    id="SYN-PROJECT-01",
    code="SYN-DPR-001",
    mode=MODE,
    bid_date=date(2026, 1, 15),
    chainage_limits_m=(Decimal("12000.00"), Decimal("41500.00")),
)

DOCUMENTS = [
    Document(
        id="SYN-DOC-REPORT",
        type=DocType.REPORT,
        revision="R0",
        sha256="a" * 64,
    ),
    Document(
        id="SYN-DOC-SCHEDULE-B",
        type=DocType.SCHEDULE_B,
        revision="R1",
        sha256="b" * 64,
    ),
    Document(
        id="SYN-DOC-SCHEDULE-D",
        type=DocType.SCHEDULE_D,
        revision="R1",
        sha256="c" * 64,
    ),
    Document(
        id="SYN-DOC-COST",
        type=DocType.COST_WORKBOOK,
        revision="R2",
        sha256="d" * 64,
    ),
    Document(
        id="SYN-DOC-CURVE",
        type=DocType.CURVE_WORKBOOK,
        revision="R1",
        sha256="e" * 64,
    ),
]

ASSETS = [
    Asset(id="SYN-A-001", asset_type="bridge", chainage_m=Decimal("14250.00"), basis=Basis.DESIGN),
    Asset(id="SYN-A-002", asset_type="culvert", chainage_m=Decimal("22180.00"), basis=Basis.DESIGN),
    Asset(
        id="SYN-A-003", asset_type="bridge", chainage_m=Decimal("30900.00"), basis=Basis.EXISTING
    ),
    Asset(id="SYN-A-004", asset_type="culvert", chainage_m=Decimal("37240.00"), basis=Basis.DESIGN),
    Asset(
        id="SYN-A-005",
        asset_type="retaining-wall",
        chainage_m=Decimal("40100.00"),
        basis=Basis.UNKNOWN,
    ),
]

RULES = [
    RuleCard(
        id="RC-01",
        title="Pavement layer thickness against the IRC:37 design output",
        parameter="pavement_thickness_mm",
        provision_ids=["PROV-IRC37-2018-THICKNESS"],
        provenance=Provenance.A,
        status="ACTIVE",
    ),
    RuleCard(
        id="RC-02",
        title="Subgrade CBR against the stated design traffic",
        parameter="subgrade_cbr_pct",
        provision_ids=["PROV-IRC37-2018-CBR"],
        provenance=Provenance.A,
        status="ACTIVE",
    ),
    RuleCard(
        id="RC-03",
        title="Schedule B span against the Chapter 6 span",
        parameter="span_chainage",
        provision_ids=["PROV-PROJECT-SCHEDULE-B"],
        provenance=Provenance.B,
        status="ACTIVE",
    ),
    RuleCard(
        id="RC-04",
        title="BOQ subtotal arithmetic (Clause 1.3 rounding)",
        parameter="boq_subtotal",
        provision_ids=["PROV-CONTRACT-CLAUSE-1-3"],
        provenance=Provenance.A,
        status="ADVISORY_ONLY",
    ),
]

_DEFAULT_TESTS = (
    (RefutationTest.BASIS, RefutationOutcome.CLEARED, "Both readings share the same basis"),
    (RefutationTest.REVISION, RefutationOutcome.CLEARED, "Both documents are the current revision"),
    (RefutationTest.DEFINITION, RefutationOutcome.CLEARED, "The attribute definition matches"),
    (RefutationTest.READ, RefutationOutcome.CLEARED, "Second read agreed on the source token"),
    (RefutationTest.PROVISION, RefutationOutcome.CLEARED, "Provision edition is current"),
    (RefutationTest.SUBTOTAL, RefutationOutcome.NOT_APPLICABLE, "No subtotal in this comparison"),
    (RefutationTest.ROUNDING, RefutationOutcome.CLEARED, "Rounding stage declared at 2 dp"),
)


def _stamp(rule_version: str) -> ModelStamp:
    return ModelStamp(rule_version=rule_version, engine_version="mock-api-v1", model_version=None)


def _pdf(page: int, doc: str, revision: str) -> Anchor:
    return Anchor(
        doc_id=doc,
        revision=revision,
        location=PdfLocation(page=page, bbox=(72.0, 96.0, 540.0, 118.0)),
        extractor="synthetic-fixture",
        confidence=1.0,
    )


def _sheet(sheet: str, cell: str, doc: str, revision: str) -> Anchor:
    return Anchor(
        doc_id=doc,
        revision=revision,
        location=SheetLocation(sheet=sheet, cell=cell),
        extractor="synthetic-fixture",
        confidence=1.0,
    )


def _refutations(
    overrides: dict[RefutationTest, RefutationOutcome] | None = None,
) -> list[Refutation]:
    overrides = overrides or {}
    return [
        Refutation(test=test, outcome=overrides.get(test, outcome), note=note)
        for test, outcome, note in _DEFAULT_TESTS
    ]


def _values(left: str, right: str, unit: str) -> list[FindingValue]:
    return [
        FindingValue(
            claim_id="SYN-C-001",
            literal=left,
            normalized_decimal=Decimal(left.split(" ")[0]),
            unit=unit,
        ),
        FindingValue(
            claim_id="SYN-C-002",
            literal=right,
            normalized_decimal=Decimal(right.split(" ")[0]),
            unit=unit,
        ),
    ]


FINDINGS = [
    Finding(
        id="SYN-F-001",
        rule_id="RC-01",
        family="THICKNESS_VS_DESIGN",
        verdict=Verdict.CONFLICT,
        severity=Severity.CRITICAL,
        confidence=0.86,
        evidence_pair=(
            _pdf(14, "SYN-DOC-SCHEDULE-B", "R1"),
            _pdf(9, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("550.00 mm", "450.00 mm", "mm"),
        governing_source="IRC:37-2018 design output",
        provision_ref="IRC:37-2018 §6.4",
        suggested_action=(
            "Compare the Schedule B layer thickness with the design output for the stated "
            "traffic and record which value the officer accepts."
        ),
        refutations=_refutations(),
        model_stamp=_stamp("rc-01-v1"),
        observation_text=(
            "Schedule B states 550.00 mm for the crust; the report design output states "
            "450.00 mm for the same chainage and traffic."
        ),
        mode=MODE,
    ),
    Finding(
        id="SYN-F-002",
        rule_id="RC-02",
        family="CBR_VS_TRAFFIC",
        verdict=Verdict.NON_COMPLIANT,
        severity=Severity.MAJOR,
        confidence=0.78,
        evidence_pair=(
            _sheet("CBR", "D18", "SYN-DOC-CURVE", "R1"),
            _pdf(11, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("8.00 %", "10.00 %", "%"),
        governing_source="IRC:37-2018 subgrade requirement",
        provision_ref="IRC:37-2018 §4.2",
        suggested_action=(
            "Check whether the subgrade CBR carried into the pavement design matches the "
            "stated test value at the same chainage."
        ),
        refutations=_refutations(),
        model_stamp=_stamp("rc-02-v1"),
        observation_text=(
            "The curve workbook records a subgrade CBR of 8.00 %; the report states 10.00 % "
            "as the design assumption."
        ),
        mode=MODE,
    ),
    Finding(
        id="SYN-F-003",
        rule_id="RC-03",
        family="SPAN_VS_CHAPTER6",
        verdict=Verdict.CONFLICT,
        severity=Severity.MINOR,
        confidence=0.71,
        evidence_pair=(
            _pdf(31, "SYN-DOC-SCHEDULE-B", "R1"),
            _pdf(66, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("120.50 m", "118.00 m", "m"),
        governing_source="Project contract Schedule B",
        provision_ref="Schedule B, item 3.2",
        suggested_action=(
            "Compare the structure span in Schedule B with the span in the Chapter 6 "
            "description and note the difference for the officer."
        ),
        refutations=_refutations({RefutationTest.READ: RefutationOutcome.DOWNGRADED}),
        model_stamp=_stamp("rc-03-v1"),
        observation_text=(
            "Schedule B states a span of 120.50 m for the structure; Chapter 6 states "
            "118.00 m for the same structure."
        ),
        mode=MODE,
    ),
    Finding(
        id="SYN-F-004",
        rule_id="RC-04",
        family="BOQ_SUBTOTAL",
        verdict=Verdict.NON_COMPLIANT,
        severity=Severity.MAJOR,
        confidence=0.93,
        evidence_pair=(
            _sheet("BOQ", "H42", "SYN-DOC-COST", "R2"),
            _sheet("BOQ", "H48", "SYN-DOC-COST", "R2"),
        ),
        values=[
            FindingValue(
                claim_id="SYN-C-021",
                literal="4825000.00",
                normalized_decimal=Decimal("4825000.00"),
                unit="INR",
            ),
            FindingValue(
                claim_id="SYN-C-022",
                literal="4831500.00",
                normalized_decimal=Decimal("4831500.00"),
                unit="INR",
            ),
        ],
        governing_source="Contract Clause 1.3 arithmetic",
        provision_ref="Clause 1.3",
        suggested_action=(
            "Recompute the line items behind the subtotal and confirm which total the "
            "workbook should carry."
        ),
        refutations=_refutations(),
        model_stamp=_stamp("rc-04-v1"),
        observation_text=(
            "The BOQ line items sum to 4825000.00; the subtotal cell states 4831500.00 at "
            "2 dp with round-half-up."
        ),
        mode=MODE,
    ),
    Finding(
        id="SYN-F-005",
        rule_id="RC-01",
        family="THICKNESS_VS_DESIGN",
        verdict=Verdict.CONFLICT,
        severity=Severity.MAJOR,
        confidence=0.66,
        evidence_pair=(
            _pdf(15, "SYN-DOC-SCHEDULE-B", "R1"),
            _pdf(12, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("500.00 mm", "475.00 mm", "mm"),
        governing_source="IRC:37-2018 design output",
        provision_ref="IRC:37-2018 §6.4",
        suggested_action="Compare the two layer thickness readings for this chainage band.",
        refutations=_refutations({RefutationTest.READ: RefutationOutcome.DOWNGRADED}),
        model_stamp=_stamp("rc-01-v1"),
        observation_text="Schedule B states 500.00 mm; the design output states 475.00 mm.",
        mode=MODE,
    ),
    Finding(
        id="SYN-F-006",
        rule_id="RC-02",
        family="CBR_VS_TRAFFIC",
        verdict=Verdict.LEGITIMATE_DIFFERENCE,
        severity=Severity.MINOR,
        confidence=0.62,
        evidence_pair=(
            _sheet("CBR", "D24", "SYN-DOC-CURVE", "R1"),
            _pdf(13, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("9.00 %", "10.00 %", "%"),
        governing_source="IRC:37-2018 subgrade requirement",
        provision_ref="IRC:37-2018 §4.2",
        suggested_action=(
            "Confirm that the two CBR values refer to different chainage bands before "
            "treating them as a difference."
        ),
        refutations=_refutations({RefutationTest.BASIS: RefutationOutcome.RECLASSIFIED}),
        model_stamp=_stamp("rc-02-v1"),
        observation_text=(
            "The curve workbook value is for the improved subgrade; the report value is for "
            "the natural subgrade."
        ),
        mode=MODE,
    ),
    Finding(
        id="SYN-F-007",
        rule_id="RC-03",
        family="SPAN_VS_CHAPTER6",
        verdict=Verdict.AUTHORITY_CONFLICT,
        severity=Severity.ADVISORY,
        confidence=0.55,
        evidence_pair=(
            _pdf(32, "SYN-DOC-SCHEDULE-B", "R1"),
            _pdf(67, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("45.00 m", "45.00 m", "m"),
        governing_source="Ambiguous: Schedule B correction vs Chapter 6",
        provision_ref="Precedence ladder §1.4",
        suggested_action=(
            "Record the precedence ambiguity; an officer must decide which document governs "
            "the corrected span."
        ),
        refutations=_refutations({RefutationTest.PROVISION: RefutationOutcome.CLEARED}),
        model_stamp=_stamp("rc-03-v1"),
        observation_text=(
            "Both documents state 45.00 m, but Schedule B is marked as corrected while the "
            "Chapter 6 text is not; precedence is ambiguous."
        ),
        mode=MODE,
    ),
    Finding(
        id="SYN-F-008",
        rule_id="RC-04",
        family="BOQ_SUBTOTAL",
        verdict=Verdict.INCONCLUSIVE,
        severity=Severity.MINOR,
        confidence=0.44,
        evidence_pair=(
            _sheet("BOQ", "H52", "SYN-DOC-COST", "R2"),
            _pdf(88, "SYN-DOC-REPORT", "R0"),
        ),
        values=[
            FindingValue(
                claim_id="SYN-C-031", literal="1250000.00", normalized_decimal=None, unit=None
            ),
            FindingValue(
                claim_id="SYN-C-032", literal="Not supplied", normalized_decimal=None, unit=None
            ),
        ],
        governing_source="Contract Clause 1.3 arithmetic",
        provision_ref="Clause 1.3",
        suggested_action=(
            "Obtain a readable copy of the source subtotal page before assessing this item."
        ),
        refutations=_refutations({RefutationTest.READ: RefutationOutcome.NOT_APPLICABLE}),
        model_stamp=_stamp("rc-04-v1"),
        observation_text=(
            "The workbook subtotal is 1250000.00; the matching report page was unreadable, "
            "so no comparison was made."
        ),
        mode=MODE,
    ),
    Finding(
        id="SYN-F-009",
        rule_id="RC-01",
        family="THICKNESS_VS_DESIGN",
        verdict=Verdict.VERIFIED,
        severity=Severity.ADVISORY,
        confidence=0.91,
        evidence_pair=(
            _pdf(16, "SYN-DOC-SCHEDULE-B", "R1"),
            _pdf(10, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("450.00 mm", "450.00 mm", "mm"),
        governing_source="IRC:37-2018 design output",
        provision_ref="IRC:37-2018 §6.4",
        suggested_action="No action needed; keep the matching reading in the evidence trail.",
        refutations=_refutations(),
        model_stamp=_stamp("rc-01-v1"),
        observation_text="Schedule B and the design output both state 450.00 mm.",
        mode=MODE,
    ),
    Finding(
        id="SYN-F-010",
        rule_id="RC-02",
        family="CBR_VS_TRAFFIC",
        verdict=Verdict.NON_COMPLIANT,
        severity=Severity.MINOR,
        confidence=0.69,
        evidence_pair=(
            _sheet("CBR", "D30", "SYN-DOC-CURVE", "R1"),
            _pdf(15, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("7.50 %", "9.00 %", "%"),
        governing_source="IRC:37-2018 subgrade requirement",
        provision_ref="IRC:37-2018 §4.2",
        suggested_action="Compare the stated CBR with the value used in the design table.",
        refutations=_refutations(),
        model_stamp=_stamp("rc-02-v1"),
        observation_text="The workbook states 7.50 %; the design table uses 9.00 %.",
        mode=MODE,
    ),
    Finding(
        id="SYN-F-011",
        rule_id="RC-03",
        family="SPAN_VS_CHAPTER6",
        verdict=Verdict.CONFLICT,
        severity=Severity.MAJOR,
        confidence=0.81,
        evidence_pair=(
            _pdf(33, "SYN-DOC-SCHEDULE-B", "R1"),
            _pdf(70, "SYN-DOC-REPORT", "R0"),
        ),
        values=_values("33.00 m", "30.00 m", "m"),
        governing_source="Project contract Schedule B",
        provision_ref="Schedule B, item 4.1",
        suggested_action="Compare the culvert span in both documents for the same chainage.",
        refutations=_refutations(),
        model_stamp=_stamp("rc-03-v1"),
        observation_text="Schedule B states 33.00 m; Chapter 6 states 30.00 m.",
        mode=MODE,
    ),
    Finding(
        id="SYN-F-012",
        rule_id="RC-04",
        family="BOQ_SUBTOTAL",
        verdict=Verdict.VERIFIED,
        severity=Severity.ADVISORY,
        confidence=0.88,
        evidence_pair=(
            _sheet("BOQ", "H60", "SYN-DOC-COST", "R2"),
            _sheet("BOQ", "H66", "SYN-DOC-COST", "R2"),
        ),
        values=[
            FindingValue(
                claim_id="SYN-C-041",
                literal="2120000.00",
                normalized_decimal=Decimal("2120000.00"),
                unit="INR",
            ),
            FindingValue(
                claim_id="SYN-C-042",
                literal="2120000.00",
                normalized_decimal=Decimal("2120000.00"),
                unit="INR",
            ),
        ],
        governing_source="Contract Clause 1.3 arithmetic",
        provision_ref="Clause 1.3",
        suggested_action="No action needed; the recomputed subtotal agrees.",
        refutations=_refutations(),
        model_stamp=_stamp("rc-04-v1"),
        observation_text="The line items and the stated subtotal both equal 2120000.00.",
        mode=MODE,
    ),
]


def _claim(
    claim_id: str,
    entity_type: str,
    entity_key: str,
    attribute: str,
    literal: str,
    value: str | None,
    unit: str | None,
    chainage: str | None,
    anchor: Anchor,
    basis: Basis = Basis.DESIGN,
    empty_state: EmptyState | None = None,
) -> Claim:
    payload: dict[str, object] = {
        "id": claim_id,
        "entity_type": entity_type,
        "entity_key": entity_key,
        "attribute": attribute,
        "literal": literal,
        "unit": unit,
        "chainage_m": Decimal(chainage) if chainage else None,
        "basis": basis,
        "anchor": anchor,
        "empty_state": empty_state,
    }
    if value is not None:
        payload["value_decimal"] = Decimal(value)
    return Claim.model_validate(payload)


CLAIMS = [
    _claim(
        "SYN-C-001",
        "bridge",
        "SYN-A-001",
        "pavement_thickness_mm",
        "550.00 mm",
        "550.00",
        "mm",
        "14250.00",
        _pdf(14, "SYN-DOC-SCHEDULE-B", "R1"),
    ),
    _claim(
        "SYN-C-002",
        "bridge",
        "SYN-A-001",
        "pavement_thickness_mm",
        "450.00 mm",
        "450.00",
        "mm",
        "14250.00",
        _pdf(9, "SYN-DOC-REPORT", "R0"),
    ),
    _claim(
        "SYN-C-003",
        "culvert",
        "SYN-A-002",
        "span_m",
        "33.00 m",
        "33.00",
        "m",
        "22180.00",
        _pdf(33, "SYN-DOC-SCHEDULE-B", "R1"),
    ),
    _claim(
        "SYN-C-004",
        "culvert",
        "SYN-A-002",
        "span_m",
        "30.00 m",
        "30.00",
        "m",
        "22180.00",
        _pdf(70, "SYN-DOC-REPORT", "R0"),
    ),
    _claim(
        "SYN-C-005",
        "bridge",
        "SYN-A-003",
        "deck_width_m",
        "12.00 m",
        "12.00",
        "m",
        "30900.00",
        _pdf(34, "SYN-DOC-SCHEDULE-B", "R1"),
        basis=Basis.EXISTING,
    ),
    _claim(
        "SYN-C-006",
        "culvert",
        "SYN-A-004",
        "pipe_diameter_mm",
        "1200.00 mm",
        "1200.00",
        "mm",
        "37240.00",
        _pdf(35, "SYN-DOC-SCHEDULE-B", "R1"),
    ),
    _claim(
        "SYN-C-021",
        "boq-item",
        "SYN-BOQ-042",
        "subtotal",
        "4825000.00",
        "4825000.00",
        "INR",
        None,
        _sheet("BOQ", "H42", "SYN-DOC-COST", "R2"),
    ),
    _claim(
        "SYN-C-022",
        "boq-item",
        "SYN-BOQ-042",
        "stated_subtotal",
        "4831500.00",
        "4831500.00",
        "INR",
        None,
        _sheet("BOQ", "H48", "SYN-DOC-COST", "R2"),
    ),
    _claim(
        "SYN-C-031",
        "retaining-wall",
        "SYN-A-005",
        "wall_length_m",
        "1250000.00",
        "1250000.00",
        "mm",
        "40100.00",
        _sheet("BOQ", "H52", "SYN-DOC-COST", "R2"),
    ),
    _claim(
        "SYN-C-032",
        "retaining-wall",
        "SYN-A-005",
        "wall_length_m",
        "Not supplied",
        None,
        "mm",
        "40100.00",
        _pdf(88, "SYN-DOC-REPORT", "R0"),
        empty_state=EmptyState.NOT_SUPPLIED,
    ),
    _claim(
        "SYN-C-051",
        "bridge",
        "SYN-A-001",
        "subgrade_cbr_pct",
        "8.00 %",
        "8.00",
        "%",
        "14250.00",
        _sheet("CBR", "D18", "SYN-DOC-CURVE", "R1"),
        basis=Basis.EXISTING,
    ),
    _claim(
        "SYN-C-052",
        "bridge",
        "SYN-A-001",
        "subgrade_cbr_pct",
        "10.00 %",
        "10.00",
        "%",
        "14250.00",
        _pdf(11, "SYN-DOC-REPORT", "R0"),
    ),
]

COVERAGE = [
    CoverageRecord(
        rule_id="RC-01",
        eligible=12,
        checked=11,
        unassessed=1,
        reviewed=4,
        unreadable_pages=[12, 13],
    ),
    CoverageRecord(
        rule_id="RC-02",
        eligible=8,
        checked=7,
        unassessed=1,
        reviewed=3,
        unreadable_pages=[],
    ),
    CoverageRecord(
        rule_id="RC-03",
        eligible=6,
        checked=6,
        unassessed=0,
        reviewed=2,
        unreadable_pages=[],
    ),
    CoverageRecord(
        rule_id="RC-04",
        eligible=20,
        checked=18,
        unassessed=2,
        reviewed=5,
        unreadable_pages=[88],
    ),
]

UNMAPPED_HEADERS = [
    {
        "doc_id": "SYN-DOC-COST",
        "observed_header": "Sr. No. Description Amount (Rs.)",
        "occurrences": 3,
    },
    {"doc_id": "SYN-DOC-CURVE", "observed_header": "Chainage (km) CBR %", "occurrences": 2},
]

EVIDENCE_CELLS = {
    "SYN-C-021": (
        {"cell": "H41", "literal": "1482500.00", "formula": "=SUM(H36:H40)"},
        {"cell": "H42", "literal": "4825000.00", "formula": "=H41+H39*2"},
        {"cell": "H48", "literal": "4831500.00", "formula": None},
    ),
    "SYN-C-022": (
        {"cell": "H48", "literal": "4831500.00", "formula": None},
        {"cell": "H42", "literal": "4825000.00", "formula": "=H41+H39*2"},
    ),
}

NOT_USEFUL_REASONS: tuple[NotUsefulReason, ...] = tuple(NotUsefulReason)
REVIEW_STATUSES: tuple[ReviewStatus, ...] = tuple(ReviewStatus)
