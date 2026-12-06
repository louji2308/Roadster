from roadster.ml.calibrate import Calibrator
from roadster.ml.training import labels_for_findings
from roadster.skeptic import run
from tests.skeptic.factories import candidate, claim


def test_no_artifact_means_raw_confidence_identity() -> None:
    # Owner decision: calibration is not shipped; raw confidence is kept.
    model = Calibrator.load()
    assert not model.fitted
    assert model.version == "identity"
    assert all(model.predict(x) == x for x in (0, 0.1, 0.9, 1))


def test_labels_use_families_and_anchor_matching() -> None:
    anchor = {"id": "a", "doc_id": "d", "location": {"page": 1}}
    manifest = {
        "anchors": [anchor],
        "defects": [
            {"id": "x", "family": "D01", "anchor_ids": ["a"], "must_stay_silent": False}
        ],
    }
    finding = {
        "rule_id": "ARITH-LINE-AMOUNT",
        "evidence_pair": [{"doc_id": "d", "location": {"page": 1}}],
        "verdict": "CONFLICT",
    }
    assert labels_for_findings(manifest, [finding, {**finding, "rule_id": "UNKNOWN"}]) == [1, 0]


def test_skeptic_loads_artifact_without_changing_severity() -> None:
    candidates = [candidate("a", "b")]
    claims = [claim("a", "10.00"), claim("b", "12.00")]
    [raw] = run(candidates, claims, calibrator=Calibrator())
    [calibrated] = run(candidates, claims)
    assert calibrated.model_stamp.model_version == Calibrator.load().version == "identity"
    assert calibrated.severity == raw.severity
    assert calibrated.verdict == raw.verdict
    assert 0 <= calibrated.confidence <= 1
