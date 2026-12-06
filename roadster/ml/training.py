"""Train and evaluate confidence calibration on generated synthetic packages only."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any

from roadster.assure.mapping import families_of, overlaps
from roadster.assure.scoreboard import RAISED_VERDICTS
from roadster.ml.calibrate import DEFAULT_PATH, Calibrator
from roadster.ml.metrics import brier_score, expected_calibration_error


def labels_for_findings(manifest: dict[str, Any], findings: list[dict[str, Any]]) -> list[int]:
    anchors = {anchor["id"]: anchor for anchor in manifest["anchors"]}
    labels = []
    for finding in findings:
        defect_family, negative_family = families_of(finding)
        raised = finding.get("verdict") in RAISED_VERDICTS
        correct = False
        for defect in manifest["defects"]:
            negative = defect["must_stay_silent"]
            family = negative_family if negative else defect_family
            if family != defect["family"] or raised == negative:
                continue
            locations = [anchors[a] for a in defect["anchor_ids"] if a in anchors]
            if overlaps(finding, locations):
                correct = True
                break
        labels.append(int(correct))
    return labels


def synthetic_samples(seed: int, split: str, root: Path) -> tuple[list[float], list[int]]:
    from roadster.pipeline import run_pipeline
    from roadster.synth.package import build_package

    package = root / f"package-{seed}"
    result = build_package(seed=seed, out=package)
    manifest = result.manifest
    if manifest["mode"] != "SYNTHETIC" or manifest["split"] != split:
        raise ValueError("synthetic package split mismatch")
    run = run_pipeline(seed=seed, package=package, out=root / f"run-{seed}")
    findings = json.loads(run.findings_path.read_text(encoding="utf-8"))["findings"]
    return [float(f["confidence"]) for f in findings], labels_for_findings(manifest, findings)


def main() -> None:
    # Run in a fresh checkout without an existing artifact: skeptic then emits raw scores.
    if DEFAULT_PATH.exists():
        raise RuntimeError("remove existing artifact before collecting raw synthetic scores")
    with tempfile.TemporaryDirectory(prefix="roadster-calibration-") as tmp:
        root = Path(tmp)
        train_scores, train_labels = synthetic_samples(0, "train", root)
        test_scores, test_labels = synthetic_samples(100, "test", root)
        model = Calibrator.fit(train_scores, train_labels, learning_rate=0.01, epochs=4000)
        probs = [model.predict(score) for score in test_scores]
        model.save()
        data = json.loads(DEFAULT_PATH.read_text(encoding="utf-8"))
        data["note"] = "trained on synthetic train split, mode SYNTHETIC"
        DEFAULT_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
        print(f"train={len(train_labels)} test={len(test_labels)}")
        print(f"ECE={expected_calibration_error(probs, test_labels):.8f}")
        print(f"Brier={brier_score(probs, test_labels):.8f}")


if __name__ == "__main__":
    main()
