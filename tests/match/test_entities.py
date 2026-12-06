"""Rule-based entity matcher (L1B MUST: matcher on entity type + chainage tolerance)."""

from __future__ import annotations

from decimal import Decimal

import pytest
import yaml
from contracts.models import Asset, Basis
from roadster.match.entities import (
    AMBIGUOUS,
    NO_ASSET,
    NO_CHAINAGE,
    NO_RULE,
    RULE_AMBIGUOUS,
    EntityRow,
    MatchRule,
    RuleError,
    load_rules,
    match_entities,
)


def asset(asset_id: str, asset_type: str, chainage: str | None) -> Asset:
    return Asset(
        id=asset_id,
        asset_type=asset_type,
        chainage_m=None if chainage is None else Decimal(chainage),
        basis=Basis.DESIGN,
    )


def test_default_rule_table_loads() -> None:
    rules = load_rules()
    assert len(rules) >= 5
    assert {rule.asset_type for rule in rules} >= {"bridge", "culvert", "pavement_layer"}
    assert all(isinstance(rule.tolerance_m, Decimal) for rule in rules)


def test_keyword_match_is_boundary_aware() -> None:
    bridge = next(rule for rule in load_rules() if rule.id == "bridge")
    assert bridge.matches_text("Minor Bridge at Km 12+340") > 0
    assert bridge.matches_text("Bridging works") == 0


def test_rows_match_assets_within_tolerance() -> None:
    assets = [
        asset("a-bridge-1", "bridge", "12340"),
        asset("a-culvert-1", "culvert", "13000"),
    ]
    rows = [
        EntityRow("r1", "Minor bridge", Decimal("12345")),
        EntityRow("r2", "Box culvert", Decimal("13020")),
    ]
    report = match_entities(rows, assets)
    assert [(item.row_key, item.asset_id) for item in report.assignments] == [
        ("r1", "a-bridge-1"),
        ("r2", "a-culvert-1"),
    ]
    assert report.assignments[0].delta_m == Decimal("5")
    assert report.unmatched_rows == ()
    assert report.unmatched_assets == ()


def test_row_outside_tolerance_is_unmatched_not_forced() -> None:
    assets = [asset("a-bridge-1", "bridge", "12340")]
    rows = [EntityRow("r1", "Minor bridge", Decimal("15000"))]
    report = match_entities(rows, assets)
    assert report.assignments == ()
    assert report.reason_for("r1") == NO_ASSET
    assert report.unmatched_assets == ("a-bridge-1",)


def test_row_without_a_chainage_abstains() -> None:
    assets = [asset("a-bridge-1", "bridge", "12340")]
    report = match_entities([EntityRow("r1", "Minor bridge", None)], assets)
    assert report.reason_for("r1") == NO_CHAINAGE


def test_unknown_entity_type_is_reported_not_guessed() -> None:
    report = match_entities([EntityRow("r1", "Toll plaza building", Decimal("100"))], [])
    assert report.reason_for("r1") == NO_RULE


def test_each_asset_matches_at_most_one_row() -> None:
    assets = [asset("a-bridge-1", "bridge", "12340")]
    rows = [
        EntityRow("r1", "Minor bridge", Decimal("12340")),
        EntityRow("r2", "Major bridge", Decimal("12341")),
    ]
    report = match_entities(rows, assets)
    assert [item.row_key for item in report.assignments] == ["r1"]
    assert report.reason_for("r2") == NO_ASSET


def test_two_equally_close_assets_are_ambiguous() -> None:
    assets = [
        asset("a-bridge-1", "bridge", "12340"),
        asset("a-bridge-2", "bridge", "12350"),
    ]
    report = match_entities([EntityRow("r1", "Minor bridge", Decimal("12345"))], assets)
    assert report.assignments == ()
    assert report.reason_for("r1") == AMBIGUOUS


def test_two_rules_with_one_keyword_are_ambiguous() -> None:
    rules = (
        MatchRule("one", "bridge", ("bridge",), Decimal("25")),
        MatchRule("two", "culvert", ("bridge",), Decimal("25")),
    )
    report = match_entities(
        [EntityRow("r1", "Bridge", Decimal("0"))],
        [asset("a-bridge-1", "bridge", "0")],
        rules,
    )
    assert report.assignments == ()
    assert report.reason_for("r1") == RULE_AMBIGUOUS


def test_longest_keyword_wins() -> None:
    rules = (
        MatchRule("general", "structure", ("bridge",), Decimal("25")),
        MatchRule("specific", "bridge", ("minor bridge",), Decimal("25")),
    )
    report = match_entities(
        [EntityRow("r1", "Minor bridge", Decimal("0"))],
        [asset("a-bridge-1", "bridge", "0")],
        rules,
    )
    assert report.assignments[0].rule_id == "specific"


def test_matching_is_deterministic() -> None:
    assets = [asset("a-culvert-1", "culvert", "500")]
    rows = [EntityRow("r1", "Pipe culvert", Decimal("510"))]
    first = match_entities(rows, assets)
    second = match_entities(rows, assets)
    assert first == second


@pytest.mark.parametrize(
    ("entry", "message"),
    [
        ({"id": "", "asset_type": "bridge", "keywords": ["b"], "tolerance_m": 1}, "non-empty id"),
        (
            {"id": "x", "asset_type": "bridge", "keywords": [], "tolerance_m": 1},
            "non-empty keyword",
        ),
        (
            {"id": "x", "asset_type": "bridge", "keywords": ["b"], "tolerance_m": "abc"},
            "tolerance",
        ),
        ({"id": "x", "asset_type": "", "keywords": ["b"], "tolerance_m": 1}, "asset_type"),
    ],
)
def test_rule_validation(tmp_path, entry, message: str) -> None:
    path = tmp_path / "rules.yaml"
    path.write_text(yaml.safe_dump({"version": 0, "rules": [entry]}), encoding="utf-8")
    with pytest.raises(RuleError, match=message):
        load_rules(path)


def test_duplicate_rule_id_is_rejected(tmp_path) -> None:
    entry = {"id": "x", "asset_type": "bridge", "keywords": ["b"], "tolerance_m": 1}
    path = tmp_path / "rules.yaml"
    path.write_text(
        yaml.safe_dump({"version": 0, "rules": [entry, dict(entry)]}), encoding="utf-8"
    )
    with pytest.raises(RuleError, match="duplicate rule id"):
        load_rules(path)


def test_negative_tolerance_is_rejected(tmp_path) -> None:
    path = tmp_path / "rules.yaml"
    entry = {"id": "x", "asset_type": "bridge", "keywords": ["b"], "tolerance_m": -1}
    path.write_text(yaml.safe_dump({"version": 0, "rules": [entry]}), encoding="utf-8")
    with pytest.raises(RuleError, match=">= 0"):
        load_rules(path)
