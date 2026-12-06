from pathlib import Path

from roadster.pipeline.extract import extract_package, ingest, read_manifest


def test_synthetic_documents_supply_extra_a_claims():
    package = Path("fixtures/synthetic/seed-0")
    _, claims, _ = extract_package(ingest(package, read_manifest(package)))
    assert any(c.attribute == "chainage" and c.chainage_m == 12900 and c.basis.value == "DESIGN" for c in claims)
    assert {c.value_decimal for c in claims if c.attribute == "structure_count"} >= {24, 25}
    assert {c.value_text for c in claims if c.attribute == "edition_citation"} >= {
        "IRC:112-2011", "IRC:112-2020"
    }
