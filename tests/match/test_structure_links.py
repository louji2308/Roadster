"""P10-07: structure links across documents. Structures are built in code."""

from __future__ import annotations

from decimal import Decimal

from roadster.match.structure_links import (
    CHAINAGE_CONFLICT,
    LINKED,
    TYPE_CONFLICT,
    UNLINKED,
    Structure,
    link_structures,
)


def _s(doc: str, key: str, chainage: str | None, kind: str | None) -> Structure:
    return Structure(doc, key, Decimal(chainage) if chainage else None, kind)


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
    assert all(link.status == UNLINKED for link in links)
