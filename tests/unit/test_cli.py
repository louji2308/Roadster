from roadster.cli import main


def test_doctor_passes_on_bootstrapped_env() -> None:
    assert main(["doctor"]) == 0


def test_no_command_prints_help(capsys) -> None:
    assert main([]) == 0
    assert "roadster" in capsys.readouterr().out
