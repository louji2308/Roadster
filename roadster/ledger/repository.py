"""Repository layer over the C1 tables: the only place that talks to SQLite.

Callers hand over C1 models and get C1 models back, so nothing outside this module sees
a row object. Unknown ids return ``None`` and empty tables return ``()``: an empty ledger
is a state the workbench shows, never an exception (AGENTS §2.2, "empty states").
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import TypeVar

from contracts.models import (
    Asset,
    Candidate,
    Claim,
    ContractModel,
    CoverageRecord,
    Document,
    Finding,
    Project,
    Provision,
    Refutation,
    Review,
    ReviewStatus,
    RuleCard,
    Severity,
    Template,
    Verdict,
)
from sqlalchemy import Engine, func, select
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from sqlalchemy.orm import Session, sessionmaker

from roadster.ledger import db

Table = type[db.Base]
CLAIM_BATCH = 500
RowT = TypeVar("RowT", bound=db.PayloadMixin)


def _upsert(session: Session, row_cls: Table, values: dict[str, object]) -> None:
    """Insert or replace one row by primary key (idempotent re-ingest)."""

    statement = sqlite_insert(row_cls).values(**values)
    updates = {name: getattr(statement.excluded, name) for name in values if name != "id"}
    session.execute(statement.on_conflict_do_update(index_elements=["id"], set_=updates))


def _upsert_many(session: Session, row_cls: Table, rows: list[dict[str, object]]) -> None:
    """`_upsert` for many rows in one statement execution. Rows apply in order, so a repeated id
    keeps its last values, as one `_upsert` per row would."""

    if not rows:
        return
    statement = sqlite_insert(row_cls)
    updates = {name: getattr(statement.excluded, name) for name in rows[0] if name != "id"}
    session.execute(statement.on_conflict_do_update(index_elements=["id"], set_=updates), rows)


def _dump(model: ContractModel) -> str:
    return model.model_dump_json()


@dataclass(frozen=True, slots=True)
class LedgerSnapshot:
    """A read-only view of the ledger: empty tuples when nothing has been ingested."""

    project: Project | None = None
    assets: tuple[Asset, ...] = ()
    documents: tuple[Document, ...] = ()
    claims: tuple[Claim, ...] = ()
    findings: tuple[Finding, ...] = ()
    coverage: tuple[CoverageRecord, ...] = ()
    reviews: tuple[Review, ...] = ()
    rule_cards: tuple[RuleCard, ...] = ()
    counts: dict[str, int] = field(default_factory=dict)

    @property
    def is_empty(self) -> bool:
        return not any((self.project, self.assets, self.documents, self.claims, self.findings))

    def finding(self, finding_id: str) -> Finding | None:
        for item in self.findings:
            if item.id == finding_id:
                return item
        return None

    def status_of(self, finding_id: str) -> ReviewStatus | None:
        latest: Review | None = None
        for review in self.reviews:
            if review.finding_id == finding_id:
                latest = review
        return latest.status if latest is not None else None


class Repository:
    """CRUD over the twelve C1 tables, payload-preserving and deterministic."""

    def __init__(self, engine: Engine) -> None:
        self.engine = engine
        self._sessions = sessionmaker(bind=engine, expire_on_commit=False)
        db.create_schema(engine)

    @classmethod
    def open(cls, path: Path | str) -> Repository:
        """Open (or create) a file database; ``:memory:`` for tests."""

        return cls(db.create_db_engine(db.db_url(path)))

    def close(self) -> None:
        self.engine.dispose()

    def __enter__(self) -> Repository:
        return self

    def __exit__(self, *_exc: object) -> None:
        self.close()

    @contextmanager
    def session(self) -> Iterator[Session]:
        with self._sessions() as session:
            yield session
            session.commit()

    # -- schema introspection -------------------------------------------------

    def table_names(self) -> tuple[str, ...]:
        with self.engine.connect() as connection:
            names: list[str] = list(
                connection.exec_driver_sql(
                    "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
                ).scalars()
            )
        return tuple(name for name in names if not name.startswith("sqlite_"))

    def journal_mode(self) -> str:
        return db.journal_mode(self.engine)

    def counts(self) -> dict[str, int]:
        counts: dict[str, int] = {}
        with self.session() as session:
            for name in db.TABLE_NAMES:
                table = db.Base.metadata.tables[name]
                counts[name] = int(session.scalar(select(func.count()).select_from(table)) or 0)
        return counts

    # -- writers --------------------------------------------------------------

    def add_project(self, project: Project) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.ProjectRow,
                {
                    "id": project.id,
                    "payload": _dump(project),
                    "code": project.code,
                    "mode": project.mode.value,
                },
            )

    def add_asset(self, asset: Asset) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.AssetRow,
                {
                    "id": asset.id,
                    "payload": _dump(asset),
                    "asset_type": asset.asset_type,
                    "basis": asset.basis.value,
                    "chainage_m": None if asset.chainage_m is None else str(asset.chainage_m),
                },
            )

    def add_assets(self, assets: Iterable[Asset]) -> int:
        written = 0
        for asset in assets:
            self.add_asset(asset)
            written += 1
        return written

    def add_document(self, document: Document) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.DocumentRow,
                {
                    "id": document.id,
                    "payload": _dump(document),
                    "type": document.type.value,
                    "revision": document.revision,
                },
            )

    def add_claim(self, claim: Claim) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.ClaimRow,
                {
                    "id": claim.id,
                    "payload": _dump(claim),
                    "entity_type": claim.entity_type,
                    "entity_key": claim.entity_key,
                    "attribute": claim.attribute,
                },
            )

    def add_claims(self, claims: Iterable[Claim]) -> int:
        """Insert or replace claims by id: one transaction and batched statements, not one of each per
        claim (a run writes thousands, and each commit waits for the disk)."""
        written = 0
        with self.session() as session:
            batch: list[dict[str, object]] = []
            for claim in claims:
                batch.append(
                    {
                        "id": claim.id,
                        "payload": _dump(claim),
                        "entity_type": claim.entity_type,
                        "entity_key": claim.entity_key,
                        "attribute": claim.attribute,
                    }
                )
                written += 1
                if len(batch) >= CLAIM_BATCH:
                    _upsert_many(session, db.ClaimRow, batch)
                    batch = []
            _upsert_many(session, db.ClaimRow, batch)
        return written

    def add_candidate(self, candidate: Candidate) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.CandidateRow,
                {
                    "id": f"{candidate.rule_id}#{'/'.join(candidate.claim_ids)}",
                    "payload": _dump(candidate),
                    "rule_id": candidate.rule_id,
                    "family": candidate.family,
                },
            )

    def add_finding(self, finding: Finding) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.FindingRow,
                {
                    "id": finding.id,
                    "payload": _dump(finding),
                    "rule_id": finding.rule_id,
                    "family": finding.family,
                    "severity": finding.severity.value,
                    "verdict": finding.verdict.value,
                },
            )
            for position, refutation in enumerate(finding.refutations):
                _upsert(
                    session,
                    db.RefutationRow,
                    {
                        "id": f"{finding.id}#{position:02d}",
                        "payload": _dump(refutation),
                        "finding_id": finding.id,
                        "test": refutation.test.value,
                    },
                )

    def add_review(self, review: Review) -> None:
        sequence = len(self.reviews(finding_id=review.finding_id))
        with self.session() as session:
            _upsert(
                session,
                db.ReviewRow,
                {
                    "id": f"{review.finding_id}#{sequence:03d}",
                    "payload": _dump(review),
                    "finding_id": review.finding_id,
                    "status": review.status.value,
                    "officer": review.officer,
                },
            )

    def add_coverage(self, record: CoverageRecord) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.CoverageRecordRow,
                {"id": record.rule_id, "payload": _dump(record), "rule_id": record.rule_id},
            )

    def add_provision(self, provision: Provision) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.ProvisionRow,
                {
                    "id": provision.id,
                    "payload": _dump(provision),
                    "authority": provision.authority.value,
                    "parameter": provision.parameter,
                },
            )

    def add_rule_card(self, rule_card: RuleCard) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.RuleCardRow,
                {
                    "id": rule_card.id,
                    "payload": _dump(rule_card),
                    "parameter": rule_card.parameter,
                    "status": rule_card.status,
                },
            )

    def add_template(self, template: Template) -> None:
        with self.session() as session:
            _upsert(
                session,
                db.TemplateRow,
                {"id": template.id, "payload": _dump(template)},
            )

    # -- readers --------------------------------------------------------------

    def _payloads(self, row_cls: type[RowT]) -> list[str]:
        """Every payload in a table, ordered by primary key (deterministic)."""

        with self.session() as session:
            rows = session.scalars(select(row_cls).order_by(row_cls.id)).all()
        return [row.payload for row in rows]

    def _payload(self, row_cls: type[RowT], row_id: str) -> str | None:
        with self.session() as session:
            row = session.get(row_cls, row_id)
        if row is None:
            return None
        return row.payload

    def project(self, project_id: str) -> Project | None:
        payload = self._payload(db.ProjectRow, project_id)
        return None if payload is None else Project.model_validate_json(payload)

    def project_by_code(self, code: str) -> Project | None:
        with self.session() as session:
            payload = session.scalars(
                select(db.ProjectRow.payload).where(db.ProjectRow.code == code)
            ).first()
        return None if payload is None else Project.model_validate_json(str(payload))

    def projects(self) -> tuple[Project, ...]:
        return tuple(Project.model_validate_json(item) for item in self._payloads(db.ProjectRow))

    def assets(self) -> tuple[Asset, ...]:
        return tuple(Asset.model_validate_json(item) for item in self._payloads(db.AssetRow))

    def documents(self) -> tuple[Document, ...]:
        return tuple(Document.model_validate_json(item) for item in self._payloads(db.DocumentRow))

    def claims(
        self, *, entity_key: str | None = None, attribute: str | None = None
    ) -> tuple[Claim, ...]:
        with self.session() as session:
            statement = select(db.ClaimRow.payload)
            if entity_key is not None:
                statement = statement.where(db.ClaimRow.entity_key == entity_key)
            if attribute is not None:
                statement = statement.where(db.ClaimRow.attribute == attribute)
            payloads = session.scalars(statement.order_by(db.ClaimRow.id)).all()
        return tuple(Claim.model_validate_json(str(item)) for item in payloads)

    def claim(self, claim_id: str) -> Claim | None:
        payload = self._payload(db.ClaimRow, claim_id)
        return None if payload is None else Claim.model_validate_json(payload)

    def findings(
        self,
        *,
        severity: Severity | None = None,
        verdict: Verdict | None = None,
        status: ReviewStatus | None = None,
    ) -> tuple[Finding, ...]:
        with self.session() as session:
            statement = select(db.FindingRow)
            if severity is not None:
                statement = statement.where(db.FindingRow.severity == severity.value)
            if verdict is not None:
                statement = statement.where(db.FindingRow.verdict == verdict.value)
            rows = session.scalars(statement.order_by(db.FindingRow.id)).all()
        findings = [Finding.model_validate_json(row.payload) for row in rows]
        if status is None:
            return tuple(findings)
        latest = self.latest_reviews()
        return tuple(
            finding
            for finding in findings
            if (latest.get(finding.id) or ReviewStatus.OPEN) is status
        )

    def finding(self, finding_id: str) -> Finding | None:
        payload = self._payload(db.FindingRow, finding_id)
        return None if payload is None else Finding.model_validate_json(payload)

    def refutations(self, finding_id: str) -> tuple[Refutation, ...]:
        with self.session() as session:
            payloads = session.scalars(
                select(db.RefutationRow.payload)
                .where(db.RefutationRow.finding_id == finding_id)
                .order_by(db.RefutationRow.id)
            ).all()
        return tuple(Refutation.model_validate_json(str(item)) for item in payloads)

    def reviews(self, *, finding_id: str | None = None) -> tuple[Review, ...]:
        with self.session() as session:
            statement = select(db.ReviewRow.payload)
            if finding_id is not None:
                statement = statement.where(db.ReviewRow.finding_id == finding_id)
            payloads = session.scalars(statement.order_by(db.ReviewRow.id)).all()
        return tuple(Review.model_validate_json(str(item)) for item in payloads)

    def latest_reviews(self) -> dict[str, ReviewStatus]:
        """Latest review per finding (status vocabulary is append-only)."""

        latest: dict[str, ReviewStatus] = {}
        for review in self.reviews():
            latest[review.finding_id] = review.status
        return latest

    def latest_review(self, finding_id: str) -> Review | None:
        reviews = self.reviews(finding_id=finding_id)
        return reviews[-1] if reviews else None

    def coverage(self) -> tuple[CoverageRecord, ...]:
        return tuple(
            CoverageRecord.model_validate_json(item)
            for item in self._payloads(db.CoverageRecordRow)
        )

    def rule_cards(self) -> tuple[RuleCard, ...]:
        return tuple(RuleCard.model_validate_json(item) for item in self._payloads(db.RuleCardRow))

    def provisions(self) -> tuple[Provision, ...]:
        return tuple(
            Provision.model_validate_json(item) for item in self._payloads(db.ProvisionRow)
        )

    def templates(self) -> tuple[Template, ...]:
        return tuple(Template.model_validate_json(item) for item in self._payloads(db.TemplateRow))

    def candidates(self) -> tuple[Candidate, ...]:
        return tuple(
            Candidate.model_validate_json(item) for item in self._payloads(db.CandidateRow)
        )

    # -- composite reads ------------------------------------------------------

    def snapshot(self, project_id: str | None = None) -> LedgerSnapshot:
        """Everything the workbench needs, or empty tuples on an empty ledger."""

        project = self.project(project_id) if project_id is not None else None
        if project is None and project_id is None:
            projects = self.projects()
            project = projects[0] if projects else None
        return LedgerSnapshot(
            project=project,
            assets=self.assets(),
            documents=self.documents(),
            claims=self.claims(),
            findings=self.findings(),
            coverage=self.coverage(),
            reviews=self.reviews(),
            rule_cards=self.rule_cards(),
            counts=self.counts(),
        )
