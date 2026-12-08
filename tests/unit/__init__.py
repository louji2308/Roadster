from pathlib import Path

import pytest
from tools import scope_check

PLAN = Path(scope_check.ROOT) / "orchestration" / "plans" / "P0.plan.md"

pytestmark = pytest.mark.skipif(not PLAN.exists(), reason="P0 plan is internal; absent in the source archive")


def test_double_star_matches_nested_paths() -> None:
    assert scope_check.matches("tools/contract_check.py", ["tools/**"])
    assert scope_check.matches("tools/nested/deep.py", ["tools/**"])
    assert not scope_check.matches("roadster/cli.py", ["tools/**"])


def test_lane_ownership_is_parsed_from_the_plan() -> None:
    owned, excluded = scope_check.owned_patterns(PLAN, "L0A")
    assert "tools/**" in owned
    assert "Makefile" in owned
    assert "tools/orch*" in excluded or "tools/orch.sh" in excluded


def test_out_of_lane_path_is_rejected() -> None:
    assert (
        scope_check.main(["--lane", "L0A", "--plan", str(PLAN), "--paths", "ui/src/main.tsx"]) == 1
    )


def test_lane_owned_and_common_paths_pass() -> None:
    paths = ["tools/contract_check.py", "tests/unit/test_cli.py", "Makefile"]
    assert scope_check.main(["--lane", "L0A", "--plan", str(PLAN), "--paths", *paths]) == 0


def test_excluded_path_is_rejected() -> None:
    assert scope_check.main(["--lane", "L0A", "--plan", str(PLAN), "--paths", "tools/orch.sh"]) == 1


def test_l0a_scaffold_is_allowed() -> None:
    # P0 plan L0A MUST names the FastAPI/CLI hello; `owns` omits these files (ASK sent to O).
    assert (
        scope_check.main(["--lane", "L0A", "--plan", str(PLAN), "--paths", "roadster/api/app.py"])
        == 0
    )


def test_unknown_lane_errors() -> None:
    with pytest.raises(SystemExit):
        scope_check.owned_patterns(PLAN, "L9Z")
