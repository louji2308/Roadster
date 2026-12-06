"""Regression tests for the design-constitution linter (P0/L0B)."""

from pathlib import Path

from tools.design_lint import BAD_FIXTURE, GOOD_FIXTURE, RULES, scan, selftest


def test_selftest_passes() -> None:
    assert selftest() == 0


def test_seeded_fixture_hits_every_rule(tmp_path: Path) -> None:
    bad = tmp_path / "bad.css"
    bad.write_text(BAD_FIXTURE, encoding="utf-8")

    rules = {violation.rule for violation in scan([bad])}

    assert rules == set(RULES)


def test_clean_fixture_is_silent(tmp_path: Path) -> None:
    good = tmp_path / "good.css"
    good.write_text(GOOD_FIXTURE, encoding="utf-8")

    assert scan([good]) == []
