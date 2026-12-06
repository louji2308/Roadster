# Public real-document benchmark: method

Status: method defined; the run is performed privately and its results are reported in the portal submission, not in this repository.

## Scope and authority
- Documents: the official sample material supplied for the Hackathon, placed in `docs/sample/` (git-ignored, never committed).
- Authority: the human-authored waiver `DP-06-WAIVER` in `orchestration/decisions.md`. Sample-derived results may enter only the portal submission, never this repository.

## Method
1. **Inventory.** For each document: format, page count, and the project, revision, scope and relationships taken from its own content. Identifiers stay in private notes.
2. **Ground truth.** A small set of checks taken from source evidence (page and cell), each recorded with how it was verified. Pipeline findings are never used to create ground truth.
3. **Pipeline run.** The manifest-free folder path (`roadster sample-run`), with no manifest and no synthetic data. Counts recorded: documents read, abstained, claims, candidates, findings.
4. **Scoring.** Two precisions, each with its denominator, as in `docs/submission/precision.md`:
   - Automated scorer precision (anchor-based, page-level).
   - Source-validated precision (each finding checked against source values; INCONCLUSIVE kept in the denominator).
5. **Failures.** Each missed ground-truth item and each false finding is recorded with its cause. Only genuine pipeline defects are fixed.

## Reporting rules
- Results are never mixed with the synthetic benchmark.
- Numbers are never adjusted by changing a denominator or suppressing a finding.
- Sample-derived figures go to the portal submission only.

## Limitations
- The ground truth is small and hand-verified, so its precision and recall have wide intervals.
- The manifest-free path does not use the synthetic manifest, so results are not directly comparable with the synthetic benchmark.
