"""Pydantic source models for Roadster contracts C1 and registry payloads."""

from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from enum import StrEnum
from typing import Literal

from pydantic import AnyUrl, BaseModel, ConfigDict, Field, model_validator


class ContractModel(BaseModel):
    model_config = ConfigDict(extra="forbid", validate_assignment=True)


class Verdict(StrEnum):
    CONFLICT = "CONFLICT"
    NON_COMPLIANT = "NON_COMPLIANT"
    LEGITIMATE_DIFFERENCE = "LEGITIMATE_DIFFERENCE"
    INCONCLUSIVE = "INCONCLUSIVE"
    AUTHORITY_CONFLICT = "AUTHORITY_CONFLICT"
    VERIFIED = "VERIFIED"


class Severity(StrEnum):
    CRITICAL = "CRITICAL"
    MAJOR = "MAJOR"
    MINOR = "MINOR"
    ADVISORY = "ADVISORY"


class Basis(StrEnum):
    EXISTING = "EXISTING"
    DESIGN = "DESIGN"
    UNKNOWN = "UNKNOWN"


class EmptyState(StrEnum):
    NIL = "NIL"
    MISSING = "MISSING"
    UNREADABLE = "UNREADABLE"
    NOT_SUPPLIED = "NOT_SUPPLIED"


class ReviewStatus(StrEnum):
    OPEN = "OPEN"
    CONFIRMED = "CONFIRMED"
    NOT_USEFUL = "NOT_USEFUL"
    RESOLVED = "RESOLVED"
    FOLLOW_UP = "FOLLOW_UP"


class NotUsefulReason(StrEnum):
    WRONG_VALUE_READ = "WRONG_VALUE_READ"
    LEGIT_DIFFERENCE = "LEGIT_DIFFERENCE"
    WRONG_GOVERNING_SOURCE = "WRONG_GOVERNING_SOURCE"
    SUPERSEDED_PROVISION = "SUPERSEDED_PROVISION"
    DUPLICATE = "DUPLICATE"
    OUT_OF_SCOPE = "OUT_OF_SCOPE"
    OTHER = "OTHER"


class Provenance(StrEnum):
    A = "A"
    B = "B"
    C = "C"


class AuthorityLevel(StrEnum):
    STATUTE = "STATUTE"
    MORTH_CIRCULAR = "MORTH_CIRCULAR"
    IRC_CODE = "IRC_CODE"
    NHAI_CIRCULAR = "NHAI_CIRCULAR"
    PROJECT_SCHEDULE = "PROJECT_SCHEDULE"


class DocType(StrEnum):
    REPORT = "REPORT"
    SCHEDULE_A = "SCHEDULE_A"
    SCHEDULE_B = "SCHEDULE_B"
    SCHEDULE_C = "SCHEDULE_C"
    SCHEDULE_D = "SCHEDULE_D"
    SCHEDULE_SET = "SCHEDULE_SET"
    TCS_SCHEDULE = "TCS_SCHEDULE"
    DRAWING = "DRAWING"
    CURVE_WORKBOOK = "CURVE_WORKBOOK"
    COST_WORKBOOK = "COST_WORKBOOK"
    KMZ = "KMZ"
    SLIDES = "SLIDES"
    OTHER = "OTHER"


class Mode(StrEnum):
    REAL = "REAL"


class PdfLocation(ContractModel):
    page: int = Field(ge=1)
    bbox: tuple[float, float, float, float]


class SheetLocation(ContractModel):
    sheet: str = Field(min_length=1)
    cell: str = Field(min_length=1)


class Anchor(ContractModel):
    doc_id: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    location: PdfLocation | SheetLocation
    extractor: str = Field(min_length=1)
    confidence: float = Field(ge=0, le=1)


class Project(ContractModel):
    id: str
    code: str = Field(min_length=1)
    mode: Mode
    bid_date: date | None = None
    chainage_limits_m: tuple[Decimal, Decimal] | None = None


class Asset(ContractModel):
    id: str
    asset_type: str
    chainage_m: Decimal | None = None
    basis: Basis = Basis.UNKNOWN


class Document(ContractModel):
    id: str
    type: DocType
    revision: str
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")


class Claim(ContractModel):
    id: str
    entity_type: str
    entity_key: str
    attribute: str
    literal: str
    value_decimal: Decimal | None = None
    value_text: str | None = None
    unit: str | None = None
    chainage_m: Decimal | None = None
    basis: Basis
    anchor: Anchor
    derived_from: list[str] = Field(default_factory=list)
    empty_state: EmptyState | None = None
    reason: str | None = None

    @model_validator(mode="after")
    def require_value_or_empty_state(self) -> Claim:
        if self.value_decimal is None and self.value_text is None and self.empty_state is None:
            raise ValueError("claim requires a value or an explicit empty_state")
        if self.value_decimal is not None and self.value_text is not None:
            raise ValueError("claim cannot carry both value_decimal and value_text")
        return self


class Candidate(ContractModel):
    rule_id: str
    family: str
    claim_ids: list[str] = Field(min_length=1)
    reason_code: str
    mode: Mode


class RefutationTest(StrEnum):
    BASIS = "BASIS"
    REVISION = "REVISION"
    DEFINITION = "DEFINITION"
    READ = "READ"
    PROVISION = "PROVISION"
    SUBTOTAL = "SUBTOTAL"
    ROUNDING = "ROUNDING"


class RefutationOutcome(StrEnum):
    CLEARED = "CLEARED"
    DOWNGRADED = "DOWNGRADED"
    RECLASSIFIED = "RECLASSIFIED"
    NOT_APPLICABLE = "NOT_APPLICABLE"


class Refutation(ContractModel):
    test: RefutationTest
    outcome: RefutationOutcome
    note: str


class FindingValue(ContractModel):
    claim_id: str
    literal: str
    normalized_decimal: Decimal | None = None
    unit: str | None = None


class ModelStamp(ContractModel):
    rule_version: str
    engine_version: str
    model_version: str | None = None


class Rounding(ContractModel):
    """The rounding a recomputation used, so the evidence can state it (Clause 1.3, P2-18)."""

    stage: str
    decimal_places: int
    mode: Literal["ROUND_HALF_UP"]


class Finding(ContractModel):
    id: str
    rule_id: str
    family: str
    verdict: Verdict
    severity: Severity
    confidence_level: Literal["HIGH", "MEDIUM", "LOW"]
    evidence_pair: tuple[Anchor, Anchor]
    values: list[FindingValue] = Field(min_length=2)
    governing_source: str | None = None
    prediction_at_dpr_stage: bool = False
    provision_ref: str | None = None
    suggested_action: str
    refutations: list[Refutation]
    model_stamp: ModelStamp
    observation_text: str
    mode: Mode
    rounding: Rounding | None = None


class Review(ContractModel):
    finding_id: str
    officer: str
    status: ReviewStatus
    reason_code: NotUsefulReason | None = None
    remarks: str | None = None
    ts: datetime


class CoverageRecord(ContractModel):
    """One rule's certificate row. `unassessed_reason` names why eligible items were not checked.

    `abstained` lists the reasons the rule's engine abstained on an input (coverage, not findings).
    """

    rule_id: str
    eligible: int = Field(ge=0)
    checked: int = Field(ge=0)
    unassessed: int = Field(ge=0)
    reviewed: int = Field(ge=0)
    unreadable_pages: list[int] = Field(default_factory=list, min_length=0)
    unassessed_reason: str | None = None
    documents: list[str] = Field(default_factory=list)
    blocked_findings: int = Field(default=0, ge=0)
    type_unconfirmed: bool = False
    abstained: list[str] = Field(default_factory=list)


class DocumentCoverageRecord(ContractModel):
    """One document's coverage row: what extraction read in it, and whether its type is confirmed."""

    doc_id: str
    eligible: int = Field(ge=0)
    checked: int = Field(ge=0)
    unassessed: int = Field(ge=0)
    unreadable_pages: list[int] = Field(default_factory=list, min_length=0)
    blocked_findings: int = Field(default=0, ge=0)
    type_unconfirmed: bool = False


class Provision(ContractModel):
    id: str
    authority: AuthorityLevel
    edition: str
    issue_date: date
    effective_from: date | None = None
    effective_to: date | None = None
    applicability_window_days: int | None = Field(default=None, ge=0)
    scope: dict[str, str | int | bool | None]
    parameter: str
    threshold: Decimal
    unit: str
    citation: str
    page: int | None = Field(default=None, ge=1)
    source_url: AnyUrl | None = None
    retrieved_on: date | None = None
    provenance: Provenance
    tests: list[str] = Field(default_factory=list)


class RuleCard(ContractModel):
    id: str
    title: str
    parameter: str
    provision_ids: list[str] = Field(min_length=1)
    provenance: Provenance
    status: Literal["ACTIVE", "ADVISORY_ONLY", "DISABLED"]
    owner: str | None = None
    demotion_reason: str | None = None
    source_url: AnyUrl | None = None
    citation: str | None = None
    retrieved_on: date | None = None


class Template(ContractModel):
    id: str
    text: str
    slots: list[str]
    descriptive_only: Literal[True] = True


class ApiMeta(ContractModel):
    contract_version: str
    mode: Mode


class ProjectListResponse(ContractModel):
    items: list[Project]
    mode: Mode


class ImportRequest(ContractModel):
    local_path: str = Field(min_length=1)


class PackageFile(ContractModel):
    path: str
    size: int = Field(ge=0)
    sha256: str = Field(pattern=r"^[a-fA-F0-9]{64}$")
    extension: str
    document_type: DocType | None = None
    status: Literal["READABLE", "UNSUPPORTED_FORMAT", "NOT_A_DOCUMENT", "PACKAGE_MANIFEST"]
    reason: str | None = None
    page_count: int | None = Field(default=None, ge=0)
    type_confirmed: bool = False
    type_reason: str | None = None


class DocumentTypeRequest(ContractModel):
    type: DocType


class PackageManifest(ContractModel):
    project_id: str
    mode: Mode
    source: Literal["ZIP", "LOCAL_FOLDER"]
    files: list[PackageFile]
    readable: int = Field(ge=0)
    not_read: int = Field(ge=0)


class JobAccepted(ContractModel):
    job_id: str
    status: Literal["QUEUED"]
    mode: Mode


class JobProgress(ContractModel):
    stage: str
    percent: float = Field(ge=0, le=100)


class ApiError(ContractModel):
    code: str
    message: str
    detail: dict[str, object] | None = None


class JobResponse(ContractModel):
    job_id: str
    status: Literal["QUEUED", "RUNNING", "COMPLETED", "FAILED"]
    progress: JobProgress
    mode: Mode
    error: ApiError | None = None


class FindingListResponse(ContractModel):
    items: list[Finding]
    total: int = Field(ge=0)
    mode: Mode
    candidates: int | None = Field(default=None, ge=0)


class EvidenceCell(ContractModel):
    cell: str
    literal: str
    formula: str | None = None


class EvidenceCellsResponse(ContractModel):
    mode: Mode
    anchor: Anchor
    cells: list[EvidenceCell]


class CoverageUnit(ContractModel):
    doc_id: str
    unit: Literal["page", "sheet", "document", "slide", "placemarks"]
    ref: int | str | None = None
    status: Literal["read", "abstained"]
    claims: int = Field(ge=0)
    reason: str | None = None


class CoveragePageClass(ContractModel):
    """How the pages of one class were handled in this run (TODO U-1-04)."""

    page_class: str
    processed: int = Field(ge=0)
    unreadable: int = Field(ge=0)
    not_requested: int = Field(ge=0)


class UnassessedPage(ContractModel):
    """One page that no rule could be checked on, with the reason it was not read."""

    doc_id: str
    page: int = Field(ge=1)
    page_class: str
    reason: str


class CoverageResponse(ContractModel):
    mode: Mode
    records: list[CoverageRecord]
    documents: list[DocumentCoverageRecord] = Field(default_factory=list)
    units: list[CoverageUnit] = Field(default_factory=list)
    pages: list[CoveragePageClass] = Field(default_factory=list)
    unassessed_pages: list[UnassessedPage] = Field(default_factory=list)


class LabelledCount(ContractModel):
    """A count under a label, in the order the server states it."""

    key: str
    count: int = Field(ge=0)


class OverviewCounts(ContractModel):
    """The run's own counts, as the workspace view stored them. Nothing is estimated."""

    files: int = Field(ge=0)
    readable_files: int = Field(ge=0)
    not_read_files: int = Field(ge=0)
    documents_attempted: int = Field(ge=0)
    documents_read: int = Field(ge=0)
    claims: int = Field(ge=0)
    findings: int = Field(ge=0)
    candidates: int = Field(ge=0)
    pages_read: int = Field(ge=0)
    pages_unread: int = Field(ge=0)


class OverviewCoverage(ContractModel):
    """Totals over the per-rule coverage records of the same run."""

    eligible: int = Field(ge=0)
    checked: int = Field(ge=0)
    unassessed: int = Field(ge=0)
    abstained: int = Field(ge=0)


class OverviewDocument(ContractModel):
    """One document the run read, with how many findings cite it and how many pages were read."""

    doc_id: str
    label: str
    document_type: str
    revision: str
    lineage_id: str | None = None
    findings: int = Field(ge=0)
    pages_read: int = Field(ge=0)
    pages_unread: int = Field(ge=0)


class RunOverviewResponse(ContractModel):
    """Added in 2.3.0. What one run found and read, summed by the server from the stored run."""

    mode: Mode
    run_id: str
    counts: OverviewCounts
    coverage: OverviewCoverage
    by_severity: list[LabelledCount]
    by_verdict: list[LabelledCount]
    by_family: list[LabelledCount]
    documents: list[OverviewDocument]
    abstentions: int = Field(ge=0)
    abstentions_recorded: bool
    runtime_seconds: float | None = None


class AbstentionRecord(ContractModel):
    """One place where an engine or the Skeptic declined to conclude, with the reason it gave."""

    rule_id: str
    reason: str
    claim_ids: list[str]
    pdf_claim_ids: list[str] = Field(default_factory=list)
    doc_ids: list[str]


class AbstentionsResponse(ContractModel):
    """Added in 2.3.0. `recorded` is false for a stored run made before abstentions were kept."""

    mode: Mode
    run_id: str
    recorded: bool
    items: list[AbstentionRecord]


class ChainageSpineResponse(ContractModel):
    mode: Mode
    assets: list[Asset]
    claims: list[Claim]


class StructureMatrixCell(ContractModel):
    doc_id: str
    claims: list[Claim]


StructureMatrixStatus = Literal["LINKED", "REVISION", "SINGLE_SOURCE", "UNRESOLVED"]


class StructureMatrixRow(ContractModel):
    id: str
    label: str
    chainage: str | None = None
    status: StructureMatrixStatus
    reason: str | None = None
    cells: list[StructureMatrixCell]


class StructureMatrixResponse(ContractModel):
    mode: Mode
    rows: list[StructureMatrixRow]


class UnmappedHeader(ContractModel):
    doc_id: str
    observed_header: str
    occurrences: int = Field(ge=1)


class UnmappedHeadersResponse(ContractModel):
    mode: Mode
    items: list[UnmappedHeader]


class HeaderMapRequest(ContractModel):
    observed_header: str = Field(min_length=1)
    canonical_field: str = Field(min_length=1)


class HeaderMapResponse(ContractModel):
    observed_header: str
    canonical_field: str
    saved: Literal[True]
    mode: Mode


class ReviewResponse(ContractModel):
    review: Review
    mode: Mode


class ReviewTrailItem(ContractModel):
    """Added in 2.6.0. One saved review as the review trail reports it.

    `officer` and `saved_at` are None when the saved review did not record them; nothing is invented.
    `saved_at` is the review's own time, in UTC.
    """

    finding_id: str
    status: ReviewStatus
    reason_code: NotUsefulReason | None = None
    officer: str | None = None
    saved_at: datetime | None = None


class ReviewTrailResponse(ContractModel):
    """Added in 2.6.0. The saved reviews of one workspace's run, in the run's finding order."""

    mode: Mode
    items: list[ReviewTrailItem]


class AccuracyMetrics(ContractModel):
    method: str = Field(min_length=1)
    reviewed: int = Field(ge=0)
    confirmed: int = Field(ge=0)
    not_useful: int = Field(ge=0)
    precision: float | None = Field(ge=0, le=1)
    precision_label: str = Field(min_length=1)
    interval: tuple[float, float] | None
    recall_statement: str = Field(min_length=1)


class ScoreboardResponse(ContractModel):
    mode: Mode
    run_id: str | None
    accuracy: AccuracyMetrics | None
    coverage: list[CoverageRecord]
    runtime_seconds: float | None = Field(default=None, ge=0)


class RuleListResponse(ContractModel):
    items: list[RuleCard]
    mode: Mode


class RuleRestoreResponse(ContractModel):
    rule_id: str
    restored: Literal[True]
    mode: Mode
