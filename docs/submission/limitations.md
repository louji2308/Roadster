# Limitations and validation status

- Roadster is a prototype and does not approve projects, replace engineering or
  legal judgement, or establish contractual precedence.
- Coverage is limited to implemented extractors, rules, available source material
  and readable pages. Unsupported or unreadable material requires manual review;
  absence of a finding is not proof of compliance.
- Automated interpretation of every drawing, provision, document format and
  engineering requirement is not built. Cloud-scale deployment, GPU vision,
  broad geospatial analysis and external data-lake adapters are roadmap items,
  not demonstrated capabilities.
- Synthetic fixtures and synthetic demo results are artificial, not evidence of
  performance on real projects. They must be labelled and kept separate.
- On synthetic seed-0, recall was 14 of 23 expected defects (60.87%). Automated
  scorer precision was 16 of 21 mapped raised findings (76.19%); its page-level
  anchor method can count wrong locations and duplicates. Source-validated
  precision was 1 of 66 raised findings (1.52%), with 42 of 66 evaluated
  (63.64%). Inconclusive findings remain in the denominator; see
  [`precision.md`](precision.md) for the breakdown.
- H05 is not silent: an `EDITION-CITATION` finding shares its anchor. D02, D05,
  D08 and D09 were not detected; D16, D17 and D19 are not implemented. See
  [`undetected-families.md`](undetected-families.md).
- Calibration is not shipped. Raw confidence is retained; the calibrator audit
  said NEEDS WORK because raw scores are all 0 or 1, calibrated ECE is degenerate,
  and labels depend on verdict.
- Real-document benchmarking has not yet run and awaits the human's written
  waiver. Sample outputs are produced only by the human on the human's machine
  with `make sample-run`, `make sample-summary` and `make sample-export`; they
  are not committed. Officer recognition of findings, production deployment,
  and independent expert or legal validation are not established.
- Extraction, provenance, applicable editions, precedence and refutation results
  require review. When evidence is insufficient, the system should abstain rather
  than guess. A human retains responsibility for all decisions.
