"""Synthetic package generator: deterministic fixtures with ground-truth anchors.

Nothing here touches the sample or the network. Every value is ``Decimal`` and every
document is watermarked SYNTHETIC.
"""

from roadster.synth.model import ProjectTruth, build_truth, split_for_seed
from roadster.synth.package import PackageResult, build_package

__all__ = ["PackageResult", "ProjectTruth", "build_package", "build_truth", "split_for_seed"]
