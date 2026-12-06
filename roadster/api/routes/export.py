"""Export routes: letter (.docx) and review workbook (.xlsx)."""

from __future__ import annotations

from fastapi import APIRouter, Response

from roadster.export import build_letter_docx, build_workbook_xlsx

router = APIRouter(prefix="/api/export", tags=["export"])

DOCX_TYPE = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
XLSX_TYPE = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


@router.get("/letter.docx")
def get_letter() -> Response:
    return Response(
        content=build_letter_docx(),
        media_type=DOCX_TYPE,
        headers={"Content-Disposition": 'attachment; filename="roadster-letter.docx"'},
    )


@router.get("/workbook.xlsx")
def get_workbook() -> Response:
    return Response(
        content=build_workbook_xlsx(),
        media_type=XLSX_TYPE,
        headers={"Content-Disposition": 'attachment; filename="roadster-workbook.xlsx"'},
    )
