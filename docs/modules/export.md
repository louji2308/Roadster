# Module: roadster/export

## Purpose

Officer exports for one workspace run: a draft review letter (PDF) and a review workbook (XLSX). Both are built only from that run's findings, the review trail the officer recorded, and the coverage the run reported.

## Main entry points

- `build_context` and `ExportContext`, `ExportRow`, `CoverageLine` (`model.py`): assemble the export rows.
- `anchor_label` (`model.py`): human label for an evidence anchor (page or cell).
- `run_record_lines` (`model.py`): run record lines for the workbook.
- `build_letter_pdf` (`pdf.py`): reportlab A4 letter, one entry per finding.
- `build_workbook_xlsx` (`xlsx.py`): openpyxl workbook.
- Served by `GET /api/projects/{id}/export` in `roadster/api/app.py`.

## Inputs

- The workspace view of one run (findings, evidence anchors, values, governing source, review statuses, coverage, run record).

## Outputs

- PDF letter: one entry per finding with its evidence and review status.
- XLSX workbook with sheets `Findings`, `Coverage` and `Run`. Each sheet starts with the machine line, and every finding row carries it in its own column.

## Rules and limits

- The machine-generated line is `MACHINE-GENERATED — FOR OFFICER REVIEW` (`REVIEW_NOTICE` in `roadster/__init__.py`; `MACHINE_LINE` in `model.py`).
- Nothing in the export is hard-coded. A run with no findings exports an empty list, and the export says so.
- The letter is a draft for officer review. It does not approve or reject a document.
- The workbook is read back in tests (`tests/export/`).
