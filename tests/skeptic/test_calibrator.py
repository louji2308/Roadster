from __future__ import annotations

from pathlib import Path

import pytest
from roadster.ml.calibrate import Calibrator


def test_identity_calibrator_passes_raw_score_through() -> None:
    calibrator = Calibrator()
    assert not calibrator.fitted
    assert calibrator.predict(0.42) == 0.42
    assert calibrator.predict(1.7) == 1.0


def test_missing_artifact_falls_back_to_identity(tmp_path: Path) -> None:
    assert Calibrator.load(tmp_path / "absent.json") == Calibrator()


def test_fit_is_monotonic_and_moves_low_scores_down() -> None:
    scores = [0.2, 0.3, 0.25, 0.7, 0.8, 0.75]
    labels = [0, 0, 0, 1, 1, 1]
    calibrator = Calibrator.fit(scores, labels)
    assert calibrator.fitted
    assert calibrator.predict(0.2) < calibrator.predict(0.8)
    assert 0.0 <= calibrator.predict(0.5) <= 1.0


def test_save_and_load_round_trip(tmp_path: Path) -> None:
    calibrator = Calibrator.fit([0.1, 0.9], [0, 1])
    path = tmp_path / "calibrator.json"
    calibrator.save(path)
    assert Calibrator.load(path) == calibrator


def test_fit_requires_both_classes() -> None:
    with pytest.raises(ValueError):
        Calibrator.fit([0.2, 0.4], [1, 1])


def test_fit_rejects_non_binary_labels() -> None:
    with pytest.raises(ValueError):
        Calibrator.fit([0.2, 0.4], [0, 2])
