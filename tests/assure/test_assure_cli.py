from roadster.cli import main


def test_assure_writes_not_run_scoreboard(tmp_path, capsys) -> None:
    code = main(
        [
            "assure",
            "--findings",
            str(tmp_path / "absent.json"),
            "--extraction",
            str(tmp_path / "absent-extraction.json"),
            "--out",
            str(tmp_path / "out"),
        ]
    )
    assert code == 0
    assert "scoreboard not run" in capsys.readouterr().out
    assert (tmp_path / "out" / "scoreboard.json").is_file()


def test_assure_refuses_demo_path(tmp_path, capsys) -> None:
    code = main(["assure", "--findings", str(tmp_path / "Demo" / "findings.json")])
    assert code == 2
    assert "Demo" in capsys.readouterr().err
