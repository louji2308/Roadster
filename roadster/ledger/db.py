"""SQLAlchemy 2 schema for the twelve C1 tables on SQLite with WAL enabled.

Each table stores the contract payload verbatim in ``payload`` (the C1 model's canonical
JSON, so ``Decimal`` values stay exact text) next to the few scalar columns the officer
workbench filters on. The payload is the source of truth; the columns are indexes into
it. Table names are the plan's decision: snake_case plural of the C1 class.
"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, String, Text, create_engine, event
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

DEFAULT_DB_FILENAME = "roadster.sqlite3"

# The twelve C1 tables (plan P1: "DB table names (C1)"), in dependency-free order.
TABLE_NAMES: tuple[str, ...] = (
    "projects",
    "assets",
    "documents",
    "claims",
    "candidates",
    "refutations",
    "findings",
    "reviews",
    "coverage_records",
    "provisions",
    "rule_cards",
    "templates",
)


class Base(DeclarativeBase):
    """Declarative base for the ledger schema."""


class PayloadMixin:
    """Primary key plus the verbatim C1 payload; copied into every table."""

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    payload: Mapped[str] = mapped_column(Text, nullable=False)


class ProjectRow(PayloadMixin, Base):
    __tablename__ = "projects"

    code: Mapped[str] = mapped_column(Text, index=True)
    mode: Mapped[str] = mapped_column(String(16), index=True)


class AssetRow(PayloadMixin, Base):
    __tablename__ = "assets"

    asset_type: Mapped[str] = mapped_column(Text, index=True)
    basis: Mapped[str] = mapped_column(String(16), index=True)
    chainage_m: Mapped[str | None] = mapped_column(Text, nullable=True)


class DocumentRow(PayloadMixin, Base):
    __tablename__ = "documents"

    type: Mapped[str] = mapped_column(String(24), index=True)
    revision: Mapped[str] = mapped_column(Text, index=True)


class ClaimRow(PayloadMixin, Base):
    __tablename__ = "claims"

    entity_type: Mapped[str] = mapped_column(Text, index=True)
    entity_key: Mapped[str] = mapped_column(Text, index=True)
    attribute: Mapped[str] = mapped_column(Text, index=True)


class CandidateRow(PayloadMixin, Base):
    __tablename__ = "candidates"

    rule_id: Mapped[str] = mapped_column(Text, index=True)
    family: Mapped[str] = mapped_column(Text, index=True)


class RefutationRow(PayloadMixin, Base):
    __tablename__ = "refutations"

    finding_id: Mapped[str] = mapped_column(Text, index=True)
    test: Mapped[str] = mapped_column(String(24), index=True)


class FindingRow(PayloadMixin, Base):
    __tablename__ = "findings"

    rule_id: Mapped[str] = mapped_column(Text, index=True)
    family: Mapped[str] = mapped_column(Text, index=True)
    severity: Mapped[str] = mapped_column(String(16), index=True)
    verdict: Mapped[str] = mapped_column(String(32), index=True)


class ReviewRow(PayloadMixin, Base):
    __tablename__ = "reviews"

    finding_id: Mapped[str] = mapped_column(Text, index=True)
    status: Mapped[str] = mapped_column(String(16), index=True)
    officer: Mapped[str] = mapped_column(Text, nullable=False)


class CoverageRecordRow(PayloadMixin, Base):
    __tablename__ = "coverage_records"

    rule_id: Mapped[str] = mapped_column(Text, index=True)


class ProvisionRow(PayloadMixin, Base):
    __tablename__ = "provisions"

    authority: Mapped[str] = mapped_column(String(24), index=True)
    parameter: Mapped[str] = mapped_column(Text, index=True)


class RuleCardRow(PayloadMixin, Base):
    __tablename__ = "rule_cards"

    parameter: Mapped[str] = mapped_column(Text, index=True)
    status: Mapped[str] = mapped_column(String(16), index=True)


class TemplateRow(PayloadMixin, Base):
    __tablename__ = "templates"


def create_db_engine(url: str) -> Engine:
    """Create an engine whose every connection runs the ledger pragmas."""

    engine = create_engine(url, future=True)

    @event.listens_for(engine, "connect")
    def _apply_pragmas(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA synchronous=NORMAL")
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def create_schema(engine: Engine) -> None:
    """Create any missing table. Safe to call on every start."""

    Base.metadata.create_all(engine)


def db_url(path: Path | str) -> str:
    """SQLite URL for a file path (``:memory:`` stays in memory)."""

    if str(path) == ":memory:":
        return "sqlite+pysqlite://"
    return f"sqlite+pysqlite:///{Path(path).as_posix()}"


def journal_mode(engine: Engine) -> str:
    """Report the effective journal mode (``wal`` once WAL is armed)."""

    with engine.connect() as connection:
        return str(connection.exec_driver_sql("PRAGMA journal_mode").scalar_one()).lower()


def foreign_keys(engine: Engine) -> bool:
    with engine.connect() as connection:
        return bool(connection.exec_driver_sql("PRAGMA foreign_keys").scalar_one())
