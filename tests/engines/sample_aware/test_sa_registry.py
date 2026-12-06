"""Every sample-aware package exposes an Engine: module-level ``engine`` and registry attrs."""

from __future__ import annotations

import importlib

import pytest
from contracts.models import Mode
from support import Ctx

PACKAGES = ("workbook", "identity", "interval", "kmz", "derivation")


@pytest.mark.parametrize("name", PACKAGES)
def test_package_exposes_engine_and_registration(name: str):
    module = importlib.import_module(f"roadster.engines.{name}")
    engine = module.engine
    assert callable(engine.run)
    assert engine.engine_id.startswith("sample_aware.")
    assert engine.families
    assert engine.mode is Mode.SYNTHETIC


@pytest.mark.parametrize("name", PACKAGES)
def test_engine_is_silent_on_an_empty_ledger(name: str):
    module = importlib.import_module(f"roadster.engines.{name}")
    assert module.engine.run(Ctx([])) == []
