"""The content-addressed page store: keys, atomic writes, and document facts."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from roadster.pagemap.store import PAGE_ARTIFACT_VERSION, PageStore, PageStoreError


def test_same_key_always_maps_to_the_same_artifact(tmp_path: Path) -> None:
    first = PageStore(tmp_path / "a")
    second = PageStore(tmp_path / "a")

    assert first.path_for("f" * 64, 3, "pdfplumber", "1") == second.path_for(
        "f" * 64, 3, "pdfplumber", "1"
    )


def test_a_different_page_is_a_different_artifact(tmp_path: Path) -> None:
    store = PageStore(tmp_path)

    assert store.path_for("f" * 64, 3, "pdfplumber", "1") != store.path_for(
        "f" * 64, 4, "pdfplumber", "1"
    )


def test_a_different_extractor_version_is_a_different_artifact(tmp_path: Path) -> None:
    store = PageStore(tmp_path)

    assert store.path_for("f" * 64, 3, "pdfplumber", "1") != store.path_for(
        "f" * 64, 3, "pdfplumber", "2"
    )


def test_put_then_get_returns_the_artifact(tmp_path: Path) -> None:
    store = PageStore(tmp_path)

    store.put("f" * 64, 2, "pdfplumber", PAGE_ARTIFACT_VERSION, {"number": 2, "kind": "text"})
    artifact = store.get("f" * 64, 2, "pdfplumber", PAGE_ARTIFACT_VERSION)

    assert artifact is not None
    assert artifact["page"] == {"kind": "text", "number": 2}
    assert artifact["key"] == store.key("f" * 64, 2, "pdfplumber", PAGE_ARTIFACT_VERSION)


def test_a_missing_page_is_not_reported_present(tmp_path: Path) -> None:
    store = PageStore(tmp_path)

    assert store.get("f" * 64, 9, "pdfplumber", PAGE_ARTIFACT_VERSION) is None
    assert store.missing("f" * 64, [1, 2, 3], "pdfplumber", PAGE_ARTIFACT_VERSION) == [1, 2, 3]


def test_missing_lists_only_absent_pages(tmp_path: Path) -> None:
    store = PageStore(tmp_path)
    store.put("f" * 64, 2, "pdfplumber", PAGE_ARTIFACT_VERSION, {"number": 2})

    assert store.missing("f" * 64, [1, 2, 3], "pdfplumber", PAGE_ARTIFACT_VERSION) == [1, 3]


def test_a_corrupt_artifact_is_a_miss_not_a_crash(tmp_path: Path) -> None:
    store = PageStore(tmp_path)
    path = store.put("f" * 64, 1, "pdfplumber", PAGE_ARTIFACT_VERSION, {"number": 1})
    path.write_text("{not json", encoding="utf-8")

    assert store.get("f" * 64, 1, "pdfplumber", PAGE_ARTIFACT_VERSION) is None


def test_an_artifact_under_the_wrong_key_is_a_miss(tmp_path: Path) -> None:
    store = PageStore(tmp_path)
    path = store.put("f" * 64, 1, "pdfplumber", PAGE_ARTIFACT_VERSION, {"number": 1})
    path.write_text(json.dumps({"key": "someone-else", "page": {}}), encoding="utf-8")

    assert store.get("f" * 64, 1, "pdfplumber", PAGE_ARTIFACT_VERSION) is None


def test_page_count_is_remembered_per_document(tmp_path: Path) -> None:
    store = PageStore(tmp_path)

    assert store.page_count("f" * 64, "pdfplumber") is None
    store.set_page_count("f" * 64, "pdfplumber", 12)
    assert store.page_count("f" * 64, "pdfplumber") == 12


def test_a_page_number_below_one_is_refused(tmp_path: Path) -> None:
    store = PageStore(tmp_path)

    with pytest.raises(PageStoreError):
        store.key("f" * 64, 0, "pdfplumber", "1")


def test_an_artifact_needs_a_file_hash(tmp_path: Path) -> None:
    with pytest.raises(PageStoreError):
        PageStore(tmp_path).key("", 1, "pdfplumber", "1")


def test_stats_counts_artifacts_and_documents(tmp_path: Path) -> None:
    store = PageStore(tmp_path)
    store.put("f" * 64, 1, "pdfplumber", PAGE_ARTIFACT_VERSION, {"number": 1})
    store.put("f" * 64, 2, "pdfplumber", PAGE_ARTIFACT_VERSION, {"number": 2})
    store.set_page_count("f" * 64, "pdfplumber", 2)

    assert store.stats() == {"artifacts": 2, "documents": 1}
