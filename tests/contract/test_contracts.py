from tools.contract_check import run_checks


def test_contracts_agree() -> None:
    results = run_checks()
    failures = {name: problems for name, problems in results.items() if problems}
    assert failures == {}
