"""P10-07: documents that are revisions of one document, judged from names built in code."""

from __future__ import annotations

from roadster.match.lineage import lineage_groups, revision_marker


def _items(*rows: tuple[str, str, str]) -> list[tuple[str, str, str]]:
    return list(rows)


def test_the_marker_is_removed_from_the_family_name() -> None:
    assert revision_marker("Schedule B rev 2.pdf") == ("schedule b", "2")
    assert revision_marker("Schedule_B_v3.pdf") == ("schedule b", "3")
    assert revision_marker("Schedule B - Revision A.pdf") == ("schedule b", "a")
    assert revision_marker("Schedule B.pdf") == ("schedule b", None)


def test_a_base_and_its_revision_share_a_series() -> None:
    result = lineage_groups(
        _items(
            ("d1", "Schedule B.pdf", "SCHEDULE_B"),
            ("d2", "Schedule B rev 1.pdf", "SCHEDULE_B"),
        )
    )
    assert result["d1"] == result["d2"]


def test_two_revisions_without_a_base_share_a_series() -> None:
    result = lineage_groups(
        _items(
            ("d1", "Schedule B r1.pdf", "SCHEDULE_B"),
            ("d2", "Schedule B r2.pdf", "SCHEDULE_B"),
        )
    )
    assert result["d1"] == result["d2"]


def test_names_alike_without_a_marker_are_not_a_series() -> None:
    result = lineage_groups(
        _items(
            ("d1", "Schedule B.pdf", "SCHEDULE_B"),
            ("d2", "Schedule B (1).pdf", "SCHEDULE_B"),
        )
    )
    assert result == {}


def test_a_shared_marker_or_a_different_type_or_other_is_not_a_series() -> None:
    assert lineage_groups(
        _items(("d1", "Report rev 2.pdf", "REPORT"), ("d2", "Report rev 2 copy.pdf", "REPORT"))
    ) == {}
    assert lineage_groups(
        _items(("d1", "Notes.pdf", "SCHEDULE_B"), ("d2", "Notes rev 1.pdf", "REPORT"))
    ) == {}
    assert lineage_groups(
        _items(("d1", "Notes.pdf", "OTHER"), ("d2", "Notes rev 1.pdf", "OTHER"))
    ) == {}
    # A single file with a marker has nothing to be a revision of.
    assert lineage_groups(_items(("d1", "Schedule B rev 2.pdf", "SCHEDULE_B"))) == {}


def test_the_staged_manifest_names_the_series_and_omits_it_when_there_is_none(tmp_path) -> None:  # type: ignore[no-untyped-def]
    import json
    from datetime import date

    from contracts.models import Mode, Project
    from roadster.workspace.packages import InventoryItem
    from roadster.workspace.run import _stage

    def item(name: str, doc_id: str, doc_type: str) -> InventoryItem:
        return InventoryItem(
            path=name,
            size=1,
            sha256="0" * 64,
            extension=".pdf",
            status="READABLE",
            reason=None,
            doc_id=doc_id,
            document_type=doc_type,
            revision="unknown",
            page_count=1,
        )

    package = tmp_path / "package"
    package.mkdir()
    for name in ("Schedule B.pdf", "Schedule B rev 1.pdf", "Report.pdf"):
        (package / name).write_bytes(b"%PDF-1.4")
    project = Project(id="p", code="P", mode=Mode.REAL, bid_date=date(2026, 12, 13))
    readable = [
        item("Schedule B.pdf", "d1", "SCHEDULE_B"),
        item("Schedule B rev 1.pdf", "d2", "SCHEDULE_B"),
        item("Report.pdf", "d3", "REPORT"),
    ]
    _stage(package, readable, tmp_path / "stage", project, Mode.REAL)
    manifest = json.loads((tmp_path / "stage" / "manifest.json").read_text(encoding="utf-8"))
    assert set(manifest["lineage"]) == {"d1", "d2"}
    assert manifest["lineage"]["d1"] == manifest["lineage"]["d2"]

    _stage(package, readable[2:], tmp_path / "stage2", project, Mode.REAL)
    plain = json.loads((tmp_path / "stage2" / "manifest.json").read_text(encoding="utf-8"))
    assert "lineage" not in plain
