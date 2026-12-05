# Contracts v1.0.0 draft — initial bootstrap

This directory is the shared lane boundary. `models.py` is the C1 source of truth;
JSON Schemas are generated from it and checked against fixtures/OpenAPI. Until that
implementation exists, the interface notes below are normative for P1 planning only,
not a claim that contract validation passes.

## C1 — data

Enums: Verdict (`CONFLICT`, `NON_COMPLIANT`, `LEGITIMATE_DIFFERENCE`, `INCONCLUSIVE`,
`AUTHORITY_CONFLICT`, `VERIFIED`); Severity (`CRITICAL`, `MAJOR`, `MINOR`, `ADVISORY`);
Basis (`EXISTING`, `DESIGN`, `UNKNOWN`); EmptyState (`NIL`, `MISSING`, `UNREADABLE`,
`NOT_SUPPLIED`); ReviewStatus (`OPEN`, `CONFIRMED`, `NOT_USEFUL`, `RESOLVED`, `FOLLOW_UP`);
NotUsefulReason (`WRONG_VALUE_READ`, `LEGIT_DIFFERENCE`, `WRONG_GOVERNING_SOURCE`,
`SUPERSEDED_PROVISION`, `DUPLICATE`, `OUT_OF_SCOPE`, `OTHER`); Provenance (`A`, `B`, `C`).

Core entities: Project, Document, Anchor, Claim, Asset, Provision, Candidate, Refutation,
Finding, Review, CoverageRecord. Quantities and chainages are decimal strings on JSON wire;
`float` is prohibited for these fields. A Claim retains literal source token, normalized
value/unit, basis, source anchor, extractor/confidence, derivation links and empty state.
A Finding requires two source anchors, values, governing source, suggested action,
refutations, severity/verdict/confidence and rule/version stamp.

## C2 — module interfaces

- `Extractor.extract(doc) -> Iterator[Claim]`; `.coverage() -> CoverageRecord[]`.
- `Engine.run(ctx: RunContext) -> list[Candidate]`; engines emit candidates only.
- `Skeptic.challenge(candidate, ctx) -> Finding`.
- `Scribe.render(finding) -> str`; reject numeric/clause/chainage tokens outside locked payload.
- `Registry.resolve(scope, on_date) -> Resolution`; winner or explicit authority conflict.
- Discovery decorators: `register_extractor`, `register_engine(id, families)`.

## C3 — API

`GET /api/meta`; project create/list/import/run; jobs get; findings list/detail/review;
evidence crop/cells; coverage; chainage spine; unmapped headers/map; assurance scoreboard;
rules/restore; project export. Error body is `{code, message, detail}`. Mode is explicit
`REAL|SYNTHETIC`. Every response and fixture must preserve that mode.

## C4 — registry and policy

Provision, rule-card, severity, precedence and template records are schema-validated.
Provision records include authority, edition, effective/applicability window, scope,
parameter, threshold/unit, citation/page, provenance and tests. Precedence encodes the
Clause 1.4 ladder and issue-to-schedule map; Clause 1.3 uses Decimal half-up at 2 dp.
Severity is policy-owned; confidence calibration cannot alter it.

## C5 — design

Visual source is AGENTS.md §11 until `DESIGN.md` and Figma source are supplied. Required
components: PillNav, Button, Card, Sticker, Marquee, Ribbon, SeverityBadge, VerdictBadge,
EvidencePair, SkepticChips, LadderDiagram, StampBand, Watermark. Findings/exports carry
`MACHINE-GENERATED — FOR OFFICER REVIEW`; synthetic mode carries `SYNTHETIC`.

## Freeze status

Initial JSON Schemas, a starter OpenAPI file, C5 design contract, and synthetic meta fixture
are present. Pydantic models, complete schema-backed OpenAPI components, protocol stubs,
cross-validation and `contracts-v1.0.0` tag are pending. These files have not been validated;
do not begin worker implementation until validation passes. This is not yet a G0 pass.
