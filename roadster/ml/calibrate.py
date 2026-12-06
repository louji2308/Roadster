"""Confidence calibrator: changes confidence only, never severity or verdict.

Logistic regression on logit(raw score), fitted by plain gradient descent. With no artifact
on disk the calibrator is the identity, so the pipeline runs without a trained model.
"""

from __future__ import annotations

import json
import math
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import Any, cast

DEFAULT_PATH = Path(__file__).resolve().parents[2] / "artifacts" / "calibrator.json"
IDENTITY = "identity"
_EPS = 1e-6


def _clamp(p: float) -> float:
    return min(max(p, _EPS), 1.0 - _EPS)


def _logit(p: float) -> float:
    q = _clamp(p)
    return math.log(q / (1.0 - q))


def _sigmoid(z: float) -> float:
    if z >= 0:
        return 1.0 / (1.0 + math.exp(-z))
    expz = math.exp(z)
    return expz / (1.0 + expz)


@dataclass(frozen=True)
class Calibrator:
    weight: float = 1.0
    bias: float = 0.0
    version: str = IDENTITY

    @property
    def fitted(self) -> bool:
        return self.version != IDENTITY

    def predict(self, raw: float) -> float:
        if not self.fitted:
            return min(max(raw, 0.0), 1.0)
        return _sigmoid(self.weight * _logit(raw) + self.bias)

    @classmethod
    def fit(
        cls,
        scores: Sequence[float],
        labels: Sequence[int],
        *,
        learning_rate: float = 0.5,
        epochs: int = 800,
        l2: float = 1e-3,
        version: str = "logreg-1",
    ) -> Calibrator:
        if len(scores) != len(labels) or not scores:
            raise ValueError("scores and labels must be non-empty and equal length")
        if any(y not in (0, 1) for y in labels):
            raise ValueError("labels must be 0 or 1")
        if len(set(labels)) < 2:
            raise ValueError("both classes must be present to fit a calibrator")
        xs = [_logit(s) for s in scores]
        n = len(xs)
        weight, bias = 1.0, 0.0
        for _ in range(epochs):
            grad_w = 0.0
            grad_b = 0.0
            for x, y in zip(xs, labels, strict=True):
                err = _sigmoid(weight * x + bias) - y
                grad_w += err * x
                grad_b += err
            weight -= learning_rate * (grad_w / n + l2 * weight)
            bias -= learning_rate * (grad_b / n)
        return cls(weight=weight, bias=bias, version=version)

    def save(self, path: Path = DEFAULT_PATH) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        data = {"version": self.version, "weight": self.weight, "bias": self.bias}
        path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path = DEFAULT_PATH) -> Calibrator:
        if not path.exists():
            return cls()
        raw = cast(dict[str, Any], json.loads(path.read_text(encoding="utf-8")))
        return cls(
            weight=float(raw["weight"]), bias=float(raw["bias"]), version=str(raw["version"])
        )
