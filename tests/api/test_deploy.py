"""Deployed-mode guard: refuses private or sample paths and keeps writes out of the repo."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from roadster import REPO_ROOT
from roadster.api.app import create_app
from roadster.api.deploy import (
    DEPLOY_DATA_DIR,
    DeployConfigError,
    check_deployed_config,
    deployed_data_dir,
)
from roadster.api.store import default_data_dir
from roadster.privacy import ForbiddenPathError, guard_path

FORBIDDEN_DATA_DIRS = [
    REPO_ROOT / ".private" / "api-data",
    REPO_ROOT / "Demo" / "NH-test",
    REPO_ROOT / "docs" / "sample" / "state",
    REPO_ROOT / "data" / "public" / "state",
]


@pytest.mark.parametrize("path", FORBIDDEN_DATA_DIRS, ids=lambda p: p.parts[-2])
def test_deployed_config_refuses_forbidden_data_dir(path: Path) -> None:
    with pytest.raises(DeployConfigError, match="refused"):
        check_deployed_config({"ROADSTER_DEPLOY": "1", "ROADSTER_DATA_DIR": str(path)})


def test_deployed_config_refuses_repository_state_dir() -> None:
    env = {"ROADSTER_DEPLOY": "1", "ROADSTER_DATA_DIR": str(REPO_ROOT / "state")}
    with pytest.raises(DeployConfigError, match="outside the repository"):
        check_deployed_config(env)


@pytest.mark.parametrize("mode", ["SYNTHETIC", "DEMO", "live"])
def test_deployed_config_refuses_non_real_mode(mode: str) -> None:
    with pytest.raises(DeployConfigError, match="REAL"):
        check_deployed_config({"ROADSTER_DEPLOY": "1", "ROADSTER_MODE": mode})


@pytest.mark.parametrize("mode", ["REAL", "real", ""])
def test_deployed_config_accepts_real_or_unset_mode(mode: str) -> None:
    check_deployed_config({"ROADSTER_DEPLOY": "1", "ROADSTER_MODE": mode})


def test_deployed_config_refuses_private_root() -> None:
    with pytest.raises(DeployConfigError, match="ROADSTER_PRIVATE"):
        check_deployed_config({"ROADSTER_DEPLOY": "1", "ROADSTER_PRIVATE": "/tmp/x"})


def test_deployed_config_accepts_default_state() -> None:
    check_deployed_config({"ROADSTER_DEPLOY": "1", "ROADSTER_MODE": "REAL"})
    check_deployed_config({"ROADSTER_DEPLOY": "1"})
    assert deployed_data_dir({"ROADSTER_DEPLOY": "1"}) == DEPLOY_DATA_DIR
    assert DEPLOY_DATA_DIR.parent == Path(tempfile.gettempdir())


def test_non_deployed_config_is_not_checked() -> None:
    check_deployed_config({"ROADSTER_MODE": "REAL", "ROADSTER_DATA_DIR": str(REPO_ROOT / ".private")})


def test_deployed_app_refuses_to_start_on_forbidden_data_dir(monkeypatch) -> None:
    monkeypatch.setenv("ROADSTER_DEPLOY", "1")
    monkeypatch.setenv("ROADSTER_DATA_DIR", str(REPO_ROOT / ".private" / "api-data"))
    with pytest.raises(DeployConfigError):
        create_app()


def test_deployed_import_fails_before_serving() -> None:
    env = {
        **os.environ,
        "ROADSTER_DEPLOY": "1",
        "ROADSTER_DATA_DIR": str(REPO_ROOT / ".private" / "api-data"),
    }
    result = subprocess.run(
        [sys.executable, "-c", "import roadster.api.app"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "DeployConfigError" in result.stderr


def test_vercel_entrypoint_imports() -> None:
    env = {key: value for key, value in os.environ.items() if not key.startswith("ROADSTER_")}
    result = subprocess.run(
        [sys.executable, "-c", "import api.index as m; print(m.app.title)"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == "Roadster API"


def test_vercel_entrypoint_refuses_private_state_dir() -> None:
    env = {key: value for key, value in os.environ.items() if not key.startswith("ROADSTER_")}
    env["ROADSTER_DATA_DIR"] = str(REPO_ROOT / ".private" / "api-data")
    result = subprocess.run(
        [sys.executable, "-c", "import api.index"],
        cwd=REPO_ROOT,
        env=env,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode != 0
    assert "DeployConfigError" in result.stderr


def test_deployed_meta_is_real(monkeypatch, tmp_path) -> None:
    state = tmp_path / "state"
    monkeypatch.setenv("ROADSTER_DEPLOY", "1")
    monkeypatch.delenv("ROADSTER_MODE", raising=False)
    monkeypatch.setenv("ROADSTER_DATA_DIR", str(state))
    client = TestClient(create_app())
    assert client.get("/api/meta").json()["mode"] == "REAL"
    assert default_data_dir() == state


def test_deployed_import_is_refused_before_any_path_check(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("ROADSTER_DEPLOY", "1")
    monkeypatch.setenv("ROADSTER_DATA_DIR", str(tmp_path / "state"))
    client = TestClient(create_app())
    response = client.post(
        "/api/projects/SYN-PROJECT-01/import",
        json={"local_path": str(tmp_path / "does-not-exist")},
    )
    assert response.status_code == 403
    assert response.json()["code"] == "DEPLOY_READ_ONLY"


def test_deployed_default_state_is_temp_dir(monkeypatch) -> None:
    monkeypatch.setenv("ROADSTER_DEPLOY", "1")
    monkeypatch.delenv("ROADSTER_DATA_DIR", raising=False)
    assert default_data_dir() == DEPLOY_DATA_DIR


def test_deployed_guard_refuses_private_assurance_paths(monkeypatch) -> None:
    monkeypatch.setenv("ROADSTER_DEPLOY", "1")
    monkeypatch.delenv("ROADSTER_PRIVATE", raising=False)
    with pytest.raises(ForbiddenPathError, match="deployed"):
        guard_path(REPO_ROOT / ".private" / "sample-run" / "findings.json")
    with pytest.raises(ForbiddenPathError):
        guard_path(REPO_ROOT / "data" / "public" / "x.json")


def test_deployed_data_dir_respects_env_override(tmp_path) -> None:
    assert deployed_data_dir({"ROADSTER_DATA_DIR": str(tmp_path)}) == tmp_path
