from hashlib import sha256

from contracts.models import DocType
from roadster.ingest.inventory import inspect_document


def test_inventory_hashes_and_classifies_pdf(tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(b"synthetic")

    result = inspect_document(path)

    assert result.sha256 == sha256(b"synthetic").hexdigest()
    assert result.format == "pdf"


def test_unknown_extension_is_not_guessed(tmp_path):
    path = tmp_path / "synthetic.xyz"
    path.write_bytes(b"synthetic")

    assert inspect_document(path).format == "unsupported"


def test_document_type_is_explicit_and_defaults_to_other(tmp_path):
    path = tmp_path / "synthetic.pdf"
    path.write_bytes(b"synthetic")
    assert inspect_document(path).doc_type == DocType.OTHER
    assert inspect_document(path, doc_type=DocType.SCHEDULE_B).doc_type == DocType.SCHEDULE_B
