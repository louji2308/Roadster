from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from contracts.models import Provenance, Provision, RuleCard
from jsonschema import Draft202012Validator
from roadster.registry.loader import (
    BINDINGS_PATH,
    PROVISIONS_DIR,
    RULECARDS_DIR,
    RegistryError,
    load_bindings,
    load_registry,
    load_rule_cards,
    registry_problems,
)

from tests.registry._fixtures import card, provision

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = json.loads((ROOT / "contracts" / "schemas" / "registry.schema.json").read_text("utf-8"))
SOURCES = (ROOT / "registry" / "sources.md").read_text(encoding="utf-8")


def test_shipped_registry_loads_without_problems() -> None:
    loaded = load_registry()
    assert len(loaded.provisions) == 14 and len(loaded.cards) == 4


@pytest.mark.parametrize(
    "path",
    sorted(PROVISIONS_DIR.glob("*.yaml")) + sorted(RULECARDS_DIR.glob("*.yaml")),
    ids=lambda p: p.name,
)
def test_every_shipped_record_validates_against_c4_schema(path: Path) -> None:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    errors = list(Draft202012Validator(SCHEMA).iter_errors(data))
    assert errors == [], [e.message for e in errors]


def test_no_active_card_lacks_a_source_or_provenance() -> None:
    loaded = load_registry()
    for rule in loaded.cards:
        if rule.status == "DISABLED":
            continue
        assert rule.provenance in {Provenance.A, Provenance.B, Provenance.C}
        for pid in rule.provision_ids:
            p = next(p for p in loaded.provisions if p.id == pid)
            assert p.source_url is not None and p.citation.strip() and p.issue_date


def test_every_card_provision_is_recorded_in_sources_md() -> None:
    for rule in load_rule_cards():
        for pid in rule.provision_ids:
            assert f"| {pid} |" in SOURCES, pid
            if rule.status == "DISABLED" and pid.startswith("PROV-PENDING"):
                row = next(line for line in SOURCES.splitlines() if line.startswith(f"| {pid} |"))
                assert "pending" in row


def test_active_card_on_provenance_c_is_rejected() -> None:
    p = provision("P1")
    problems = registry_problems((p,), (card("RC-X", ["P1"], status="ACTIVE"),), {})
    assert any("ACTIVE needs provenance" in msg for msg in problems)


def test_card_referencing_unknown_provision_is_flagged() -> None:
    problems = registry_problems((), (card("RC-X", ["MISSING"]),), {"RC-X": _binding()})
    assert any("unknown provision MISSING" in msg for msg in problems)


def test_provision_without_source_url_is_flagged() -> None:
    p = provision("P1").model_copy(update={"source_url": None})
    assert any("no source_url" in msg for msg in registry_problems((p,), (), {}))


def test_non_c_provision_without_page_is_flagged() -> None:
    p = provision("P1").model_copy(update={"provenance": Provenance.A, "page": None})
    assert any("page is required" in msg for msg in registry_problems((p,), (), {}))


def test_card_without_binding_is_flagged() -> None:
    problems = registry_problems((provision("P1"),), (card("RC-X", ["P1"]),), {})
    assert any("no binding" in msg for msg in problems)


def test_duplicate_provision_id_is_rejected(tmp_path: Path) -> None:
    body = (PROVISIONS_DIR / "shoulder-open-morth-2024.yaml").read_text(encoding="utf-8")
    (tmp_path / "a.yaml").write_text(body, encoding="utf-8")
    (tmp_path / "b.yaml").write_text(body, encoding="utf-8")
    from roadster.registry.loader import load_provisions

    with pytest.raises(RegistryError, match="duplicate provision"):
        load_provisions(tmp_path)


def test_unknown_field_in_record_is_rejected(tmp_path: Path) -> None:
    body = (PROVISIONS_DIR / "shoulder-open-morth-2024.yaml").read_text(encoding="utf-8")
    (tmp_path / "bad.yaml").write_text(body + "surprise: 1\n", encoding="utf-8")
    from roadster.registry.loader import load_provisions

    with pytest.raises(RegistryError):
        load_provisions(tmp_path)


def test_shipped_bindings_point_at_existing_active_cards() -> None:
    bindings = load_bindings(BINDINGS_PATH)
    ids = {c.id for c in load_rule_cards() if c.status != "DISABLED"}
    assert set(bindings) <= {c.id for c in load_rule_cards()}
    assert ids <= set(bindings)


def test_shipped_provisions_above_c_have_a_source() -> None:
    for p in load_registry().provisions:
        assert isinstance(p, Provision)
        if p.provenance is Provenance.C:
            continue
        assert p.source_url is not None and p.citation.strip(), p.id


def test_rule_cards_are_rulecard_instances() -> None:
    assert all(isinstance(c, RuleCard) for c in load_rule_cards())


def _binding():  # type: ignore[no-untyped-def]
    from roadster.registry.loader import Binding

    return Binding(rule_id="RC-X", claim_attribute="shoulder_width_m", direction="MIN")
