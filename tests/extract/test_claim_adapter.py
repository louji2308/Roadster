from hashlib import sha256
from typing import cast

from contracts.models import DocType, Document, PdfLocation
from contracts.protocols import DocumentInput
from reportlab.pdfgen import canvas
from roadster.extract.claim_adapter import PdfClaimExtractor
from roadster.ledger.confidence import EXACT_TEXT


def test_pdf_extractor_emits_anchored_contract_claims(tmp_path):
    path = tmp_path / "synthetic.pdf"
    writer = canvas.Canvas(str(path), pagesize=(300, 300))
    for x in (20, 120, 220):
        writer.line(x, 100, x, 200)
    for y in (100, 150, 200):
        writer.line(20, y, 220, y)
    writer.drawString(30, 175, "SYNTHETIC")
    writer.drawString(30, 240, "OUTSIDE")
    writer.save()
    doc = Document(
        id="doc-1",
        type=DocType.REPORT,
        revision="1",
        sha256=sha256(path.read_bytes()).hexdigest(),
    )
    extractor = PdfClaimExtractor(lambda document: path)

    claims = list(extractor.extract(cast(DocumentInput, doc)))

    assert claims[0].literal == "SYNTHETIC"
    assert len(claims) == 4
    assert all(claim.entity_type == "pdf_table_cell" for claim in claims)
    assert all(claim.literal != "OUTSIDE" for claim in claims)
    assert claims[0].anchor.doc_id == doc.id
    assert isinstance(claims[0].anchor.location, PdfLocation)
    assert claims[0].anchor.location.page == 1
    assert all(claim.anchor.confidence == EXACT_TEXT for claim in claims)
    assert all(claim.anchor.extractor == "pdfplumber" for claim in claims)
    assert extractor.coverage()[0].checked == 1
    assert [claim.id for claim in claims] == [
        claim.id for claim in extractor.extract(cast(DocumentInput, doc))
    ]


def test_digest_mismatch_abstains_without_reading_pdf(tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(b"not a pdf")
    doc = Document(id="doc-1", type=DocType.REPORT, revision="1", sha256="0" * 64)
    extractor = PdfClaimExtractor(lambda document: path)

    assert list(extractor.extract(cast(DocumentInput, doc))) == []
    assert extractor.coverage()[0].unassessed == 1


def test_unexpected_resolver_exception_reports_unreadable_coverage():
    doc = Document(id="doc-1", type=DocType.REPORT, revision="1", sha256="0" * 64)

    def resolver(document):
        raise RuntimeError("internal details must not be exposed")

    extractor = PdfClaimExtractor(resolver)
    assert list(extractor.extract(cast(DocumentInput, doc))) == []
    assert extractor.coverage()[0].unassessed == 1
    assert extractor.error == "UNREADABLE"


def test_changed_document_during_read_abstains(tmp_path, monkeypatch):
    from roadster.extract import claim_adapter

    path = tmp_path / "synthetic.pdf"
    writer = canvas.Canvas(str(path))
    writer.drawString(72, 720, "SYNTHETIC")
    writer.save()
    doc = Document(
        id="doc-1",
        type=DocType.REPORT,
        revision="1",
        sha256=sha256(path.read_bytes()).hexdigest(),
    )
    real_extract = claim_adapter.extract_pdf_isolated

    def changed_during_read(source):
        result = real_extract(source)
        source.write_bytes(b"changed")
        return result

    monkeypatch.setattr(claim_adapter, "extract_pdf_isolated", changed_during_read)
    extractor = PdfClaimExtractor(lambda document: path)

    assert list(extractor.extract(cast(DocumentInput, doc))) == []
    assert extractor.coverage()[0].unassessed == 1
