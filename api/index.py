"""Vercel entrypoint for the synthetic Roadster API. See docs/submission/deploy.md."""

import os
import sys
from pathlib import Path

os.environ["ROADSTER_DEPLOY"] = "1"
os.environ.setdefault("ROADSTER_MODE", "SYNTHETIC")

_ROOT = Path(__file__).resolve().parent.parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from roadster.api.app import app  # noqa: E402

__all__ = ["app"]
