"""Map free-text citations to registry IDs. Retrieval proposes; the registry disposes."""

from __future__ import annotations

import math
import re
from collections import Counter
from collections.abc import Iterable, Mapping

from contracts.models import Provision

from roadster.registry.edition import find_citations

_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokens(text: str) -> list[str]:
    return _TOKEN_RE.findall(text.lower())


class BM25Index:
    """Minimal Okapi BM25 over a small registry; stdlib only."""

    def __init__(self, documents: Mapping[str, str], k1: float = 1.5, b: float = 0.75) -> None:
        self._k1 = k1
        self._b = b
        self._docs = {doc_id: Counter(_tokens(text)) for doc_id, text in documents.items()}
        self._len = {doc_id: sum(tf.values()) for doc_id, tf in self._docs.items()}
        self._avg = (sum(self._len.values()) / len(self._len)) if self._len else 0.0

    def search(self, query: str, limit: int = 3) -> list[tuple[str, float]]:
        n = len(self._docs)
        scores: dict[str, float] = {}
        for term in set(_tokens(query)):
            df = sum(1 for tf in self._docs.values() if term in tf)
            if df == 0:
                continue
            idf = math.log(1 + (n - df + 0.5) / (df + 0.5))
            for doc_id, tf_map in self._docs.items():
                tf = tf_map.get(term, 0)
                if tf == 0:
                    continue
                norm = self._k1 * (1 - self._b + self._b * self._len[doc_id] / (self._avg or 1))
                scores[doc_id] = scores.get(doc_id, 0.0) + idf * tf * (self._k1 + 1) / (tf + norm)
        ranked = sorted(scores.items(), key=lambda item: (-item[1], item[0]))
        return ranked[:limit]


def map_citation(text: str, provisions: Iterable[Provision], limit: int = 3) -> list[Provision]:
    """Return registry provisions a free-text citation refers to, best first.

    Exact edition-key matches come first; BM25 over ID, citation and parameter fills the rest.
    Only provisions already in the registry are returned.
    """
    pool = list(provisions)
    by_id = {p.id: p for p in pool}
    cited_keys = {c.key for c in find_citations(text)}
    exact = [p for p in pool if any(c.key in cited_keys for c in find_citations(p.citation))]
    index = BM25Index({p.id: f"{p.id} {p.citation} {p.parameter}" for p in pool})
    ranked_ids = [doc_id for doc_id, _ in index.search(text, limit=limit)]
    ordered: list[Provision] = []
    for provision in [*exact, *(by_id[i] for i in ranked_ids)]:
        if provision not in ordered:
            ordered.append(provision)
    return ordered[:limit]
