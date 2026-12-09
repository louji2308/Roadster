# Licences

Prototype; confers no right or preference in any NHAI procurement.

Source: `LICENSES.csv` (48 records). `uv run --offline python tools/licence_check.py` exits 0. It reports no forbidden licence and two review warnings, both MPL-2.0 (below). Python licences were compared with the installed package metadata. The npm entries named below were read from their own `package.json` files.

## Entries that are not permissive

| Entry | Licence | Linked into the shipped product? | Decision |
|---|---|---|---|
| lightningcss 1.33.0 (UI build) | MPL-2.0 | No. It comes in through `@tailwindcss/vite` and `vite`, both devDependencies. `pnpm ls --prod` does not list it. | Keep as a build tool. Not distributed in the product. |
| hypothesis 6.170.29 (tests) | MPL-2.0 | No. It is in the `dev` dependency group only (`pyproject.toml`). `roadster/` does not import it. | Keep as a test tool. Not distributed in the product. |
| caniuse-lite 1.0.30001830 (build data) | CC-BY-4.0 | No. It is a transitive build dependency and is not in the production tree. | Keep. An attribution licence, not copyleft. Not distributed as product code. |

No AGPL, GPL, SSPL or other forbidden licence appears in `LICENSES.csv`.

## Other entries

- The six `@fontsource` packages and Lilita One are OFL-1.1 fonts. They are bundled at runtime. OFL-1.1 is a font licence, not copyleft for application code. Keep.
- All remaining entries are MIT, BSD, Apache-2.0, MIT-CMU, PSF-2.0 or BlueOak-1.0.0. The Python ones match the installed metadata.

## Changes made

- `LICENSES.csv` licence values: none changed. Every Python row matched the installed metadata.
- `LICENSES.csv` usage text: `reportlab`, `openpyxl` and `python-pptx` said "synth" or "synthetic". The synthetic generator was removed (TODO P1-08). They now read "PDF letter export", "XLSX ingest and workbook export" and "PPTX ingest", which matches `roadster/export/pdf.py`, `roadster/export/xlsx.py` and `roadster/extract/slides.py`.

## Open

- FastAPI's transitive packages, for example `starlette`, are not listed in `LICENSES.csv` (TODO P1-27 note). Open.
- The npm entries other than lightningcss and caniuse-lite were not re-read from their package metadata. Open.
