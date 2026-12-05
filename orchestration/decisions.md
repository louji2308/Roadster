# Roadster decisions (P0 seed)

| ID | Decision | Status / rationale |
|---|---|---|
| DP-01 | Roadster v2; no chatbot; autonomy ≤ Level 2 | Locked by IMPLEMENTATION_PLAN.md §3 |
| DP-02 | Local-only `make demo`; AWS is documented production path | Locked; no cloud processing assumed |
| DP-03 | Python 3.12 / FastAPI / Pydantic v2 / SQLAlchemy + SQLite WAL / uv; React 18 / Vite / TS / Tailwind v4 / pnpm | Locked by AGENTS.md §10; docs’ Postgres preference does not override |
| DP-04 | pdfplumber + pypdfium2; openpyxl; python-pptx; stdlib KMZ; optional heavier fallbacks off by default | Locked by IMPLEMENTATION_PLAN.md §3 |
| DP-05 | No LLM/VLM runtime; templated evidence-verified wording | Locked by AGENTS.md §2.2 and plan §3 |
| DP-06 | Strict Mode S | Locked; change only by human-authored DP-06-WAIVER |
| DP-07 | Private repo; O-only main merge; comms state; worker worktrees | Locked; Git root currently outside writable workspace |
| DP-08 | C1–C5 owned by O; additive after P1 | Locked; initial schemas remain a P0 deliverable |
| DP-09 | Verdict/severity enums and severity policy as in plan | Locked |
| DP-10 | Four rule cards; no unsourced thresholds; provenance limits apply | Locked; licensed text/expert gate still applies |
| DP-11 | Design follows AGENTS §11; WORKFLOW motion/type changes are not adopted where conflicting | P0 application of source rank and protected constitution |
| DP-12 | T-minus clock and cut ladder | Locked; re-baselined in P0 plan |
| DP-13 | `tools/orch.sh` state protocol | Locked; tool absent and not yet implementable against usable Git |
| DP-14 | Decimal quantities/chainage; half-up 2dp; stable finding IDs | Locked |
| DP-15 | No AGPL/Ultralytics; licence manifest required | Locked |
| DP-16 | Wilson intervals; frozen synthetic test seeds; no sample training/tuning | Locked |
| DP-17 | `roadster`, project code, IST timestamps, Indian money grouping | Locked |
| DP-18 | Sample-aware rules structure-driven/configurable | Locked; sample itself remains inaccessible to agents |
| P0-01 | Do not copy any sample-derived descriptions into source docs or work artifacts | Strict Mode S; source bundle is not yet safely separable |
| P0-02 | Use AGENTS design constraints until the actual DESIGN/Figma source is supplied | DESIGN.md is zero bytes; WORKFLOW is lower rank and cannot amend AGENTS |
| P0-03 | Git safe-directory config is not changed globally; no repo metadata outside writable root is modified | Workspace boundary; current Git operations fail |
