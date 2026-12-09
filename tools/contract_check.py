"""Validate the frozen C1-C5 contracts without touching any document content.

Checks performed:
1. every JSON Schema in ``contracts/schemas`` is a valid Draft 2020-12 schema;
2. every ``$ref`` in ``contracts/openapi.yaml`` resolves (local pointer or relative file);
3. the synthetic findings fixture validates against its schema and covers all verdicts;
4. enum values in the JSON Schema agree with the Pydantic models;
5. ``policy/severity.yaml`` and ``registry/precedence.yaml`` parse and agree with the contract.

Exit code 0 means "contracts agree"; any mismatch exits 1 with one line per problem.
"""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parent.parent
SCHEMA_DIR = ROOT / "contracts" / "schemas"
FIXTURE_DIR = ROOT / "contracts" / "fixtures"
OPENAPI = ROOT / "contracts" / "openapi.yaml"


class ContractError(Exception):
    """A single contract violation."""


def load_json(path: Path) -> Any:
    # Fixtures are UTF-8 with BOM on Windows; accept both.
    return json.loads(path.read_text(encoding="utf-8-sig"))


def load_yaml(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def iter_refs(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        for key, value in node.items():
            if key == "$ref" and isinstance(value, str):
                yield value
            else:
                yield from iter_refs(value)
    elif isinstance(node, list):
        for item in node:
            yield from iter_refs(item)


def _resolve_pointer(document: Any, pointer: str) -> Any:
    if pointer in ("", "/"):
        return document
    current = document
    for raw in pointer.lstrip("/").split("/"):
        token = raw.replace("~1", "/").replace("~0", "~")
        current = current[int(token)] if isinstance(current, list) else current[token]
    return current


def check_schemas() -> list[ContractError]:
    errors: list[ContractError] = []
    for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        try:
            Draft202012Validator.check_schema(load_json(path))
        except Exception as exc:
            errors.append(ContractError(f"{path.name}: invalid schema: {exc}"))
    return errors


def check_openapi_refs() -> list[ContractError]:
    errors: list[ContractError] = []
    spec = load_yaml(OPENAPI)
    for ref in sorted(set(iter_refs(spec))):
        if ref.startswith("#"):
            try:
                _resolve_pointer(spec, ref[1:])
            except (KeyError, IndexError, ValueError):
                errors.append(ContractError(f"openapi.yaml: unresolved local ref {ref}"))
        elif ref.startswith("./"):
            file_part, _, pointer = ref.partition("#")
            target = (OPENAPI.parent / file_part).resolve()
            if not target.is_file():
                errors.append(ContractError(f"openapi.yaml: missing ref file {file_part}"))
                continue
            try:
                _resolve_pointer(load_json(target), pointer)
            except (KeyError, IndexError, ValueError):
                errors.append(ContractError(f"openapi.yaml: unresolved ref {ref}"))
        else:
            errors.append(ContractError(f"openapi.yaml: unsupported ref form {ref}"))
    return errors


def build_registry() -> Registry:
    resources = []
    for path in sorted(SCHEMA_DIR.glob("*.schema.json")):
        schema = load_json(path)
        resources.append((schema["$id"], Resource.from_contents(schema)))
    return Registry().with_resources(resources)


def check_fixtures() -> list[ContractError]:
    errors: list[ContractError] = []
    registry = build_registry()
    fixture_schema = load_json(SCHEMA_DIR / "findings-fixture.schema.json")
    fixture = load_json(FIXTURE_DIR / "findings.synthetic.json")
    validator = Draft202012Validator(fixture_schema, registry=registry)
    for problem in sorted(validator.iter_errors(fixture), key=lambda e: list(e.absolute_path)):
        location = "/".join(str(p) for p in problem.absolute_path) or "<root>"
        errors.append(ContractError(f"findings.synthetic.json at {location}: {problem.message}"))

    verdicts = {item.get("verdict") for item in fixture.get("findings", [])}
    expected = {
        "CONFLICT",
        "NON_COMPLIANT",
        "LEGITIMATE_DIFFERENCE",
        "INCONCLUSIVE",
        "AUTHORITY_CONFLICT",
        "VERIFIED",
    }
    missing = expected - verdicts
    if missing:
        errors.append(ContractError(f"findings fixture missing verdicts: {sorted(missing)}"))

    meta = load_json(FIXTURE_DIR / "meta.synthetic.json")
    for key in ("contract_version", "mode"):
        if key not in meta:
            errors.append(ContractError(f"meta.synthetic.json missing {key}"))
    if meta.get("mode") != "SYNTHETIC":
        errors.append(ContractError("meta.synthetic.json mode must be SYNTHETIC"))

    version = (ROOT / "contracts" / "VERSION").read_text(encoding="utf-8").strip()
    for name in ("findings.synthetic.json", "meta.synthetic.json"):
        got = load_json(FIXTURE_DIR / name).get("contract_version")
        if got != version:
            errors.append(ContractError(f"{name} contract_version {got!r} != VERSION {version!r}"))
    return errors


def check_enum_parity() -> list[ContractError]:
    errors: list[ContractError] = []
    core = load_json(SCHEMA_DIR / "core.schema.json")["$defs"]

    from contracts import models  # local import: only needed for parity

    pairs = {
        "Verdict": models.Verdict,
        "Severity": models.Severity,
    }
    for name, enum_cls in pairs.items():
        schema_values = set(core[name]["enum"])
        model_values = {member.value for member in enum_cls}
        if schema_values != model_values:
            errors.append(
                ContractError(
                    f"enum {name} differs: schema={sorted(schema_values)} "
                    f"models={sorted(model_values)}"
                )
            )

    doc_type_values = set(core["Document"]["properties"]["type"]["enum"])
    if doc_type_values != {member.value for member in models.DocType}:
        errors.append(ContractError("enum DocType differs between schema and models"))
    request_schema = load_yaml(OPENAPI)["components"]["schemas"]["DocumentTypeRequest"]
    request_values = set(request_schema["properties"]["type"]["enum"])
    if request_values != {member.value for member in models.DocType}:
        errors.append(ContractError("enum DocType differs between openapi and models"))
    basis_values = set(core["Asset"]["properties"]["basis"]["enum"])
    if basis_values != {member.value for member in models.Basis}:
        errors.append(ContractError("enum Basis differs between schema and models"))
    empty_values = {v for v in core["Claim"]["properties"]["empty_state"]["enum"] if v}
    if empty_values != {member.value for member in models.EmptyState}:
        errors.append(ContractError("enum EmptyState differs between schema and models"))
    return errors


def check_configs() -> list[ContractError]:
    errors: list[ContractError] = []
    severity = load_yaml(ROOT / "policy" / "severity.yaml")
    if severity.get("severity_order") != ["CRITICAL", "MAJOR", "MINOR", "ADVISORY"]:
        errors.append(ContractError("policy/severity.yaml severity_order does not match C1"))
    if severity.get("default_max_without_provenance") != "MINOR":
        errors.append(
            ContractError("policy/severity.yaml must cap unprovenanced findings at MINOR")
        )
    precedence = load_yaml(ROOT / "registry" / "precedence.yaml")
    for key in ("agreement_order", "issue_schedule_map", "arithmetic", "ambiguity"):
        if key not in precedence:
            errors.append(ContractError(f"registry/precedence.yaml missing {key}"))
    if precedence.get("arithmetic", {}).get("rounding") != "ROUND_HALF_UP":
        errors.append(ContractError("registry/precedence.yaml rounding must be ROUND_HALF_UP"))
    return errors


CHECKS = {
    "schemas": check_schemas,
    "openapi-refs": check_openapi_refs,
    "fixtures": check_fixtures,
    "enum-parity": check_enum_parity,
    "configs": check_configs,
}


def run_checks() -> dict[str, list[str]]:
    """Return {check name: list of problem strings}; empty list means pass."""
    results: dict[str, list[str]] = {}
    for name, check in CHECKS.items():
        try:
            results[name] = [str(err) for err in check()]
        except Exception as exc:
            results[name] = [f"{type(exc).__name__}: {exc}"]
    return results


def main() -> int:
    results = run_checks()
    failures = 0
    for name, problems in results.items():
        if problems:
            failures += len(problems)
            print(f"FAIL {name}")
            for problem in problems:
                print(f"     {problem}")
        else:
            print(f"ok   {name}")
    if failures:
        print(f"\n{failures} contract problem(s)")
        return 1
    print("\ncontracts agree")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
