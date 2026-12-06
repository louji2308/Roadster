"""Sample-aware project-identity engine (D15). Emits candidates only."""

from roadster.engines.identity.engine import ProjectIdentityEngine

engine = ProjectIdentityEngine()

__all__ = ["ProjectIdentityEngine", "engine"]
