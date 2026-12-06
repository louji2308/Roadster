import pytest
from roadster.assure.wilson import wilson_interval


def _bounds(successes: int, trials: int) -> tuple[float, float]:
    bounds = wilson_interval(successes, trials)
    assert bounds is not None
    return bounds


def test_wilson_matches_known_values() -> None:
    low, high = _bounds(8, 10)
    assert low == pytest.approx(0.4902, abs=1e-4)
    assert high == pytest.approx(0.9433, abs=1e-4)


def test_wilson_bounds_at_zero_and_full_success() -> None:
    low, high = _bounds(0, 10)
    assert low == 0.0
    assert high == pytest.approx(0.2775, abs=1e-4)
    low, high = _bounds(10, 10)
    assert low == pytest.approx(0.7225, abs=1e-4)
    assert high == pytest.approx(1.0)


def test_wilson_is_none_without_trials() -> None:
    assert wilson_interval(0, 0) is None


def test_wilson_rejects_impossible_counts() -> None:
    with pytest.raises(ValueError):
        wilson_interval(3, 2)
