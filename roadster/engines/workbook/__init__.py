"""Sample-aware workbook integrity engine (D17). Emits candidates only."""

from roadster.engines.workbook.engine import WorkbookIntegrityEngine

engine = WorkbookIntegrityEngine()

__all__ = ["WorkbookIntegrityEngine", "engine"]
