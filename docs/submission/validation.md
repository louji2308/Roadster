# Held-out seed validation · SYNTHETIC

MACHINE-GENERATED — FOR OFFICER REVIEW. All packages are SYNTHETIC (invented, no sample
content). Prototype; confers no right or preference in any NHAI procurement.

## 1. Protocol

- **Seeds.** Demo seed `0`; held-out seeds `2001`–`2010`. `model.split_for_seed` puts 2001+ in
  the holdout split. Nothing was tuned on them.
- **Generation.** `roadster/synth/plan.py` derives one defect plan per seed. Each choice comes
  from `sha256("roadster.synth.plan:<seed>:<field>")`: the structure carrying each family and
  the injected values. Seed 0 returns the frozen `CANONICAL` plan, so the demo fixture is
  unchanged. Hard negatives H01–H07 keep fixed placements.
- **Frozen before measuring.** Engines, rule cards, `policy/severity.yaml`, pipeline and scorer
  are `origin/main` at `ecb2570`. `git diff --name-only ecb2570 HEAD` lists no file under
  `roadster/engines`, `roadster/assure`, `roadster/pipeline`, `policy/` or `contracts/`.
- **Measurement.** `uv run python tools/evaluate_seeds.py --seeds 0,2001..2010`: build package →
  `run_pipeline` → `run_assurance`, scored against each package's own manifest. Two full runs
  gave identical per-seed and aggregate tables; the second run's `results.json` has SHA-256
  prefix `27ec05be60c9986d`.
- **Definitions.** Precision = anchored ÷ mapped raised; recall = instances found ÷ 23 per seed.

## 2. Per-seed results

| seed | findings | raised | mapped | anchored | precision | recall | FP | families missed | H-negatives violated |
|---|---|---|---|---|---|---|---|---|---|
| 0 (demo) | 66 | 65 | 19 | 16 | 0.8421 (16/19) | 0.6087 (14/23) | 3 | D05 D08 D09 D12 D16 D17 D19 | H05 |
| 2001 | 70 | 69 | 22 | 19 | 0.8636 (19/22) | 0.6087 (14/23) | 3 | same 7 | H05 |
| 2002 | 69 | 68 | 22 | 19 | 0.8636 (19/22) | 0.6087 (14/23) | 3 | same 7 | H05 |
| 2003 | 70 | 69 | 22 | 22 | 1.0000 (22/22) | 0.6087 (14/23) | 0 | same 7 | H05 |
| 2004 | 70 | 69 | 22 | 22 | 1.0000 (22/22) | 0.6087 (14/23) | 0 | same 7 | H05 |
| 2005 | 73 | 72 | 23 | 23 | 1.0000 (23/23) | 0.6087 (14/23) | 0 | same 7 | H05 |
| 2006 | 70 | 69 | 20 | 20 | 1.0000 (20/20) | 0.5652 (13/23) | 0 | D03 + same 7 | H05 |
| 2007 | 69 | 68 | 21 | 21 | 1.0000 (21/21) | 0.6087 (14/23) | 0 | same 7 | H05 |
| 2008 | 71 | 70 | 22 | 21 | 0.9545 (21/22) | 0.6087 (14/23) | 1 | same 7 | H05 |
| 2009 | 70 | 69 | 22 | 22 | 1.0000 (22/22) | 0.6087 (14/23) | 0 | same 7 | H05 |
| 2010 | 73 | 72 | 23 | 23 | 1.0000 (23/23) | 0.6087 (14/23) | 0 | same 7 | H05 |

"Same 7" = D05, D08, D09, D12, D16, D17, D19. All 11 `findings.json` files are distinct
(SHA-256 prefixes differ).

## 3. Aggregate with Wilson 95% intervals

| set | precision | recall |
|---|---|---|
| **held-out 2001–2010** (10 seeds) | **0.968** (212/219), 0.936–0.984 | **0.604** (139/230), 0.540–0.665 |
| demo seed 0 | 0.842 (16/19), 0.624–0.945 | 0.609 (14/23), 0.408–0.778 |
| all 11 runs pooled | 0.958 (228/238), 0.924–0.977 | 0.605 (153/253), 0.543–0.663 |

**Plain reading.** Held-out precision (0.968) is higher than seed 0 (0.842): seven false
positives over ten held-out seeds, against three on seed 0. Held-out recall (0.604) is slightly
lower than seed 0 (0.609), a gap far smaller than either interval. Neither set was used to tune
anything, so the difference is only seed-to-seed variation.

The intervals assume independent instances; the seeds share one structure table and renderers,
so treat them as optimistic.

## 4. Seed 0 is unchanged

| check | `origin/main` ecb2570 | this branch |
|---|---|---|
| `manifest.json` SHA-256 (16 hex) | `90e7ffc974f796d9` | `90e7ffc974f796d9` |
| package tree SHA-256, 12 files (16 hex) | `f6a0531cff5cfd6c` | `f6a0531cff5cfd6c` |
| `findings.json` SHA-256 (16 hex) | `a0c8b01356000d7a` | `a0c8b01356000d7a` |

The committed fixture manifest also matches. `roadster run --seed 0`: 66 findings, both trees.

## 5. Families missed across seeds

| family | instances | seeds missed | what it is |
|---|---|---|---|
| D05 | 1 | 11 of 11 | basis mixing: existing chainage in a design table |
| D08 | 1 | 11 of 11 | missing structure: in Schedule B, absent from report table |
| D09 | 1 | 11 of 11 | extra structure: in the report only |
| D12 | 1 | 11 of 11 | BOQ duplicate item code |
| D16 | 2 | 11 of 11 | sheet gap (footer) and empty slide |
| D17 | 2 | 11 of 11 | error-cell item and hard-coded subtotal |
| D19 | 1 | 11 of 11 | KMZ marker offset vs schedule chainage |
| D03 | 1 | 1 of 11 (2006) | chainage transposition |

Recall is almost constant (14/23) because the same nine instances are missed under every
placement: a detector coverage limit, not a seed effect. Seed 0 already missed them; none were
tuned here.

## 6. False positives

| family | demo seed 0 | held-out 2001–2010 | note |
|---|---|---|---|
| D06 (attribute drift) | 3 | 7 (2001: 3, 2002: 3, 2008: 1) | raised, no matching injected anchor |

Every other family had zero false positives on every seed.

## 7. Hard negatives H01–H07

| id | look-alike | held-out (10 seeds) | demo seed 0 |
|---|---|---|---|
| H01 | existing vs design chainage, station equation | silent | silent |
| H02 | difference explained by Clause 1.3 rounding | silent | silent |
| H03 | subtotal / carried-forward mistaken for duplicate | silent | silent |
| H04 | deck vs carriageway width definition | silent | silent |
| **H05** | older edition governing at the bid date | **violated, 10 of 10** | **violated** |
| H06 | explicit NIL table | silent | silent |
| H07 | Schedule D deviation overriding the standard | silent | silent |

Held-out: 10 violations in 70 checks, 60 silent. All 11 runs: 66/77 silent (0.857). H05 is the
one open defect: the engine raises a finding on the IRC:112 edition look-alike on every seed.
It was not tuned. A fix needs an engine change validated on seed 0 and then checked on a new
holdout set.

## 8. Limits

- **Synthetic only.** Real NHAI documents have scan noise, layout variety and hand-edited cells
  that these renderers do not produce. These numbers do not show real-document accuracy.
- **Generator assumptions.** One fixed structure table, 20 defect families, one injected instance
  per family location, clean renders, fixed hard-negative placements. Seeds change placement and
  values, not templates.
- **Sample size.** Ten held-out seeds, 230 instances, intervals optimistic (§3).
- **Misses and false positives.** Seven families missed on every seed (§5); D06 and H05 (§6, §7).
- **No sample run.** Nothing here is sample-derived (Strict Mode S).
