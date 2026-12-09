Superseded by PLAN.md and TODO.md (8 Dec 2026); kept for reference.

# WORKFLOW.md - Roadster product demo: screens, navigation, motion, storytelling

> v1.0 · 6 Dec 2026 · design + experience spec for the final demo. Sits beside `IMPLEMENTATION_PLAN.md` §7 and refines it; where this file and §7 differ, **this file wins for UI/UX** and §10 lists the amendments O must apply (motion, type, wording, new endpoints).
> Audience: O (planning), UI workers (building), V (visual QA), the presenter.

---

## 0. The one-sentence idea of the experience

**The product is a drafting room.** A DPR is a set of drawings, schedules and workbooks that must agree with one another. Roadster is the junior engineer who has laid every sheet on one table, read all of them, drawn a red revision cloud wherever two sheets disagree, and clipped the proof to each cloud — and then steps back so the senior officer can decide.

Everything in the UI is built from that metaphor: **sheets**, **title blocks**, **zone grids**, **dimension lines**, **revision clouds**, **stamps**, **margin notes**. A first-time judge understands the product from the metaphor before reading a single label.

**A first-time judge must be able to answer, within 20 seconds of seeing any screen:** *What am I looking at? Is it trustworthy? What should I do next?* Every screen is designed against those three questions (§9).

---

## 1. Design direction — "Survey-Sheet Pop"

Not modern-minimal, not antique: **a field surveyor's drawing board run through a sticker book.** Technical-pen linework, stencil lettering and dimension arrows, set on pastel paper and punctuated by loud flat stickers. It should feel *made by hand by someone who knows roads*, then engineered to the pixel.

### 1.1 Principles
1. **Evidence is the hero.** Chrome recedes; source crops, values and citations get the largest, calmest surfaces.
2. **Show the work, hide the machinery.** Progressive disclosure: one idea visible, the next one a hover/click away — never a wall.
3. **One thing moves at a time.** Motion explains cause and effect, directs the eye, then stops (§2).
4. **Honesty is visible.** Unknowns, misses, unread pages and synthetic data are shown as clearly as successes.
5. **Hand-made on the outside, rigorous inside.** Expressive on the cover and section banners; strict grid, tabular numerals and fixed rhythm in data views.
6. **Every pixel carries a job.** Decoration must also be a label, a legend, a state or a landmark.

### 1.2 Foundation (inherits `DESIGN.md`; deviations are explicit)
| Element | Rule |
|---|---|
| Paper | Section bands `#dceeff` (Sky Wash) / `#ffffff` / `#cccccc`, flat; faint **drafting grid** drawn as 1px lines at 8% black (flat colour, not a gradient) |
| Ink | `#000000` 1px technical-pen outlines on every card, control, sticker |
| Palette | The six sticker colours used **together**: Electric Blue `#4da2ff` (construction lines & washes only, never CTA/link), Mint `#55db9c` (checkmark sticker only), Lavender `#e9ccff`, Ember `#fb4903` (**the red pen**: revision clouds, Critical), Sunburst `#ffd731` (highlighter, Major), Voltage Violet `#5c4ade` (authority conflict, secondary CTA) |
| Shape | Pills for nav/buttons/tags (1600px); cards 20–40px; **no card radius < 16px** |
| Depth | **No gradients, no `box-shadow`.** Lift is a *hard-offset flat layer* (a second outlined shape translated 4–6px behind) — never a blur |
| Texture | Paper grain as a flat low-opacity noise PNG/SVG overlay at 4% (allowed: not a gradient) |
| Width | Page max 1440px; display type needs room |

### 1.3 Typography (all self-hosted woff2 via `@fontsource`; Latin subset; ≤ 6 files total)
| Role | Family (OFL) | Used for | Notes |
|---|---|---|---|
| **Hero display** | Bowlby One | "Roadster", sheet titles | 200–640px, line-height 0.75–0.80 (Slush rule), cover/section banners only |
| **Stencil** | Big Shoulders Stencil Display (700/800) | Sheet labels, tab labels, stamps, severity words, title-block fields | Road-marking/plan-stencil feel; letter-spacing 0.06em; UPPERCASE only |
| **Pen note** | Caveat (600) | Margin notes, "what you're looking at" captions, redline remarks, arrows' labels | Never for data or instructions that must be exact; min 18px |
| **Interface** | Hanken Grotesk (500/700) | Body, buttons, table text, tooltips | 14–16px; tight tracking −0.01em; buttons +0.03em |
| **Figures** | IBM Plex Mono (500) with `tnum` | Chainages, values, citations, counters, page refs | Fixed-width so numbers never jitter while counting |

Mixing rule: **max three families per screen** (display or stencil + interface + figures; Caveat only as the margin note).

### 1.4 Signature devices (reused everywhere so the product feels designed, not assembled)
| Device | What it is | Where |
|---|---|---|
| **Sheet frame** | Double-line border, corner registration marks, **zone letters (A–F) and numbers (1–6)** along the edges | Cover, Sheet 2, Dashboard, printed exports |
| **Title block** | Bottom-right box: Project · Sheet · Revision · "Drawn by: Roadster (machine) · Checked by: ______ (officer)" | Every workspace tab (compact), exports |
| **Dimension line** | Line with arrows and a number; the visual verb for "this value" | Evidence pair, chainage spine, tags |
| **Revision cloud** | Scalloped Ember outline | Marks every discrepancy: cover drawing, evidence crops, spine |
| **Stamp** | Rotated rubber-stamp, stencil type, lands with a "thunk" | MACHINE-GENERATED, SYNTHETIC, FOR OFFICER REVIEW, DEMOTED, CONFIRMED |
| **Margin note** | Caveat annotation with a hand-drawn arrow | Plain-language caption on every view (toggle `N`) |
| **Chainage tick** | `0+000 … 5+000` tick scale | Process line, spine, progress bars along a road |
| **Index tabs** | Folder-divider tabs | Workspace tab strip |

---

## 2. Motion system

Motion is a *teaching tool*: it shows what is happening (reading, aligning, comparing), proves what is real (evidence appears where the value lives) and gives the product personality. **This amends `DESIGN.md`/AGENTS §11, which allowed only marquee + hover** (see §10-A1).

### 2.1 Rules
1. **One thing at a time.** On any hover/click only one element animates in the foreground; any open sibling closes first (160ms) before the next opens.
2. **Cause → effect → rest.** Every animation starts from a user action or a data event and ends in a stable still state. No perpetual loops except: marquee, the scroll-cue bob, the live "scanning" stripe while a job runs.
3. **Animate only** `transform`, `opacity`, `stroke-dashoffset`, `clip-path`, `stroke-width`. Never `width/height/top/left`, never blur, never gradients.
4. **Durations:** micro 120–180ms · standard 240–320ms · narrative 600–1200ms · cover draw-on ≤ 4.4s total. Presenter speed control ×1 / ×0.6 / ×2.
5. **Skippable and replayable.** Any key/click completes an intro instantly; returning visitors get a 1.2s version; `R` replays.
6. **`prefers-reduced-motion`:** no draw-on, no pulses, no parallax; replaced by instant state + 120ms opacity fade. Information is never carried by motion alone.
7. **Respect the room.** No sound. Nothing flashes more than once per second.

### 2.2 Easing
`--ease-ink: cubic-bezier(.2,.8,.2,1)` (reveals) · `--ease-stamp: steps(1) then cubic-bezier(.3,1.6,.5,1)` (thunk with 8% overshoot) · `--ease-plot: cubic-bezier(.4,0,.2,1)` (data) · `--ease-out-quick: cubic-bezier(.3,0,.3,1)` (close).

### 2.3 Motion vocabulary (the named, reusable set — built once in `ui/src/motion/`)
| Name | Looks like | Trigger | Spec |
|---|---|---|---|
| **Ink-in** | Pen draws a path | Cover, Sheet 2 stations, skeleton loading, leader lines | `pathLength=1`, `stroke-dashoffset 1→0`, 240–900ms, ease-ink |
| **Write-on** | Handwritten note appears left→right | Margin notes, captions | `clip-path: inset(0 100% 0 0)→inset(0)`, 40ms/char cap 800ms |
| **Redline** | Red pen circles the discrepancy | Opening an observation; spine disagreements | Ember revision-cloud path Ink-in 520ms around each value's bbox, then a 1.04 scale settle |
| **Stamp** | Rubber stamp drops, slightly rotated | Mode banners, CONFIRMED, DEMOTED, certificate seal | `scale 1.4→1`, `rotate −8°→−3°`, opacity 0→1, 180ms ease-stamp; 1 frame of 2px "ink bleed" outline |
| **Peel** | Sticker lifts off paper | Card/tag hover | `translate(-3px,-3px)` of the card + hard-offset back layer revealed (no shadow) · 140ms |
| **Unfold** | Pill becomes card | Cover tags, accordions | FLIP `clip-path` + `transform` from pill rect to card rect · 280ms ease-ink; content stagger 40ms |
| **Plot** | Data marks grow from baseline | Every chart on enter/update | Bars scaleY/X from 0 (stagger 30ms), lines Ink-in, dots pop `scale 0→1` with overshoot, heatmap cells fade in diagonal wave 12ms/cell |
| **Tick-up** | Numbers roll | KPIs, counters | Odometer digits (translateY), monospaced; 600ms; skips if value change < 2 |
| **Pin** | Marker drops onto a line | Chainage spine, map markers | `translateY −24→0`, 160ms ease-stamp, tiny squash |
| **Scan** | Light-blue band sweeps | While a stage is *Reading* | 2px Electric Blue line translates across page thumbnails, 1.4s linear loop (only loop besides marquee) |
| **Snap** | Scattered marks join a line | Sheet 2 "Align" station | Markers translate from random offsets to their chainage, 520ms, 30ms stagger |
| **Gate-pass** | Dots pass through seven gates; some fall | Funnel / Skeptic | Dots travel the path; failing dots drop with gravity-ease and fade at the gate where they fail |
| **Sheet-turn** | Drawing sheet slides up like being pulled over the table | Scroll to Dashboard, enter workspace | `translateY(100%→0)` of the next sheet with frame registration marks aligned · 520ms |
| **Index-slide** | Active folder tab rises | Workspace tab change | Tab `translateY −4px` + underline Ink-in; panel cross-fade 160ms (no slide, to keep reading stable) |

### 2.4 Implementation notes
React + `motion` (Framer Motion) for orchestration and FLIP; SVG for all drawings and charts (plain SVG components, no chart library); CSS custom properties for easing/duration so Presenter speed is one variable (`--speed`). One `useReducedMotion()` gate at the root. Every motion primitive is demonstrated on `/kit/motion` (review page for V). Performance budget: 60fps on a mid laptop with the cover running; no long task > 50ms during animation; total animation JS ≤ 40 kB gz.

---

## 3. Information architecture and navigation

```mermaid
flowchart LR
  subgraph HOME["/  (one scroll, three sheets)"]
    C["Sheet 1<br/>Cover"] --> H["Sheet 2<br/>How a DPR is read"] --> D["Sheet 3<br/>Dashboard<br/>(workspaces)"]
  end
  D -- "New workspace" --> W1["Wizard<br/>(3 steps)"] --> O
  D -- "Open" --> O
  subgraph WS["/w/:code  (workspace)"]
    O["Overview"] --- P["Package"] --- F["Observations"] --- S["Chainage"] --- V["Coverage"] --- R["Rules"] --- A["Assurance"] --- X["Reports"]
  end
  F --> E["Evidence viewer (full page)"]
```

### 3.1 Global chrome (identical on every screen)
- **Top bar (pill nav, 1px ink):** logo badge "S" · **Dashboard** · **How it works** · workspace switcher (pill dropdown, current workspace code) · mode badge (**REAL** / **SYNTHETIC**) · `N` margin-notes toggle · Presenter (`P`).
- **Black marquee strip** (top): `MACHINE-GENERATED · EVERY FINDING IS FOR OFFICER REVIEW · ASSISTS, NEVER REPLACES ·` — the only perpetual loop; pauses on hover.
- **Workspace tab strip** (index tabs, stencil caps): `OVERVIEW · PACKAGE · OBSERVATIONS · CHAINAGE · COVERAGE · RULES · ASSURANCE · REPORTS`. Order = the officer's natural journey (*what did we receive → what did we find → can we trust it → what do I send*).
- **Title block** (bottom-right of each tab): project code · revision · tab name · "Drawn by Roadster · Checked by officer".
- **Footer line:** "Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement."

### 3.2 URLs and deep links
`/` · `/#how` · `/#dashboard` · `/w/:code/overview` · `/w/:code/package` · `/w/:code/observations[/:id]` · `/w/:code/chainage[?from&to&basis]` · `/w/:code/coverage` · `/w/:code/rules[/:ruleId]` · `/w/:code/assurance` · `/w/:code/reports` · `/w/:code/evidence/:claimId` · `/demo` (presenter overlay). Every observation, chainage window and rule has a shareable deep link (stored with workspace so a reopened session lands exactly where the officer left).

### 3.3 Keyboard
`g` then `o/p/f/c/v/r/a/x` jump to a tab · `j/k` next/previous observation · `c` confirm · `n` not useful · `r` resolved · `f` follow-up · `e` open evidence · `/` search · `N` margin notes · `P` presenter · `?` shortcut sheet · `Esc` close/skip.

---

## 4. Screens

Each screen below states: **the question it answers · layout · content and charts · interaction · motion · states · data**. "Lane" = who builds it per the plan.

### 4.1 Sheet 1 — Cover: "The drafting table"
**Question answered:** *What is this, who is it for, why should I trust it?* — in five seconds, without reading a paragraph.

**Layout (1440×900 reference)**
```
┌ A ───── B ───── C ───── D ───── E ───── F ┐   ← zone letters
1 [S] Dashboard · How it works      REAL|SYNTHETIC   N  P
  ┌────────────────────────────────────────────────────┐
2 │ Roadster                       ⚑ Confidential by design │
  │ Roadster — agreement             ⚑ Costs almost nothing   │
3 │ A second pair of eyes for     ┌─ pen drawing ────────┐ │
  │ every page of a DPR.          │ plan ~~~~~ bridge ═╦═╦═│ │
4 │ Reads everything. Shows its   │ section  ⌒revision⌒   │ │
  │ evidence. The officer decides.└──────────────────────┘ │
5 │ ⚑ Every observation proves itself   ⚑ Sorted by what matters │
  │ ⚑ Says "cannot tell"   ⚑ Officer decides   ⚑ Proves accuracy │
6 │ [ Open dashboard ↓ ]                ┌ TITLE BLOCK ────────┐ │
  └─────────────────────────────────────┴─────────────────────┘
```
**The drawing (hero image)** — a single SVG, technical-pen black on Sky-Wash paper, Electric Blue dashed construction lines, **marked "ILLUSTRATIVE — NOT PROJECT DATA"** in the margin: (1) *plan view* of a highway alignment with chainage ticks `0+000 → 5+000`; (2) *elevation* of a three-span bridge with piers, girders, a dimension chain; (3) *cross-section* of the carriageway (shoulders, median, widths). Hand-lettered notes (Caveat): "Does Sheet B agree with Chapter 6?" with an arrow to a **revision cloud** around two callouts — "3 spans" vs "4 spans" — the product's whole purpose in one glance. A **FOR OFFICER REVIEW** stamp sits at the title block.

**Headline block:** `Roadster` (Bowlby One, ~200px, lh 0.8) · pen line "Roadster — Sanskrit for *agreement, consistency*" · subhead (Hanken 24px): "A second pair of eyes for every page of a Detailed Project Report." · support line: "Reads the whole submission. Shows its evidence. Leaves the decision to the officer."

**The seven tags ("survey flags")** — collapsed by default as small pills with a sticker icon and 2–4 words; *nothing else is visible*. Each is tied by a leader line to a feature of the drawing:
| # | Collapsed label | Opens to (headline → body) | Proof chip (must link to a real artefact) | Anchored to |
|---|---|---|---|---|
| 1 | **Confidential by design** | "Your documents stay on your machine." → "Everything is read locally. Nothing is sent to a cloud service or an AI provider." | `Runs offline` → network-denied e2e test | Padlock sticker on title block |
| 2 | **Costs almost nothing** | "No per-page AI bill." → "Open-source software on an ordinary computer. No GPU, no API fees." | `CPU only · <n> min per project` (from run report) | Coin sticker by the legend |
| 3 | **Every observation proves itself** | "Document, page, table, value, clause — side by side." → "Each observation carries the exact source crop and the rule it relied on." | `Evidence on every observation` → schema test | Dimension line on the section |
| 4 | **Sorted by what matters** | "Start where approval is at risk." → "Critical, Major, Minor, Advisory — ranked, filterable, explained." | `4 severity tiers` | Severity flags on the cloud |
| 5 | **Says "cannot tell" when it cannot** | "It abstains instead of guessing." → "Unreadable pages and conflicting rules are named, never hidden." | `Coverage certificate` | Hatched "page not readable" patch on the plan |
| 6 | **The officer decides** | "Machine drafts. Officer signs." → "Every line is marked for review. Confirm, reject or defer — each choice is recorded." | `Audit trail` | "Checked by: ____" box |
| 7 | **Proves its own accuracy** | "Tested against planted errors with known answers." → "Hits and misses are published, with intervals." | `Accuracy card (synthetic, labelled)` | Scale bar with error ticks |

*A proof chip ships only if the artefact it names exists and passes; otherwise the chip is removed.*

**Hover behaviour (the "one at a time" rule — formal state machine)**
`idle → intent(120ms hover/focus) → closing-others(160ms) → leader-draw(240ms) → unfold(280ms) → open → (leave 200ms) → fold(180ms) → idle`. Only one tag may be in `open`. Touch: tap toggles. Keyboard: `Tab` focuses (opens), `Esc` closes, arrows move to next flag. Expanded cards grow toward free space (collision-aware, never over the headline). The anchored drawing feature **pulses once** (stroke 1px→2.5px→1px, 400ms) as the card opens, so the eye connects claim to picture.

**Cover choreography (first visit, ms from load)**
| t | Event |
|---|---|
| 0–600 | Sheet frame Ink-in clockwise; zone letters/numbers tick in (20ms stagger) |
| 300–900 | Headline rises (opacity + 12px), pen line Write-on — **text is readable by 0.9s** |
| 600–1800 | Plan alignment Ink-in; chainage ticks Pin at 100ms intervals |
| 1500–2600 | Bridge elevation: deck, piers drop, girders; dimension chain draws left→right |
| 2400–3200 | Cross-section and widths |
| 3000–3800 | Margin notes Write-on |
| 3800–4400 | **Revision cloud** Ink-in (Ember) → **FOR OFFICER REVIEW** Stamp lands |
| 2800–4200 | Seven flags appear one by one (120ms stagger), collapsed |
| 4200 | "Open dashboard ↓" Peel-pops; thereafter a slow 2px bob |
| 10s idle | **Idle tour:** each tag opens for 4s, one at a time, then folds; stops on any pointer/keyboard input; also the presenter's auto-play |

**Sheet 2 teaser:** a "Sheet 2 of 3 — how a DPR is read ↓" tab peeks at the bottom edge.
**Scroll-to-dashboard button:** sticker pill, filled black, "Open dashboard ↓". Click → **Sheet-turn** to Sheet 3 (skipping Sheet 2 is allowed; Sheet 2 is reachable by `How it works`).
**States:** reduced motion = full drawing static, tags collapsed, no idle tour. **Lane:** L1D (page), L0B (primitives), L4C (polish).

### 4.2 Sheet 2 — "How a DPR is read" (second screen, same scroll)
**Question answered:** *How does it work, and does it answer NHAI's brief?*

**Zone A — The five stations** (a surveyor's chain stretches across the sheet, stations at chainage ticks `0+000 … 4+000`; scroll progress pulls the chain; **one station is expanded at a time**, previous ones compress to a numbered flag):
| Station | One sentence | Micro-animation |
|---|---|---|
| 1 **Read** | "Every page, table, workbook and map is opened and typed." | Page thumbnails flip into a stack; **Scan** line sweeps; tables highlight in Electric Blue |
| 2 **Align** | "Every value is placed on one chainage line — existing and design kept apart." | **Snap**: scattered markers from four documents slide onto the line |
| 3 **Compare** | "Documents are compared the way the contract ranks them." | Two values meet; the **precedence ladder** (Clause 1.4) lights the governing rung |
| 4 **Challenge** | "Seven tests try to disprove each finding before an officer sees it." | **Gate-pass**: 120 dots enter, 7 gates, a handful survive — counts are real numbers from the last run once available |
| 5 **Show** | "Evidence beside evidence, with the officer in control." | Evidence pair slides in; **Stamp** lands: FOR OFFICER REVIEW |

**Zone B — "NHAI asked → Roadster shows"** (table, five rows from the Notice §Details i–v; each row has a build-status chip — **Built / Partial / Roadmap** — set from reality at G4, never optimistic):
extraction · technical validation · schedule validation · completeness & consistency · structured observations. Hover a row → the corresponding station on the chain lights (**Peel** + station pulse). A single link per row jumps to the live screen.

**Zone C — "What Roadster will not do"** (three stamped strips): *Not a chatbot.* · *Never approves anything.* · *Never guesses a clause it cannot find.* (+ "Never scales a drawing for a value.")

**Zone D — Built to grow** (one line + tiny diagram): "A new circular is one data file. A new check is one plug-in." — drawing of a rule card slotting into a rack. **Lane:** L1D (static) → L4C (animation).

### 4.3 Sheet 3 — Dashboard: "The plan chest" (workspaces)
**Question answered:** *Which projects are on the table, where does each stand, and how do I start another?*
A **workspace** is one project: its own folder of documents, its own database, its revisions, reviews, rules history and exports. Nothing is shared between workspaces. (UI word "workspace" = API `project`.)

**Layout**
```
Sheet 3 of 3 · DASHBOARD                                  [ search ] [ sort ▾ ] [ filter ▾ ]
Across all workspaces:  3 projects · 4 212 pages read · 168 observations · 71% reviewed   (Tick-up)
┌ ─ ─ ─ ─ ─ ─ ─ ┐ ┌───────────────┐ ┌───────────────┐ ┌───────────────┐
│  ＋            │ │ DEMO-A ▮SYNTH │ │ DEMO-B ▮SYNTH │ │ <code> ▮REAL  │
│ New workspace  │ │ ◔ stage ring  │ │ ...           │ │ ...           │
│ (blank sheet)  │ │ ▇▇▃▂ severity │ │               │ │               │
└ ─ ─ ─ ─ ─ ─ ─ ┘ │ ◐ reviewed    │ │ [ Open ]      │ │ [ Resume ]    │
                  └───────────────┘ └───────────────┘ └───────────────┘
Portfolio heatmap (appears with ≥ 2 workspaces): workspaces × severity — "where is the risk concentrated?"
```
**Workspace card** (styled as a plan-chest folder tab): project code (mono) · plain project name · **mode badge** (REAL / SYNTHETIC) · **stage ring** (7-stage progress as a ring with the current stage named) · **severity mini-bar** (4 colour segments) · **review donut** (open/confirmed/not useful/resolved) · "Last activity 14 min ago" · revision chip `Rev 2` · primary button (**Open** / **Resume** if a run is paused / **Running…**). Overflow menu: *Re-run*, *Duplicate as new revision*, *Export*, *Archive*, *Delete* (type the code to confirm).
**"New workspace" card:** dashed outline blank sheet; **hover:** a pencil traces the dashed border once (Ink-in) and the sheet Peels; click → wizard (§4.4).
**Interaction:** hover card → Peel + mini-bars Plot replay; click severity segment → opens that workspace's Observations pre-filtered; sort by last activity/ risk/ progress.
**Empty state:** an empty drafting table; margin note "No drawings on the table yet. Start with a sample package or your own."; two buttons: *Create workspace*, *Load the demo workspaces*.
**Storage rule (shown as a small footnote on the card):** "Stored on this computer in its own folder."
**Lane:** L1D (shell, fixtures) → L3C (portfolio heatmap). **Data:** `GET /api/workspaces` (new).

### 4.4 New workspace wizard — "Open a new drawing file"
A full-width sheet slides over (Sheet-turn); a **three-link chain** shows steps. Left: the form. Right: a live **preview of the title block** that fills in as the user types (so the user sees the project take shape).
1. **Identify** — project code · project name · bid/DPR date (drives which code editions apply — helper text: "Used to pick the right edition of each code") · chainage limits (optional; "Auto-detect from Schedule A" toggle).
2. **Add the package** — drop zone *or* "Choose a folder on this computer" *or* "Use a sample package" (synthetic seeds with a label). Files appear as a typed list: each row animates in with a type chip (Report · Schedule A–D · TCS schedule · Cost workbook · Curve workbook · Map (KMZ) · Slides · Drawing · Not recognised). Unrecognised files are flagged amber with "We will list this as not read." Privacy line: **"Files are read on this computer only."**
3. **Review and start** — summary of what will happen (7 stages, rough time from the last benchmark), checkbox "I understand findings are for officer review", **Start reading**. On click the sheet lands on Overview in *Running* state.
**Validation:** inline, plain ("Chainage limits must read like 0+000 to 85+250."). **Lane:** L2D (wizard) with API `POST /api/workspaces`.

### 4.5 Workspace · OVERVIEW — "Site office wall"
**Question answered:** *What has been done, what was found, and where should I look first?* This is the screen that makes a new workspace's whole story readable at a glance — including a project that has only just started.

**Layout**
```
[ DEMO-A · Corridor demo ▮SYNTHETIC ]  Rev 2 ▾   [ Pause ] [ Run again ]        Last run 14:32 IST
PROCESS LINE   0+000 ●Received ─ ●Typed ─ ●Read ─ ◉Aligned ─ ○Compared ─ ○Challenged ─ ○Ready  5+000
KPIs  [Documents 14] [Pages read 1 204 / 1 236] [Claims 38 912] [Observations 41 ▇▇▃▂] [Reviewed 29%] [Coverage 97%]
┌ Where the observations are (heatmap) ┐ ┌ How observations survived (funnel) ┐
│ rows: rule family · cols: document   │ │ 612 candidates → 184 survived →     │
└──────────────────────────────────────┘ │ 41 raised → 12 confirmed            │
┌ Review progress (step line) ┐ ┌ Status (donut) ┐ ┌ Next up ─────────────────┐
│ opened vs reviewed over time│ │ open/confirmed…│ │ 6 Critical await review → │
└─────────────────────────────┘ └────────────────┘ └───────────────────────────┘
Activity feed (what changed, by whom, when)                                      [title block]
```
- **Process line** (hero of this tab): seven stations on a chainage scale — *Received · Typed · Read · Aligned · Compared · Challenged · Ready for officer*. Done = solid ink dot with tick; current = ringed dot with the **Scan** stripe and live counter ("Reading page 412 of 1 236"); upcoming = hollow. Click a station → drawer with that stage's numbers (e.g., Typed: pages by type; Read: tables found, unreadable pages; Challenged: refutation outcomes). A **paused/resumed** job shows a "Resumed from stage Aligned" stamp (jobs are resumable).
- **KPI tiles:** large mono numerals with **Tick-up**; each has a plain subtitle ("pages the system could read"). The Observations tile embeds the four-segment severity bar; clicking a segment opens the queue filtered.
- **Heatmap "Where the observations are"** (rule family × document): darker cell = more observations; click a cell → filtered queue. Caption: "Darker means more observations. Click a square to see them." Rows sorted by total; empty rows collapsed.
- **Funnel "How observations survived":** candidates → survived seven tests → raised after severity policy → confirmed by officers. Hovering a gate shows how many each test removed (e.g., "Basis test removed 203 — existing vs design chainage differences"). **Gate-pass** animation on first view. This chart is the proof that the system fights its own false alarms.
- **Review progress:** step line (opened vs reviewed) plus a thin target line; **donut** for status (Open / Confirmed / Not useful / Resolved / Follow-up) with centre figure "29% reviewed".
- **Next up card:** the single most useful next action (computed): e.g., "6 Critical observations are waiting. Open the queue." Plain verb buttons only.
- **Activity feed:** reverse-chronological, plain sentences ("Officer R. confirmed OBS-0173", "System re-ran after Rev 2 upload"), each linking to the object.
- **Running state:** KPI tiles fill progressively; charts render with **skeleton drawings** (pencil outlines that Ink-in, no shimmer); the page is usable before the run ends (data appears as stages complete).
- **Data:** `GET /api/workspaces/:code/overview` · `…/pipeline` (poll 1s; or SSE) · `…/funnel` · `…/heatmap` · `…/review-progress` · `…/activity` (all new, additive). **Lane:** L2D (shell + process line), L3C (funnel/heatmap polish).

### 4.6 Workspace · PACKAGE — "What we received"
**Question answered:** *Did the system actually read everything I gave it?*
- **Left — documents table** (sortable): Document · Type chip · Pages · **Read bar** (read / partly / not read, stacked) · Tables found · Revision · Notes (plain, e.g., "6 scanned pages not read"). Row hover → the corresponding pages light up in the heatmap on the right (one at a time).
- **Right — page-readability heatmap:** every page of every document as a small square in reading order, grouped per document. Colours + **patterns** (not colour alone): *Read* ink-outlined white · *Read, low confidence* Sunburst · *Not readable* Ember with diagonal hatch · *Drawing page (text only)* Lavender · *Blank* Soft Mist. Hover a square → tiny page thumbnail + reason; click → **Evidence viewer** on that page with extracted claims overlaid.
- **Header mapping panel** (collapsible): "Columns we did not recognise" — each unrecognised header with a dropdown of known fields; saving writes a local override and re-reads only affected tables (**private; never leaves the machine**).
- **Motion:** squares **Plot** in a diagonal wave on load; unreadable squares pulse once.
- **Data:** `…/package` (documents + page grid), `…/unmapped-headers`. **Lane:** L1D shell → L3C.

### 4.7 Workspace · OBSERVATIONS — "The review desk" (the main event)
**Question answered:** *What does the system think is wrong, how sure is it, and why should I believe it?*

**Layout (three zones, one scroll each)**
```
MACHINE-GENERATED · FOR OFFICER REVIEW ─────────────────────────────────────────────────
┌ QUEUE (360px) ───────────┐ ┌ DETAIL ───────────────────────────────────┐ ┌ CONTEXT (320, collapsible)┐
│ filters: severity ▾ …    │ │ ▮CRITICAL  Values disagree   OBS-0173     │ │ Similar observations     │
│ search /                 │ │ "Schedule B states 3 spans …; Chapter 6 …" │ │ Provision & edition      │
│ ▮ OBS-0173 …    ●●●○     │ │ ┌ EVIDENCE A ┐  ≠  ┌ EVIDENCE B ┐ (cloud) │ │ Audit trail              │
│ ▮ OBS-0172 …    ●●○○     │ │ │ crop+value │      │ crop+value │         │ └──────────────────────────┘
│ …                        │ │ Governing source: ladder ▸ Schedule B     │
└──────────────────────────┘ │ How we got here ▸ · Skeptic 7/7 ▸ · Action │
                             │ [Confirm] [Not useful ▾] [Resolved] [Follow-up] [Remarks] │
                             └────────────────────────────────────────────┘
```
**Queue row:** severity sticker (colour + word + icon — never colour alone) · plain headline (one sentence) · document chips · chainage (mono) · confidence as 4 dots (High/Med/Low text on hover; numeric on request) · status mark. Ranked by severity → confidence → chainage. Filters: severity, verdict (plain names, §6), rule, document, status, chainage range; free-text search.

**Detail — in reading order**
1. **Headline sentence** in descriptive form: *"Schedule B (p. 14, row 7) states 3 spans of 47.30 m. Chapter 6 (p. 212) states 4 spans of 35.00 m."* — no verdict-first wording, no unsupported claim.
2. **Evidence pair:** two real source crops side by side (PDF region or spreadsheet cell neighbourhood), each with its **extracted value** and **normalised value** beneath ("3 × 47.30 m → 141.90 m"), and a dimension-line connector with a drawn **≠**. On open: **Redline** circles each value inside its crop, then the ≠ Ink-ins. Click a crop → Evidence viewer (full page, pan/zoom).
3. **Why this matters** — one template sentence tied to the rule family.
4. **Governing source (the Clause-1.4 ladder):** vertical ladder of contract ranks with the governing rung highlighted and a caption "At DPR stage this is a prediction of what governs." If it cannot be decided: "Precedence ambiguous" with the reason.
5. **How we got here** (collapsed): a small node-link diagram: *Source cell → value → normalised value → comparison → rule → finding*; each node hover shows the exact token/clause. This is the explainability proof.
6. **Skeptic strip:** seven small chips (Basis · Revision · Definition · Second read · Provision · Subtotal · Rounding) — ✓ cleared, ↓ downgraded (with reason), — not applicable. Headline: "Survived 6 of 6 applicable tests."
7. **Suggested action** — one imperative sentence for the DPR consultant.
8. **Review controls:** `Confirm` · `Not useful ▾` (reason list, §6) · `Resolved` · `Follow-up` · `Remarks`. Each action fires a **Stamp** (CONFIRMED etc.) and advances the queue; undo for 8s.

**Variants (same frame, different centre)**
| Verdict | Centre treatment |
|---|---|
| Values disagree / below code limit | Evidence pair + ≠ |
| **Difference explained** | Pair + connector labelled "same value, different basis" with the explanation sentence; low-key Lavender; *shown, not hidden — the officer sees what was ruled out* |
| **Two rules, no winner** (authority conflict) | **Split card**: two provisions side by side (authority, edition, date, window) in Voltage Violet frames; below, the **resolver flow** (6 steps as a mini-flowchart with the step where it deadlocked highlighted); an **officer-decision** control: "Which provision do you apply?" |
| **Cannot be decided from the documents** | Evidence + "What the officer must resolve" list with the missing item named |
| **Checked — consistent** | Checkmark sticker; used only in coverage summaries, never as a headline "all clear" |

**Motion:** queue rows slide in (Plot-style stagger 20ms); selecting a row cross-fades detail 160ms (no sliding the whole pane); Redline + ≠ as above; Skeptic chips tick in left→right 60ms stagger; confirm → Stamp; next row auto-selects. **Data:** `GET /api/projects/:id/findings`, `/findings/:id`, `/evidence/:claimId/crop|cells`, `POST …/review`. **Lane:** L2D (core), L4C (polish).

### 4.8 Workspace · CHAINAGE — "The spine"
**Question answered:** *Where along the road do the documents disagree?*
- **Chart:** a horizontal **lane chart** over the project's chainage axis (zoomable with a minimap). One lane per source (Report · Schedule B · Schedule C · TCS · Cost workbook · Map · Drawings). Structures appear as glyphs (bridge, culvert, interchange) at their chainage; where lanes disagree, glyphs are linked by a thin Ember line and wrapped in a **revision cloud**. Basis toggle **Existing / Design** moves markers with a smooth **Snap** (that animation *is* the explanation of why two chainages can both be right).
- **Interaction:** drag to zoom a window; hover a glyph → tooltip with value + page; click → Observation; filter by structure type; "Show only disagreements".
- **Motion:** lanes unroll top→bottom, markers **Pin** in lane by lane (≈ 900ms total on first view); revision clouds Ink-in last.
- **Caption:** "Each row is a document. A red cloud means the documents disagree at that chainage."
- **Data:** `…/chainage-spine`. **Lane:** L3C.

### 4.9 Workspace · COVERAGE — "The inspection record"
**Question answered:** *What did the system check, and what did it not?* (This is what lets an officer trust silence.)
- Styled as an **inspection certificate**: header "COVERAGE RECORD — MACHINE-GENERATED" **Stamp**; project block; run id/date/version.
- **Per-rule stacked horizontal bars:** eligible items = full bar; segments *Checked · Not assessed · Reviewed by officer*; numbers in mono at right; sorted by "not assessed" descending (so gaps rise to the top). Hover a segment → the reason (e.g., "Header not recognised").
- **Per-document coverage heatmap row** (compact reuse of the Package heatmap).
- **"Pages we could not read"** list: document, page, reason, link to the page.
- **Plain headline sentence** at top: "97% of 1 236 pages were read. 14 pages were not, and are listed below." (computed, never hand-written).
- **Print/export** as the certificate PDF (same layout).
- **Motion:** bars **Plot** left→right staggered; seal **Stamp** after bars finish. **Data:** `…/coverage`. **Lane:** L3C.

### 4.10 Workspace · RULES — "The rulebook"
**Question answered:** *Which rules are running, how reliable are they, and what happens when one misbehaves?*
- **Registry table:** Rule · Family · **Provenance chip** (A primary text · B official circular · C secondary — C = Advisory only) · Authority & edition · Severity cap · Status (Active / **Demoted**) · **Not-useful sparkline** with the tier budget as a dashed line.
- **Edition timeline** (select a parameter, e.g., shoulder width): horizontal Gantt of every edition/circular with its applicability window, and a **vertical marker at the project's bid date**; overlapping windows without a ranking are shaded Voltage Violet = "authority conflict zone". Caption: "Which version of the code applied on the date this project was bid?"
- **Circuit breaker:** when a rule's not-useful rate crosses its budget (min 5 reviews) the row **Stamps DEMOTED**, severity drops to Advisory, an entry appears in the log ("Demoted after 4 of 6 reviews marked not useful"), and an officer-only **Restore** button appears. The sparkline's dot at the breach point pulses once.
- **Data:** `GET /api/rules`, `POST /api/rules/:id/restore`, `…/provision-timeline` (new). **Lane:** L2B (data) → L3C (UI).

### 4.11 Workspace · ASSURANCE — "The accuracy card"
**Question answered:** *How well does this actually work — and where does it fail?*
- **Stamped SYNTHETIC** watermark across the card whenever the data are from planted-error runs (always, in the repo build). A line below: "Planted errors with known answers. Not a prediction for any specific project."
- **Recall by defect family** — **forest plot**: dot = measured recall, whisker = 95% (Wilson) interval, families sorted; same for **precision**. Colour by tier. Hover → counts (n, hits).
- **Planted vs found matrix** (heatmap): rows = planted defect family, columns = *Found · Found with wrong severity · Missed · Silent (correctly)*; hard negatives appear as rows too, showing **false alarms avoided**.
- **Calibration** — reliability diagram (stated confidence vs observed rate) with the diagonal; **ECE** number; caption: "When it says 80% sure, how often is it right?"
- **Abstention rate** — single bar: how often it said "cannot tell".
- **Robustness** — bars: pass rate under format rewrites (chainage style, units, reordered rows, header synonyms).
- **Misses table (never hidden):** family · where planted · why missed (plain reason). Header copy: "What we missed".
- **Residual estimate** panel: "Estimated errors this review could not have caught" with an explicit caveat box ("depends on two reviewers being independent; shown for illustration").
- **Run card:** seeds, version, runtime, date; **Re-run assurance** button with progress.
- **Motion:** forest plot dots **Plot** with overshoot; matrix diagonal wave; misses table rows slide in last. **Data:** `GET /api/assurance/scoreboard`. **Lane:** L3B (data) + L3C (UI).

### 4.12 Workspace · REPORTS — "Send it out"
**Question answered:** *How do I turn confirmed observations into something I can send?*
- **Left:** selection list (default: *Confirmed* only; toggle to include Open/Follow-up) with count and severity bar.
- **Centre:** **paper preview** of the observation letter (A4 on the grey band, sheet-frame border, title block at foot) with the **machine-generated draft** Stamp on every page; each observation lists evidence refs and suggested action.
- **Right:** `Download letter (.docx)` · `Download workbook (.xlsx)` · "Includes review history". Export filename carries the project code and revision.
- **Revision compare (if ≥ 2 revisions):** three columns **Closed · Still open · New** with counts and a simple flow band between revisions (alluvial-lite); click a column → queue filtered. (Tier B.)
- **Motion:** preview pages **Peel** in with 60ms stagger; Stamp lands last. **Lane:** L3C (+ L3D for compare).

### 4.13 Presenter mode (`P`) and `/demo`
A slim bar (bottom, collapsible) that never covers content: **Act buttons** (1 Stakes · 2 Dashboard · 3 New workspace · 4 Overview · 5 Observations · 6 Chainage · 7 Assurance · 8 Rules · 9 Reports), `←/→` next/previous beat, speed ×0.6/×1/×2, **Reset demo state** (restores seeded workspaces and review counters), **Replay run** (a recorded run replays through the process line in 45s as a fallback for a live run), connection badge ("Offline-safe"). Spotlight overlay highlights the element being discussed and shows a one-line prompt for the presenter (visible only in presenter view). Demo seeding is deterministic: three workspaces (two synthetic, one optional private real) with a rule one click away from demotion.

---

## 5. Choosing the right chart (decision table)

| Question the viewer is asking | Visual | Why this and not another | Animation | Source |
|---|---|---|---|---|
| Where is this project in the process? | **Process line** on a chainage scale | A sequence with a "you are here"; a progress bar hides the stages | Scan + tick-up | pipeline |
| How serious are the observations? | **Four-segment bar** | Ordered categories, direct comparison; a pie hides small Critical | Plot | findings |
| Who has reviewed what? | **Donut** (few parts, one centre number) | Part-of-whole with ≤ 5 slices; the centre states the answer | Sweep 500ms | reviews |
| Is review keeping up? | **Step line** (opened vs reviewed) | Cumulative counts change in steps | Ink-in | reviews |
| Where do problems concentrate? | **Heatmap** (rule family × document) | Two categorical dimensions + magnitude | Diagonal wave | findings |
| Did the checks reduce noise? | **Funnel / gate diagram** | Shows attrition at each stage, with *why* | Gate-pass | skeptic |
| Did it read everything? | **Page-readability heatmap** + stacked bars | One mark per page keeps the unit tangible | Wave | coverage |
| Where along the road do sources disagree? | **Lane chart on chainage axis** | Position is the key variable | Pin | spine |
| Which edition applied on the bid date? | **Gantt timeline + date marker** | Intervals and overlap are the point | Ink-in | registry |
| How accurate is it, honestly? | **Forest plot** (dot + interval) | Shows uncertainty; bars would imply false precision | Plot | assurance |
| Can I trust its confidence? | **Reliability diagram** | The standard calibration view | Ink-in | assurance |
| Is a rule misbehaving? | **Sparkline + budget line** | Trend vs a threshold in a table cell | Ink-in | circuit |
| How does a value flow to a finding? | **Node-link lineage** | Explainability = a path | Ink-in | finding |
| Which rule decided between editions? | **Mini flowchart (6 steps)** | Procedural logic is a flowchart | step highlight | resolver |
| Which revision closed what? | **Three-column flow** | Few categories, change over time | Plot | closure |
| What exactly is in the package? | **Table** | Many attributes per item; precision over shape | row stagger | package |

Chart rules: direct labels over legends; tabular numerals; every chart has a plain-language caption and an "n =" where relevant; colour is never the only carrier (pattern/icon/text); axis in project units (m / km chainage); no 3-D, no dual axes, no radar.

---

## 6. Language and microcopy

**Voice:** a precise colleague. Plain words, short sentences, active voice, numbers with units, no hype, never "AI-powered/magic/smart". Describe; do not accuse. Say what was found, where, and what was relied on.

**Glossary (UI word → internal)**
| UI says | Internal |
|---|---|
| Workspace | project |
| Observation | finding |
| Values disagree | CONFLICT |
| Below the code limit | NON_COMPLIANT |
| Difference explained | LEGITIMATE_DIFFERENCE |
| Cannot be decided from the documents | INCONCLUSIVE |
| Two rules, no winner | AUTHORITY_CONFLICT |
| Checked — consistent | VERIFIED |
| Critical — may affect approval · Major · Minor · Advisory | severities |
| Existing chainage / Design chainage | basis |
| Second read · Basis · Revision · Definition · Provision · Subtotal · Rounding | Skeptic tests |
| Not useful: wrong value read · difference is legitimate · wrong governing source · provision superseded · duplicate · outside scope · other | reason codes |

**Sentence frames**
- Observation: "*<Doc A> (p. N, <table/row>) states <value>. <Doc B> (p. M, …) states <value>.*"
- Why it matters: "*If both are used, <quantity/stage> would differ by <amount>.*" (only when computable)
- Suggested action: "*Ask the consultant to confirm the correct <attribute> and correct the other document.*"
- Abstention: "*We could not tell which applies. <Missing thing> is needed.*"
- Coverage: "*<n> of <N> pages were read. <k> were not, and are listed below.*"
- Demotion: "*Demoted after <k> of <n> reviews were marked not useful. An officer can restore it.*"

**Empty / loading / error**
| State | Copy | Visual |
|---|---|---|
| No workspaces | "No drawings on the table yet." | empty table drawing, two actions |
| Reading | "Reading page 412 of 1 236…" | Scan stripe, live counter |
| Nothing found | "No observations for this filter. That is not the same as 'all clear' — see Coverage." | margin note + link |
| A page failed | "Page 14 could not be read. It is listed in Coverage; the rest continued." | non-blocking toast with hatch |
| Offline | "You are offline. Everything here works offline." | quiet badge |
| Synthetic | "SYNTHETIC — planted errors, not project data." | stamp |

---

## 7. States, accessibility, resilience
- **Every view has four states** (empty, loading, error, partial) designed, not defaulted. Loading uses pencil-outline skeletons that Ink-in; no shimmer gradients.
- **Accessibility:** WCAG AA contrast (black on pastel passes; white on Voltage Violet only ≥ 16px bold); focus ring = 3px black outline + 2px Sunburst inner offset; all motion has a reduced-motion twin; charts have a "View as table" toggle; severity = colour + word + icon; hover-only content is always reachable by focus; touch targets ≥ 40px; `aria-live=polite` for progress.
- **Responsive:** designed at 1440; fully usable ≥ 1280; ≥ 1024 collapses the Context column and the queue becomes a drawer; below 1024 shows a read-only summary with a "best viewed on desktop" margin note.
- **Resilience for the demo:** all assets and fonts local; no network calls; seeded demo DB; Replay-run fallback; a static "poster mode" (all tags open, all charts final) for screenshots.
- **Performance:** first meaningful paint < 1.5s; cover interactive during the draw-on; charts virtualised above 500 marks; observation list virtualised.

---

## 8. Demo choreography (≈ 8 minutes; the story a judge should walk away with)

| Time | Screen | What the presenter does | What the audience sees | Say (plain words) |
|---|---|---|---|---|
| 0:00–0:40 | Cover | Do nothing for 4s, then let the **idle tour** open "Confidential" and "Every observation proves itself" | Drawing inks in, revision cloud, stamp; tags unfold one at a time | "A DPR runs to thousands of pages. Reviewers can only sample. Roadster reads all of it, locally, and shows proof for every point it raises." |
| 0:40–1:05 | Sheet 2 | Scroll; hover the NHAI row "schedule validation" | Chain advances; station lights; status chips | "Here is NHAI's brief and our answer, row by row — including what is partial." |
| 1:05–1:30 | Dashboard | Hover the three cards; point at the portfolio row | Peel, mini-bars replay | "Each project is its own workspace — documents, reviews, history stay together." |
| 1:30–2:15 | Wizard → Overview | New workspace → sample package → Start | Title block fills in; files type themselves; **Process line** runs (or Replay-run) | "It first sorts what it received, then reads, aligns everything on one chainage line, compares, and challenges its own findings." |
| 2:15–3:00 | Overview | Hover heatmap, then funnel gates | Heatmap wave; **Gate-pass** | "Of 612 possible issues, seven tests discarded most. 41 reached the officer." |
| 3:00–4:20 | Observations | Open the top Critical; show Redline, ladder, Skeptic strip; press `c` | Redline, ≠, ladder, chips, Stamp CONFIRMED | "Two documents disagree. Here are both source crops, the contract rank that decides, and the tests it survived. The officer confirms in one key." |
| 4:20–5:00 | Observations | Open a *Difference explained*, then an *Authority conflict* | Basis explanation; split card with resolver flow | "It explains false alarms it ruled out — and when two code editions both apply, it refuses to guess." |
| 5:00–5:30 | Chainage | Toggle Existing/Design | **Snap** | "Both chainages can be right; it knows which is which." |
| 5:30–6:30 | Coverage → Assurance | Show stacked bars, then forest plot and **"What we missed"** | Plot; stamp SYNTHETIC | "It tells you what it did not check, and how accurate it is — including where it fails." |
| 6:30–7:00 | Rules | Click Not useful once on the pre-seeded rule | Sparkline breach, **DEMOTED** stamp | "If officers keep rejecting a rule, the system demotes it automatically." |
| 7:00–7:30 | Reports | Preview, download | Paper preview, Stamp | "Confirmed observations become a letter and a workbook, every line marked for officer review." |
| 7:30–8:00 | Cover (`Home`) | Close on the title block | "Checked by: officer" | "Machine drafts, officer decides. It runs on one laptop, costs nothing per page, and grows by adding rule files." |

**Fallbacks:** live run slow → **Replay run**; any chart fails → `?poster`; projector low-res → `?hc` (high-contrast, reduced detail). A **real-sample workspace** is shown only from the presenter's machine/recorded for NHAI and only as counts + one confirmed observation, per Strict Mode S.

---

## 9. Design QA (V uses this on every UI PR)
**Comprehension tests**
1. *5-second cover test:* a stranger can say "it checks road project reports for inconsistencies, on your own computer, officer in control."
2. *20-second observation test:* a stranger can say what disagrees, where, and what to do next.
3. *Dashboard test:* a stranger can start a workspace without instructions.
4. *Honesty test:* synthetic/real, unread pages and misses are visible within one click.

**Checklist** — design_lint green (no gradients, no box-shadow, palette, radii) · five font families max 3 per screen · Caveat only for notes · every chart has caption + "View as table" · reduced-motion twin exists · one-at-a-time rule holds on tags/accordions/hover cards · animations only on allowed properties · keyboard path for every action · wording matches §6 glossary (no "finding", no "AI-powered") · MACHINE-GENERATED band and SYNTHETIC stamp present · all numbers tabular and unit-labelled · no content from the sample in screenshots.

---

## 10. Impact on the plan (O applies at the next phase start)

**Amendments (log as decisions):**
- **A1 Motion** supersedes AGENTS §11 "Motion: marquee + button hover only" and `DESIGN.md` "static" philosophy → allowed set in §2; add `prefers-reduced-motion` requirement; `design_lint.py` additions: ban animation of layout properties and `filter: blur`; keep gradient/box-shadow bans; require reduced-motion media query in motion CSS.
- **A2 Type system** supersedes DP-11 font substitutes → Bowlby One, Big Shoulders Stencil Display, Caveat, Hanken Grotesk, IBM Plex Mono (self-hosted; ≤ 6 files).
- **A3 Cover imagery:** hand-inked SVG sheet drawing replaces the 3D ribbon; stickers satisfy the "display type paired with sticker cluster" rule.
- **A4 Wording:** UI says *Observation* and the §6 glossary; API names unchanged.
- **A5 Tab set** for workspaces = §3.1 (adds Overview, Package; Rules/Assurance/Coverage/Reports/Chainage as in plan §7).

**New endpoints (additive to C3; UI "workspace" = API `project`):** `GET/POST /api/workspaces` · `GET /api/workspaces/{code}/overview|pipeline|package|funnel|heatmap|review-progress|activity|revisions` · `GET /api/projects/{id}/provision-timeline?parameter=` · `POST /api/workspaces/{code}/duplicate-revision`. Fixtures required for every endpoint so UI lanes never wait.

**Assignment and priority**
| Item | Lane | Phase | Priority |
|---|---|---|---|
| Fonts, tokens, **motion primitives** (§2.3), `/kit/motion`, chart primitives (bar, donut, heatmap, step line, sparkline) | L0B | P0 | MUST |
| Cover + Sheet 2 (static) + Dashboard + wizard shell on fixtures | L1D | P1 | MUST |
| Overview (process line, KPIs, heatmap, funnel), Package, Observations core | L2D | P2 | MUST |
| Coverage, Assurance (forest plot, reliability), Rules (+timeline), Chainage spine, Reports | L3C | P3 | MUST (Chainage, Rules timeline: SHOULD) |
| Cover choreography, Sheet 2 stations, Sheet-turn, idle tour, presenter mode, poster/hc modes, polish | L4C | P4 | MUST (cover, presenter) |
| Revision compare, portfolio heatmap | L3C/L3D | P3 | COULD |

**Cut order if time runs short:** revision compare → portfolio heatmap → provision-timeline UI → chainage spine (keep a static strip) → Sheet 2 station micro-animations (keep static) → idle tour. **Never cut:** cover drawing + tags, dashboard + wizard, Overview process line + funnel, Observations detail with Redline, Accuracy card with misses, Coverage record, presenter Replay-run.

**Proof artefacts the cover claims depend on** (add to acceptance): network-denied e2e test (Tag 1), CPU runtime from the run report (Tag 2), evidence-on-every-finding schema test (Tag 3), coverage certificate (Tag 5), audit trail table (Tag 6), accuracy card (Tag 7). A tag without its artefact is dropped, not softened.
