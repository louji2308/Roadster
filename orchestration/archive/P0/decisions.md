Historical record. For current facts see docs/CURRENT-STATE.md.

# Roadster decisions (P0 seed)

| ID | Decision | Status / rationale |
|---|---|---|
| DP-01 | Roadster v2; no chatbot; autonomy ≤ Level 2 | Locked by IMPLEMENTATION_PLAN.md §3 |
| DP-02 | Local-only `make demo`; AWS is documented production path | Locked; no cloud processing assumed |
| DP-03 | Python 3.12 / FastAPI / Pydantic v2 / SQLAlchemy + SQLite WAL / uv; React 18 / Vite / TS / Tailwind v4 / pnpm | Locked by AGENTS.md §10; docs’ Postgres preference does not override |
| DP-04 | pdfplumber + pypdfium2; openpyxl; python-pptx; stdlib KMZ; optional heavier fallbacks off by default | Locked by IMPLEMENTATION_PLAN.md §3 |
| DP-05 | No LLM/VLM runtime; templated evidence-verified wording | Locked by AGENTS.md §2.2 and plan §3 |
| DP-06 | Strict Mode S | Locked; change only by human-authored DP-06-WAIVER |
| DP-07 | Public source repo by explicit Human approval; sample-derived material/private outputs excluded; O-only main merge, comms state, worker worktrees | Human directed O to edit AGENTS.md; Strict Mode S remains |
| DP-08 | C1–C5 owned by O; additive after P1 | Locked; initial schemas remain a P0 deliverable |
| DP-09 | Verdict/severity enums and severity policy as in plan | Locked |
| DP-10 | Four rule cards; no unsourced thresholds; provenance limits apply | Locked; licensed text/expert gate still applies |
| DP-11 | Design follows AGENTS §11; WORKFLOW motion/type changes are not adopted where conflicting | P0 application of source rank and protected constitution |
| DP-12 | T-minus clock and cut ladder | Locked; re-baselined in P0 plan |
| DP-13 | `tools/orch.sh` state protocol | Locked; O is implementing the protocol; usability gate remains open |
| DP-14 | Decimal quantities/chainage; half-up 2dp; stable finding IDs | Locked |
| DP-15 | No AGPL/Ultralytics; licence manifest required | Locked |
| DP-16 | Wilson intervals; frozen synthetic test seeds; no sample training/tuning | Locked |
| DP-17 | `roadster`, project code, IST timestamps, Indian money grouping | Locked |
| DP-18 | Sample-aware rules structure-driven/configurable | Locked; sample itself remains inaccessible to agents |
| P0-01 | Do not copy any sample-derived descriptions into source docs or work artifacts | Strict Mode S; source bundle is not yet safely separable |
| P0-02 | Use AGENTS design constraints until the actual DESIGN/Figma source is supplied | DESIGN.md is zero bytes; WORKFLOW is lower rank and cannot amend AGENTS |
| P0-03 | Do not change global safe-directory config; use approved Git operations within the repository | Sandbox requires escalation for `.git` writes; approved locally |
| P0-04 | Public source hosting is permitted by Human direction; public pushes still require confidentiality scan and exclude sample-derived/private output | Human answered “Edit the AGENTS.md” to the repo-visibility decision; O updated AGENTS §2.1.7 and DP-07 |
| P0-05 | Keep DP-02 local-only and DP-05 no hosted LLM/VLM in the shipped pipeline; build RAG as local registry + BM25/exact ID | Latest cloud-model request conflicts with AGENTS §2.1.6 and locked plan decisions; cloud path stays documentation-only |
| P0-06 | FigmaToCode may be used as an external scaffold tool; do not vendor/link its GPL-3.0 implementation; review generated files before inclusion | LICENSE: https://github.com/bernaferrari/FigmaToCode/blob/main/LICENSE (checked 2026-12-06); generated output licensing needs review |
| P0-07 | Use the user-provided Figma board/PDF as a visual reference, not a pixel-perfect spec; centralize replaceable design tokens and retain AGENTS §11 constraints | PDF reviewed 2026-12-06; exact font family is unavailable because text is Type 3 glyphs; Figma browser link was inaccessible |
| P0-08 | Any new image asset requires a complete worker description and explicit Human direction before sourcing, generation, or integration | Human instruction 2026-12-06; recorded in AGENTS §2.3 and §9.3 |
| P0-09 | Remove automated sample guard/hook; keep Demo/NH* ignored and require Human source review before public pushes | Human instruction 2026-12-06 |
| P0-10 | Notice supplied and reviewed; contract set frozen at v1.0.0 after schema, fixture, API-reference, config, and model-parity checks | Local Notice read 2026-12-06; main commit `9fdc037`; tag `contracts-v1.0.0` |
| P0 | 2026-12-06 12:00 IST | H waived L0B V bounce (stale commit list in report line 5); report approved as is at 7175602 |
