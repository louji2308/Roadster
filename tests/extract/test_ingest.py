from hashlib import sha256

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
