"""P2-34: an unreadable value says why it was not read."""

from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path

from contracts.models import DocType, EmptyState
from reportlab.pdfgen import canvas
from roadster.extract.pdf import Page, extract_pdf
from roadster.extract.prose import claims_from_prose
from roadster.pipeline.extract import PackageDocument, _cost_claims, extract_document


@dataclass(frozen=True)
class _Cell:
    row: int
    column: int
    text: str
    bbox: tuple[float, float, float, float] = (0.0, 0.0, 1.0, 1.0)


def _text_pdf(path: Path, lines: list[str]) -> Path:
    writer = canvas.Canvas(str(path), pagesize=(600, 400))
    for index, line in enumerate(lines):
        writer.drawString(40, 360 - 20 * index, line)
    writer.save()
    return path


def _pages(tmp_path: Path, lines: list[str]) -> tuple[Page, ...]:
    return extract_pdf(_text_pdf(tmp_path / "unreadable.pdf", lines)).pages


def _document(path: Path) -> PackageDocument:
    return PackageDocument(
        id="doc-1",
        type=DocType.REPORT,
        revision="1",
        path=path,
        relative=path.name,
        format="pdf",
        sha256="0" * 64,
        status="OK",
    )


def test_stated_value_that_does_not_parse_carries_a_reason(tmp_path: Path) -> None:
    claims = claims_from_prose("doc-1", "1", _pages(tmp_path, ["Lanes: to be confirmed"]))

    unreadable = [claim for claim in claims if claim.empty_state is EmptyState.UNREADABLE]
    assert len(unreadable) == 1
    assert unreadable[0].reason is not None
    assert "lanes" in unreadable[0].reason
    assert "to be confirmed" in unreadable[0].reason


def test_structure_count_label_with_a_word_carries_a_reason(tmp_path: Path) -> None:
    path = _text_pdf(tmp_path / "count.pdf", ["Total structures: four"])
    claims, status, _ = extract_document(_document(path))

    assert status == "OK"
    unreadable = [claim for claim in claims if claim.empty_state is EmptyState.UNREADABLE]
    assert len(unreadable) == 1
    assert unreadable[0].attribute == "structure_count"
    assert unreadable[0].reason is not None
    assert "'four'" in unreadable[0].reason


def test_two_amounts_of_one_kind_both_carry_a_reason(tmp_path: Path) -> None:
    cells = [
        _Cell(0, 0, "Estimated cost (Rs.)"),
        _Cell(0, 1, "100"),
        _Cell(1, 0, "Estimated cost (Rs.)"),
        _Cell(1, 1, "200"),
    ]
    claims = _cost_claims(_document(tmp_path / "cost.pdf"), 1, 0, cells)

    assert [claim.empty_state for claim in claims] == [EmptyState.UNREADABLE] * 2
    assert all(claim.reason and "two amounts" in claim.reason for claim in claims)
    assert all(claim.value_decimal is None for claim in claims)
    assert Decimal("100") != Decimal("200")
