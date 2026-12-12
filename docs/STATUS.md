# Public-set pipeline status

MACHINE-GENERATED — FOR OFFICER REVIEW.

Machine-generated run summary written by `tools/status.py` from the latest run record and `data/public/MANIFEST.csv`. It holds counts, fixed enumeration values, public file names and SHA-256 values only. Regenerate it after each run; do not edit it by hand.

## Run

| Item | Value |
|---|---|
| Run id | run-6eb6e1e6f141 |
| Project | PUBLIC-01 |
| Mode | REAL |
| Runtime | 145.0 s |
| Steps | ingest=ran extract=ran ledger=ran engines=ran skeptic=ran |
| Notes | 1 |

## Public documents

| File | SHA-256 | Verified | Type | Status |
|---|---|---|---|---|
| r18_nhai_schedules_a_to_d.pdf | 30ecb818685b02d04c211e692f16b3115950b0182340796faa47f35425ca0615 | YES | TCS_SCHEDULE | READABLE |
| r18_nhai_technical_schedules_a_d_h.pdf | 37f6ffaac42ded12344f8dfbbe65b7a8bda0300d8169f4b1d611af27a2cfd2b9 | YES | TCS_SCHEDULE | READABLE |
| r18_nhidcl_modified_technical_schedules.pdf | ff49eae20ad4b59deec4da4e4406fd49878e6295c427d6b1eeb3ea6d0871bb51 | YES | OTHER | READABLE |

Manifest rows without a fetched file: 5 (not listed).

## Documents by type and status

| Status | Type | Files |
|---|---|---|
| READABLE | OTHER | 1 |
| READABLE | TCS_SCHEDULE | 2 |

## Pages and documents

| Measure | Count |
|---|---|
| Documents attempted | 3 |
| Documents read | 3 |
| Documents abstained | 0 |
| Pages read | 236 |
| Pages abstained | 0 |

## Claims by state

| State | Claims |
|---|---|
| VALUE | 1109 |
| NIL | 220 |
| MISSING | 2357 |
| UNREADABLE | 181 |
| NOT_SUPPLIED | 0 |

## Coverage

| Measure | Count |
|---|---|
| Eligible | 236 |
| Checked | 236 |
| Unassessed | 0 |
| Reviewed | 0 |
| Unreadable pages | 0 |
| Blocked findings | 0 |
| Documents with unconfirmed type | 1 |

## Candidates and findings

| Measure | Count |
|---|---|
| Candidates | 0 |
| Findings | 0 |

Candidates carry no verdict or severity; those are set on the findings.

### Findings by verdict

| Verdict | Findings |
|---|---|
| CONFLICT | 0 |
| NON_COMPLIANT | 0 |
| LEGITIMATE_DIFFERENCE | 0 |
| INCONCLUSIVE | 0 |
| AUTHORITY_CONFLICT | 0 |
| VERIFIED | 0 |

### Findings by severity

| Severity | Findings |
|---|---|
| CRITICAL | 0 |
| MAJOR | 0 |
| MINOR | 0 |
| ADVISORY | 0 |

### Test coverage by directory (12 Dec 2026, P1-34)

Collected test functions per directory (`uv run pytest tests/<dir> --collect-only -q`):

| Directory | Tests |
|---|---|
| tests/engines | 64 |
| tests/known_answers | 62 |
| tests/unit | 26 |
| tests/extract | 36 |
| tests/pipeline | 23 |
| tests/ledger | 366 |
| tests/api | 84 |
| tests/contract | 3 |
| tests/export | 9 |
| tests/skeptic | 73 |
| tests/match | 36 |
| tests/registry | 79 |
| tests/metrics | 37 |
| tests/pagemap | 26 |
| **Total** | **924** |

The arithmetic, unit and cost-word tests deleted on 8 Dec are restored in
`tests/known_answers/test_arithmetic_units_words.py` (10 cases, all inputs inline).
