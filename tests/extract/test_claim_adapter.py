from hashlib import sha256

from contracts.models import DocType, Document
from reportlab.pdfgen import canvas
from roadster.extract.claim_adapter import PdfClaimExtractor


def test_pdf_extractor_emits_anchored_contract_claims(tmp_path):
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
    extractor = PdfClaimExtractor(lambda document: path)

    claims = list(extractor.extract(doc))

    assert claims[0].literal == "SYNTHETIC"
    assert claims[0].anchor.doc_id == doc.id
    assert claims[0].anchor.location.page == 1
    assert extractor.coverage()[0].checked == 1
    assert [claim.id for claim in claims] == [
        claim.id for claim in extractor.extract(doc)
    ]


def test_digest_mismatch_abstains_without_reading_pdf(tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(b"not a pdf")
    doc = Document(id="doc-1", type=DocType.REPORT, revision="1", sha256="0" * 64)
    extractor = PdfClaimExtractor(lambda document: path)

    assert list(extractor.extract(doc)) == []
    assert extractor.coverage()[0].unassessed == 1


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
    real_extract = claim_adapter.extract_pdf

    def changed_during_read(source):
        result = real_extract(source)
        source.write_bytes(b"changed")
        return result

    monkeypatch.setattr(claim_adapter, "extract_pdf", changed_during_read)
    extractor = PdfClaimExtractor(lambda document: path)

    assert list(extractor.extract(doc)) == []
    assert extractor.coverage()[0].unassessed == 1
