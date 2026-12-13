import json
from pathlib import Path

from reportlab.pdfgen import canvas
from roadster.cli import main
from roadster.pipeline.cache import read_json
from roadster.workspace.packages import PACKAGE_TYPES_FILE, RUN_DIR


def test_doctor_passes_on_bootstrapped_env() -> None:
    assert main(["doctor"]) == 0


def test_no_command_prints_help(capsys) -> None:
    assert main([]) == 0
    assert "roadster" in capsys.readouterr().out


def _package(tmp_path: Path) -> Path:
    package = tmp_path / "package"
    package.mkdir()
    writer = canvas.Canvas(str(package / "schedule_b.pdf"))
    writer.drawString(72, 720, "SCHEDULE B SUMMARY")
    writer.showPage()
    writer.save()
    return package


def test_a_cli_run_uses_the_confirmed_types_file(tmp_path: Path) -> None:
    package = _package(tmp_path)
    types = tmp_path / "types.json"
    types.write_text(json.dumps({"schedule_b.pdf": "SCHEDULE_B"}), encoding="utf-8")
    workspace = tmp_path / "workspaces"

    assert (
        main(
            [
                "run",
                "--package",
                str(package),
                "--project",
                "typed-run",
                "--workspace",
                str(workspace),
                "--types",
                str(types),
            ]
        )
        == 0
    )

    assert read_json(workspace / "typed-run" / PACKAGE_TYPES_FILE) == {"schedule_b.pdf": "SCHEDULE_B"}
    view = read_json(workspace / "typed-run" / RUN_DIR / "view.json")
    assert view["coverage"]["documents"][0]["type_unconfirmed"] is False


def test_a_cli_run_refuses_an_unknown_type(tmp_path: Path) -> None:
    package = _package(tmp_path)
    types = tmp_path / "types.json"
    types.write_text(json.dumps({"schedule_b.pdf": "NOT_A_TYPE"}), encoding="utf-8")
    workspace = tmp_path / "workspaces"

    assert (
        main(
            [
                "run",
                "--package",
                str(package),
                "--project",
                "bad-type",
                "--workspace",
                str(workspace),
                "--types",
                str(types),
            ]
        )
        == 2
    )
    assert not (workspace / "bad-type").exists()


def test_officer_bid_date_is_parsed_and_never_guessed() -> None:
    from datetime import date

    import pytest
    from roadster.cli import _officer_bid_date

    assert _officer_bid_date(None) is None
    assert _officer_bid_date("2024-08-03") == date(2024, 8, 3)
    with pytest.raises(ValueError):
        _officer_bid_date("03/08/2024")
