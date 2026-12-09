"""Sample-aware derivation-chain engine. Emits candidates only."""

from roadster.engines.derivation.engine import DerivationChainEngine

engine = DerivationChainEngine()

__all__ = ["DerivationChainEngine", "engine"]
