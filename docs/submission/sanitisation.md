# Source archive sanitisation

Publication requires explicit human approval and a local confidentiality review.
Do not send sample content or candidate identifiers to hosted services.

## Exclusions

Exclude `docs/source/` internal notes, `orchestration/`, `.private/`,
`artifacts/`, `Demo/`, private outputs such as `submission/private-outputs/`,
credentials, local environments, caches, and all sample or sample-derived files.
The sample must remain outside the repository and archive.

## Checks before archiving

1. Confirm ignore rules with path-only checks using representative placeholders,
   not actual sample names:
   ```sh
   git check-ignore -v 'Demo/NH-placeholder/document.pdf' '.private/output.json' 'submission/private-outputs/output.json'
   ```
   Each path must be ignored; a missing match is a blocker.
2. Search tracked source for `Demo/NH` references without opening sample files:
   ```sh
   git grep -n -F 'Demo/NH' -- . ':!docs/submission/sanitisation.md'
   ```
   Review matches locally; references alone do not prove content is safe.
3. Inspect the archive manifest and tracked files for excluded paths, private
   content and secrets. A human must review the source diff locally before any
   public release; ignore rules are not a confidentiality review.
4. Enforce the repository rule: no committed binary over 5 MB. Inspect archive
   sizes and investigate any large file before release; do not include unreviewed
   binaries or private artefacts.
5. Inspect the final archive contents and repeat the confidentiality and licence
   checks on what will actually be distributed.
