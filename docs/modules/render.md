# Module: roadster/render

## Purpose

Evidence renderers for officer review: a cropped PDF region and the cells around a workbook anchor. This package holds the earlier renderer. The product path uses `roadster/workspace/crop.py` for crops (the API route `GET /api/evidence/{claim_id}/crop` calls the workspace code). `roadster/render` is imported by tests only.

## Main entry points

- `render_pdf_crop(path, page_number, bbox)` (`evidence.py`): rasterises a PDF page with pypdfium2 and returns a cropped image with the box drawn with PIL.
- `workbook_neighbourhood(path, sheet, cell, radius)` (`evidence.py`): the cells around an anchor, read with openpyxl without evaluating formulas.

## Inputs

A PDF path with a page number and a bounding box in PDF points; a workbook path, a sheet name and a cell reference.

## Outputs

PNG bytes for a PDF crop; a dictionary of cell values around the anchor for a workbook.

## Rules and limits

- The crop is a rendering of the cited region only. It does not change the value or the anchor.
- Product crops are produced by `roadster/workspace/crop.py`, not by this package. Failures there raise a `WorkspaceError` with a reason.
- Nothing in the product path imports this package. Only `tests/extract/test_render.py` does.
