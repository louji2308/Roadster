# Dependency licence inventory

This inventory reflects `pyproject.toml` and `LICENSES.csv` on `main` at `ecb2570`
(2026-12-08). It was not re-checked in this pass. It is not a substitute for checking the installed lockfile, bundled
notices, transitive dependencies and actual distribution.

## Python direct dependencies

| Dependency | Role | Licence |
|---|---|---|
| hatchling | build | MIT — review; not listed in inventory |
| fastapi | runtime | MIT |
| uvicorn | runtime | BSD-3-Clause |
| pydantic | runtime | MIT |
| pyyaml | runtime | MIT |
| jsonschema | runtime | MIT |
| pdfplumber | runtime | MIT |
| pypdfium2 | runtime | Apache-2.0; PDFium notices also listed as Apache-2.0 OR BSD-3-Clause — review |
| openpyxl | runtime | MIT |
| python-pptx | runtime | MIT |
| reportlab | runtime | BSD-3-Clause; inventory also says BSD — review |
| sqlalchemy | runtime | MIT |
| pytest | development | MIT |
| httpx | development | BSD-3-Clause |
| ruff | development | MIT |
| mypy | development | MIT |
| types-PyYAML | development | Apache-2.0 — review; not listed in inventory |
| hypothesis | development | MPL-2.0; test-only — review distribution |

## Additional entries in `LICENSES.csv`

These include direct frontend dependencies, tools, the interpreter and selected
transitive dependencies; inclusion does not imply that each ships in the product.

| Dependency | Listed licence |
|---|---|
| python | PSF-2.0 |
| referencing | MIT |
| pdfminer-six / pdfminer.six | MIT |
| pillow | MIT-CMU |
| lxml | BSD-3-Clause |
| xlsxwriter | BSD-2-Clause |
| et-xmlfile | MIT |
| sortedcontainers | Apache-2.0 |
| @fontsource/antonio | OFL-1.1 |
| @fontsource/inter | OFL-1.1 |
| react | MIT |
| react-dom | MIT |
| react-router-dom | MIT |
| @tailwindcss/vite | MIT |
| @types/react | MIT |
| @types/react-dom | MIT |
| @vitejs/plugin-react | MIT |
| playwright-core | Apache-2.0 |
| @playwright/test | Apache-2.0 |
| tailwindcss | MIT |
| typescript | Apache-2.0 |
| vite | MIT |
| lightningcss | MPL-2.0; build-only — review distribution |
| caniuse-lite | CC-BY-4.0; build-only — review attribution |
| graceful-fs | BlueOak-1.0.0; development — review |

**Review:** reconcile the runtime/dev classification and PDFium third-party
notices for pypdfium2, verify the ReportLab licence against the installed version,
and add missing direct dependencies to the authoritative inventory. Verify
frontend direct dependencies and all transitive licences against the actual lockfile.
