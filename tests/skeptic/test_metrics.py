from __future__ import annotations

import pytest
from roadster.ml.metrics import brier_score, expected_calibration_error, reliability_bins


def test_brier_is_zero_for_perfect_predictions() -> None:
    assert brier_score([1.0, 0.0, 1.0], [1, 0, 1]) == 0.0


def test_brier_known_value() -> None:
    assert brier_score([0.5, 0.5], [1, 0]) == pytest.approx(0.25)


def test_ece_is_zero_when_confidence_matches_frequency() -> None:
    probs = [0.25] * 4
    labels = [1, 0, 0, 0]
    assert expected_calibration_error(probs, labels) == pytest.approx(0.0)


def test_ece_detects_overconfidence() -> None:
    assert expected_calibration_error([0.9] * 10, [0] * 10) == pytest.approx(0.9)


def test_reliability_bins_cover_all_points() -> None:
    probs = [0.05, 0.15, 0.55, 0.95, 1.0]
    labels = [0, 0, 1, 1, 1]
    bins = reliability_bins(probs, labels, n_bins=10)
    assert len(bins) == 10
    assert sum(b.count for b in bins) == len(probs)
    top = bins[-1]
    assert top.count == 2 and top.observed_rate == pytest.approx(1.0)


def test_metrics_reject_bad_input() -> None:
    with pytest.raises(ValueError):
        brier_score([], [])
    with pytest.raises(ValueError):
        brier_score([1.2], [1])
    with pytest.raises(ValueError):
        reliability_bins([0.5], [1], n_bins=0)
