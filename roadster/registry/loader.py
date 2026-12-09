"""Load and validate the provision registry, rule cards and rule bindings (C4 records)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import yaml
from contracts.models import Provenance, Provision, RuleCard
from pydantic import BaseModel, ConfigDict, Field, ValidationError

REPO_ROOT = Path(__file__).resolve().parents[2]
REGISTRY_DIR = REPO_ROOT / "registry"
PROVISIONS_DIR = REGISTRY_DIR / "provisions"
RULECARDS_DIR = REGISTRY_DIR / "rulecards"
BINDINGS_PATH = Path(__file__).resolve().parent / "bindings.yaml"


class RegistryError(ValueError):
    """A registry record or binding failed validation."""


class Binding(BaseModel):
    """Links a rule card to the claim attribute it checks; data, not code."""

    model_config = ConfigDict(extra="forbid")

    rule_id: str = Field(min_length=1)
    claim_attribute: str = Field(min_length=1)
    direction: Literal["MIN", "MAX"]
    scope: dict[str, str | int | bool | None] = Field(default_factory=dict)


@dataclass(frozen=True)
class LoadedRegistry:
    provisions: tuple[Provision, ...]
    cards: tuple[RuleCard, ...]
    bindings: dict[str, Binding]


def _read_record(path: Path) -> dict[str, Any]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict):
        raise RegistryError(f"{path.name}: expected one mapping per file")
    return data


def _load_each[M: BaseModel](directory: Path, model: type[M]) -> tuple[M, ...]:
    records: list[M] = []
    for path in sorted(directory.glob("*.yaml")):
        try:
            records.append(model.model_validate(_read_record(path)))
        except (ValidationError, yaml.YAMLError) as exc:
            raise RegistryError(f"{path.name}: {exc}") from exc
    return tuple(records)


def _reject_duplicates(ids: list[str], kind: str) -> None:
    seen: set[str] = set()
    for record_id in ids:
        if record_id in seen:
            raise RegistryError(f"duplicate {kind} id {record_id}")
        seen.add(record_id)


def load_provisions(directory: Path = PROVISIONS_DIR) -> tuple[Provision, ...]:
    records = _load_each(directory, Provision)
    _reject_duplicates([p.id for p in records], "provision")
    return records


def load_rule_cards(directory: Path = RULECARDS_DIR) -> tuple[RuleCard, ...]:
    records = _load_each(directory, RuleCard)
    _reject_duplicates([c.id for c in records], "rule card")
    return records


def bind_sources(
    cards: tuple[RuleCard, ...], provisions: tuple[Provision, ...]
) -> tuple[RuleCard, ...]:
    """Copy each card with the source of its first bound provision, in provision_ids order."""
    by_id = {p.id: p for p in provisions}
    bound: list[RuleCard] = []
    for card in cards:
        provision = next((by_id[pid] for pid in card.provision_ids if pid in by_id), None)
        if provision is None:
            bound.append(card)
            continue
        bound.append(
            card.model_copy(
                update={
                    "source_url": provision.source_url,
                    "citation": provision.citation,
                    "retrieved_on": provision.retrieved_on,
                }
            )
        )
    return tuple(bound)


def load_bindings(path: Path = BINDINGS_PATH) -> dict[str, Binding]:
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, dict) or not isinstance(data.get("bindings"), list):
        raise RegistryError(f"{path.name}: expected a 'bindings' list")
    bindings: dict[str, Binding] = {}
    for item in data["bindings"]:
        try:
            binding = Binding.model_validate(item)
        except ValidationError as exc:
            raise RegistryError(f"{path.name}: {exc}") from exc
        if binding.rule_id in bindings:
            raise RegistryError(f"duplicate binding for {binding.rule_id}")
        bindings[binding.rule_id] = binding
    return bindings


def registry_problems(
    provisions: tuple[Provision, ...],
    cards: tuple[RuleCard, ...],
    bindings: dict[str, Binding],
) -> list[str]:
    """Return every problem found; an empty list means the registry is usable."""
    problems: list[str] = []
    by_id = {p.id: p for p in provisions}
    for provision in provisions:
        if provision.source_url is None:
            problems.append(f"{provision.id}: no source_url")
        if provision.page is None and provision.provenance is not Provenance.C:
            problems.append(f"{provision.id}: page is required above provenance C")
        if not provision.citation.strip():
            problems.append(f"{provision.id}: empty citation")
    for card in cards:
        if card.status == "DISABLED":
            continue
        if card.id not in bindings:
            problems.append(f"{card.id}: no binding in roadster/registry/bindings.yaml")
        for provision_id in card.provision_ids:
            found = by_id.get(provision_id)
            if found is None:
                problems.append(f"{card.id}: unknown provision {provision_id}")
            elif card.status == "ACTIVE" and found.provenance is Provenance.C:
                problems.append(f"{card.id}: ACTIVE needs provenance A or B, {provision_id} is C")
    return problems


def load_registry(
    provisions_dir: Path = PROVISIONS_DIR,
    rulecards_dir: Path = RULECARDS_DIR,
    bindings_path: Path = BINDINGS_PATH,
) -> LoadedRegistry:
    provisions = load_provisions(provisions_dir)
    cards = load_rule_cards(rulecards_dir)
    bindings = load_bindings(bindings_path)
    problems = registry_problems(provisions, cards, bindings)
    if problems:
        raise RegistryError("; ".join(problems))
    return LoadedRegistry(provisions=provisions, cards=cards, bindings=bindings)
