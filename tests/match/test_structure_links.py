"""P10-07: structure links across documents. Structures are built in code."""

from __future__ import annotations

from decimal import Decimal

from contracts.models import Basis
from roadster.match.structure_links import (
    AMBIGUOUS,
    CHAINAGE_CONFLICT,
    LINKED,
    TYPE_CONFLICT,
    UNLINKED,
    Structure,
    link_structures,
)


def _s(doc: str, key: str, chainage: str | None, kind: str | None) -> Structure:
    return Structure(doc, key, Decimal(chainage) if chainage else None, kind, Basis.DESIGN)


def test_the_same_code_in_two_documents_links() -> None:
    links = link_structures([_s("A", "BR-02", "12480", "bridge"), _s("B", "BR-02", "12480", "bridge")])
    assert [link.status for link in links] == [LINKED]
    assert links[0].docs == ("A", "B")


def test_the_same_chainage_with_no_code_links_when_types_agree() -> None:
    links = link_structures([_s("A", "X1", "9000", "culvert"), _s("B", "X2", "9000", "culvert")])
    assert [link.status for link in links] == [LINKED]


def test_the_same_chainage_with_different_types_is_a_type_conflict_not_a_link() -> None:
    links = link_structures([_s("A", "X1", "9000", "bridge"), _s("B", "X2", "9000", "culvert")])
    statuses = sorted(link.status for link in links)
    # The pair is reported as a conflict and each structure stays listed as unlinked.
    assert statuses == [TYPE_CONFLICT, UNLINKED, UNLINKED]


def test_a_structure_with_no_partner_is_listed_as_unlinked() -> None:
    links = link_structures([_s("A", "BR-09", "5000", "bridge"), _s("B", "BR-10", "7000", "bridge")])
    statuses = sorted((link.status, link.keys) for link in links)
    assert statuses == [(UNLINKED, ("BR-09",)), (UNLINKED, ("BR-10",))]


def test_a_single_document_links_nothing() -> None:
    links = link_structures([_s("A", "BR-01", "1000", "bridge"), _s("A", "BR-02", "1000", "bridge")])
    assert all(link.status == UNLINKED for link in links)


def test_the_same_code_at_different_chainages_is_not_linked() -> None:
    links = link_structures([_s("A", "BR-02", "12480", "bridge"), _s("B", "BR-02", "30120", "bridge")])
    statuses = sorted(link.status for link in links)
    assert statuses == [CHAINAGE_CONFLICT, UNLINKED, UNLINKED]
    assert not any(link.status == LINKED for link in links)


def test_the_same_chainage_with_no_type_on_one_side_is_not_linked() -> None:
    links = link_structures([_s("A", "X1", "9000", None), _s("B", "X2", "9000", "culvert")])
    assert [link.status for link in links] == [AMBIGUOUS, UNLINKED, UNLINKED]


def test_a_bridge_in_a_schedule_and_in_a_report_match_on_chainage_and_type() -> None:
    links = link_structures(
        [_s("schedule", "S-4", "15250", "bridge"), _s("report", "R-9", "15250", "bridge")]
    )
    assert [link.status for link in links] == [LINKED]
    assert links[0].chainage_m == Decimal("15250")
    assert links[0].docs == ("report", "schedule")


def test_the_same_bridge_in_two_revisions_is_a_revision_link_not_an_agreement() -> None:
    from roadster.match.structure_links import REVISION

    structures = [_s("v1", "BR-02", "12480", "bridge"), _s("v2", "BR-02", "12480", "bridge")]
    links = link_structures(structures, {"v1": "lin-a", "v2": "lin-a"})
    assert [link.status for link in links] == [REVISION]
    assert "revisions of one document" in links[0].reason
    # Without a series the same two documents are an ordinary cross-document link.
    assert [link.status for link in link_structures(structures)] == [LINKED]


def test_documents_in_different_series_stay_an_ordinary_link() -> None:
    structures = [_s("a", "BR-02", "12480", "bridge"), _s("b", "BR-02", "12480", "bridge")]
    links = link_structures(structures, {"a": "lin-a", "b": "lin-b"})
    assert [link.status for link in links] == [LINKED]


def test_a_revision_link_is_rekeyed_for_the_engines_like_any_chainage_link() -> None:
    from roadster.match.structure_links import REVISION, Link, rekey_for_engines

    from tests.known_answers.builders import claim

    first = claim("a1", "span_m", number="20", doc="v1", entity="X1")
    second = claim("b1", "span_m", number="22", doc="v2", entity="X2")
    link = Link(
        REVISION,
        ("X1", "X2"),
        ("v1", "v2"),
        Decimal("9000"),
        "same structure in revisions of one document",
        (("v1", "X1"), ("v2", "X2")),
    )
    rekeyed = rekey_for_engines([first, second], [link])
    assert {item.entity_key for item in rekeyed} == {"Km 9+000"}
    # The stored claims are not changed.
    assert (first.entity_key, second.entity_key) == ("X1", "X2")
