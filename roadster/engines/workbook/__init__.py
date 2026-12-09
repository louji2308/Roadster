"""Sample-aware workbook integrity engine. Emits candidates only."""

from roadster.engines.workbook.engine import WorkbookIntegrityEngine

engine = WorkbookIntegrityEngine()

__all__ = ["WorkbookIntegrityEngine", "engine"]
