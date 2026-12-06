"""Sample-aware derivation-chain engine (D20). Emits candidates only."""

from roadster.engines.derivation.engine import DerivationChainEngine

engine = DerivationChainEngine()

__all__ = ["DerivationChainEngine", "engine"]
