from roadster.assure.mapping import families_of


def test_rule_outside_tables_falls_back_to_manifest_family_code() -> None:
    assert families_of({"rule_id": "D18-GAP", "family": "D18"}) == ("D18", None)


def test_rule_in_table_wins_over_family_field() -> None:
    assert families_of({"rule_id": "CONS-ATTRIBUTE-DRIFT", "family": "consistency"}) == (
        "D06",
        None,
    )


def test_unknown_rule_without_manifest_code_is_not_scored() -> None:
    assert families_of({"rule_id": "CHAIN-NON-MONOTONIC", "family": "chainage_checks"}) == (
        None,
        None,
    )


def test_hard_negative_rule_keeps_its_twin_family() -> None:
    assert families_of({"rule_id": "BOQ-QTY-AREA"}) == ("D14", "H04")
