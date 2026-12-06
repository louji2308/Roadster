"""Templated, descriptive finding text filled only from a payload, plus the token verifier."""

from __future__ import annotations

import re
from collections.abc import Mapping
from functools import lru_cache
from pathlib import Path
from string import Formatter
from typing import Any, cast

import yaml
from contracts.models import Template, Verdict

TEMPLATE_PATH = Path(__file__).resolve().parents[2] / "registry" / "templates" / "findings.yaml"
_TOKEN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._/+\-]*")


class ScribeError(ValueError):
    """Template or payload is malformed."""


class ScribeRejected(ValueError):
    """Rendered text carries a number or identifier that is not in the payload."""

    def __init__(self, tokens: list[str]) -> None:
        super().__init__("text carries tokens outside the payload: " + ", ".join(tokens))
        self.tokens = tokens


def value_tokens(text: str) -> set[str]:
    """Tokens that contain a digit: the only tokens the verifier checks."""
    tokens: set[str] = set()
    for raw in _TOKEN.findall(text):
        token = raw.rstrip("._/+-")
        if any(ch.isdigit() for ch in token):
            tokens.add(token)
    return tokens


def payload_tokens(payload: Mapping[str, str]) -> set[str]:
    allowed: set[str] = set()
    for value in payload.values():
        allowed |= value_tokens(value)
    return allowed


def verify(text: str, payload: Mapping[str, str]) -> list[str]:
    """Return the digit-bearing tokens of ``text`` that the payload does not contain."""
    return sorted(value_tokens(text) - payload_tokens(payload))


@lru_cache(maxsize=1)
def load_templates(path: Path = TEMPLATE_PATH) -> dict[str, Template]:
    raw = cast(dict[str, Any], yaml.safe_load(path.read_text(encoding="utf-8")))
    templates: dict[str, Template] = {}
    for entry in raw["templates"]:
        template = Template.model_validate(entry)
        placeholders = {name for _, name, _, _ in Formatter().parse(template.text) if name}
        if placeholders != set(template.slots):
            raise ScribeError(f"template {template.id}: slots do not match placeholders")
        templates[template.id] = template
    return templates


def render(verdict: Verdict, payload: Mapping[str, str]) -> str:
    template = load_templates().get(verdict.value)
    if template is None:
        raise ScribeError(f"no template for verdict {verdict.value}")
    missing = [slot for slot in template.slots if slot not in payload]
    if missing:
        raise ScribeError(f"payload lacks slots: {', '.join(missing)}")
    text = template.text.format(**{slot: payload[slot] for slot in template.slots})
    offenders = verify(text, payload)
    if offenders:
        raise ScribeRejected(offenders)
    return text
