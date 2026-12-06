from __future__ import annotations

import pytest
from roadster.registry.edition import edition_conflicts, find_citations
from roadster.registry.retrieval import BM25Index, map_citation

from tests.registry._fixtures import provision


@pytest.mark.parametrize(
    ("text", "key", "year"),
    [
        ("as per IRC:SP:73-2018", "IRC:SP:73", 2018),
        ("IRC:73-2023 applies", "IRC:73", 2023),
        ("irc sp 73 2018", "IRC:SP:73", 2018),
        ("MoRTH:112/2011 clause", "MORTH:112", 2011),
    ],
)
def test_find_citations_extracts_key_and_year(text: str, key: str, year: int) -> None:
    citations = find_citations(text)
    assert len(citations) == 1
    assert citations[0].key == key and citations[0].year == year


def test_find_citations_ignores_plain_text() -> None:
    assert find_citations("shoulder width 1.50 m as per drawing 12") == ()


def test_same_code_cited_with_two_editions_is_a_conflict() -> None:
    cites = find_citations("IRC:SP:73-2018 and also IRC:SP:73-2015")
    conflicts = edition_conflicts(cites)
    assert len(conflicts) == 1
    assert conflicts[0].key == "IRC:SP:73" and conflicts[0].years == (2015, 2018)


def test_citation_disagreeing_with_applicable_edition_is_flagged() -> None:
    cites = find_citations("as per IRC:SP:73-2015")
    conflicts = edition_conflicts(cites, {"IRC:SP:73": 2018})
    assert len(conflicts) == 1 and conflicts[0].applicable_year == 2018


def test_citation_matching_applicable_edition_is_clean() -> None:
    cites = find_citations("as per IRC:SP:73-2018")
    assert edition_conflicts(cites, {"IRC:SP:73": 2018}) == ()


def test_bm25_ranks_matching_document_first() -> None:
    index = BM25Index({"A": "shoulder width paved open country", "B": "gradient limit terrain"})
    ranked = index.search("paved shoulder", limit=2)
    assert ranked[0][0] == "A"


def test_bm25_empty_query_returns_nothing() -> None:
    assert BM25Index({"A": "shoulder"}).search("") == []


def test_map_citation_prefers_exact_edition_key_and_stays_in_registry() -> None:
    p2018 = provision("PROV-2018", citation="IRC:SP:73-2018 paved shoulder", threshold="2.5")
    p2015 = provision("PROV-2015", citation="MoRTH letter 2015 shoulder", threshold="1.5")
    mapped = map_citation("as per IRC:SP:73-2018", [p2015, p2018])
    assert mapped[0].id == "PROV-2018"
    assert {p.id for p in mapped} <= {"PROV-2015", "PROV-2018"}


def test_map_citation_unknown_text_maps_to_nothing_in_registry() -> None:
    assert map_citation("zzz qqq", [provision("PROV-X", citation="IRC:SP:73-2018")]) == []
