"""Shared fixtures for the synthetic-package tests."""

from __future__ import annotations

from pathlib import Path

import pytest
from roadster.synth.package import PackageResult, build_package

#: A seed that is not the committed fixture, so the tests do not depend on it.
TEST_SEED = 7


@pytest.fixture(scope="session")
def package(tmp_path_factory: pytest.TempPathFactory) -> PackageResult:
    root = tmp_path_factory.mktemp("synth-canonical")
    return build_package(TEST_SEED, root)


@pytest.fixture(scope="session")
def package_root(package: PackageResult) -> Path:
    return package.root
