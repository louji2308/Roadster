# Contracts (current version 1.1.0; see `contracts/VERSION`)

This directory is the shared lane boundary. `models.py` contains the Pydantic C1 and C3
models; JSON Schema and OpenAPI define their wire forms. O freezes versions after schema,
fixture, and model parity review. Workers must code against the released version, not drafts.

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

`GET /api/meta`; project create/list/import/run; package upload; jobs get; findings
list/detail/review; evidence crop/cells; coverage; chainage spine; unmapped headers/map;
assurance scoreboard and detail; rules/restore; project export. `openapi.yaml` (1.1.0) defines 21 operations. Error body is `{code, message, detail}`. Mode is explicit
`REAL`. Every response and fixture must preserve that mode.

## C4 — registry and policy

Provision, rule-card, severity, precedence and template records are schema-validated.
Provision records include authority, edition, effective/applicability window, scope,
parameter, threshold/unit, citation/page, provenance and tests. Precedence encodes the
Clause 1.4 ladder and issue-to-schedule map; Clause 1.3 uses Decimal half-up at 2 dp.
Severity is policy-owned; confidence calibration cannot alter it.

## C5 — design

Visual source is constrained by AGENTS.md §11 and guided by the user-provided Figma PDF
reference documented in `contracts/design.md`. Required
components: PillNav, Button, Card, Sticker, Marquee, Ribbon, SeverityBadge, VerdictBadge,
EvidencePair, SkepticChips, LadderDiagram, StampBand, Watermark. Findings/exports carry
`MACHINE-GENERATED — FOR OFFICER REVIEW`.

## Freeze status

Version `1.0.0` was frozen at P0 (JSON Schemas, C3 OpenAPI response schemas, the C5 design
contract, Pydantic C1/C3 models, C2 protocols, and a synthetic findings fixture). The current
version is `2.0.0` (PLAN D-45: the SYNTHETIC mode value was removed, a breaking change), recorded in `contracts/VERSION` and `openapi.yaml`. Version 1.2.0 records the
additive fields and the AccuracyMetrics change made after 1.1.0 (see the description in `openapi.yaml`).
