"""Workspace package storage: stage a checked zip or folder, inventory it, install it atomically.

A workspace keeps ``package/`` (the files), ``package-manifest.json`` (what was found and what is
readable) and ``run/`` (the last run output). Installing a package clears the run, so a result is
never shown for files that have since been replaced.
"""

from __future__ import annotations

import os
import re
import shutil
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace
from pathlib import Path, PurePosixPath
from typing import Any

from contracts.models import DocType, Mode, PackageFile, PackageManifest
from roadster.extract.isolation import count_pages_isolated
from roadster.extract.pages import EXTRACTOR
from roadster.extract.pdf import count_pages
from roadster.ingest.inventory import file_sha256, file_sha256_many
from roadster.pagemap.store import PageStore
from roadster.pipeline.cache import read_json, write_json
from roadster.workspace.classify import PACKAGE_MANIFEST, READABLE, classify, document_type
from roadster.workspace.content_type import suggest_type
from roadster.workspace.errors import WorkspaceError
from roadster.workspace.limits import PackageLimits
from roadster.workspace.safety import copy_folder, extract_zip

PACKAGE_DIR = "package"
PACKAGE_MANIFEST_FILE = "package-manifest.json"
PACKAGE_TYPES_FILE = "package-types.json"
RUN_DIR = "run"
CROP_DIR = "crops"
STAGING_DIR = ".package-staging"
PAGE_STORE_DIR = ".page-store"
# A PDF at least this large is counted in a child process so several count side by side; a smaller one
# is counted here, where a child's start-up would cost more than the count.
_COUNT_IN_CHILD_BYTES = 2 * 1024 * 1024
_MODES = {member.value for member in Mode}
_DOC_TYPES = {member.value for member in DocType}


@dataclass(frozen=True)
class InventoryItem:
    path: str
    size: int
    sha256: str
    extension: str
    status: str
    reason: str | None
    doc_id: str | None
    document_type: str | None
    revision: str
    page_count: int | None
    type_reason: str | None = None


def sha256_of(path: Path) -> str:
    return file_sha256(path)


def package_manifest_of(package_dir: Path) -> dict[str, Any] | None:
    """The package's own manifest.json, if the uploader included one. Untrusted (PLAN D-51)."""
    path = package_dir / "manifest.json"
    if not path.is_file():
        return None
    try:
        payload = read_json(path)
    except (OSError, ValueError):
        return None
    return payload if isinstance(payload, dict) else None


def package_mode(package_dir: Path) -> Mode:
    """Every upload is REAL. A manifest inside the package cannot change the mode (PLAN P-13)."""
    del package_dir
    return Mode.REAL


def _doc_id(relative: str, digest: str) -> str:
    stem = re.sub(r"[^a-z0-9]+", "-", PurePosixPath(relative).stem.lower()).strip("-")
    return f"{stem[:32] or 'doc'}-{digest[:6]}"


def inventory(package_dir: Path) -> list[InventoryItem]:
    """Every file in the package, in path order, with its readability and document identity.

    The package's own `manifest.json` is untrusted input (PLAN D-51, closing D-08): it cannot set the
    document id, type, revision or page count. Identity comes from the bytes (hash), the type from the
    filename as a suggestion that the officer confirms, and the page count from the PDF itself. The
    declared values are not read here at all, so they cannot leak in through a gap.
    """
    items: list[InventoryItem] = []
    files = [path for path in package_dir.rglob("*") if path.is_file()]
    ordered = sorted(files, key=lambda item: item.relative_to(package_dir).as_posix())
    classes = {path: classify(path.relative_to(package_dir).as_posix()) for path in ordered}
    # Files are hashed concurrently and large PDFs are counted side by side; the items are then
    # built in path order from those results, so the inventory is the same as a one-by-one pass.
    digests = dict(zip(ordered, file_sha256_many(ordered), strict=True))
    counts = _pdf_page_counts(
        [path for path in ordered if classes[path][0] == READABLE and path.suffix.lower() == ".pdf"]
    )
    for path in ordered:
        relative = path.relative_to(package_dir).as_posix()
        status, reason = classes[path]
        digest = digests[path]
        doc_id: str | None = None
        doc_type: str | None = None
        revision = "unknown"
        pages = counts.get(path)
        if status != PACKAGE_MANIFEST:
            doc_id = _doc_id(relative, digest)
        type_reason: str | None = None
        if status == READABLE:
            guessed = document_type(relative)
            if guessed is DocType.OTHER and path.suffix.lower() == ".pdf":
                # The name gave no type: read page 1 only. A single title phrase types it as a
                # machine-inferred suggestion the officer still confirms; otherwise it stays OTHER.
                suggestion = suggest_type(path)
                guessed = suggestion.suggested or DocType.OTHER
                type_reason = suggestion.reason
            doc_type = guessed.value
        items.append(
            InventoryItem(
                path=relative,
                size=path.stat().st_size,
                sha256=digest,
                extension=PurePosixPath(relative).suffix.lower(),
                status=status,
                reason=reason,
                doc_id=doc_id,
                document_type=doc_type,
                revision=revision,
                page_count=pages,
                type_reason=type_reason,
            )
        )
    return items


def _pdf_pages(path: Path) -> int | None:
    """Page count from the PDF structure (no rendering, no OCR); None when the file cannot be opened."""
    return count_pages(path)


def _pdf_page_counts(paths: list[Path]) -> dict[Path, int | None]:
    """Page count of each PDF. Large files are counted in child processes, several at once."""
    counts: dict[Path, int | None] = {}
    large = [path for path in paths if path.stat().st_size >= _COUNT_IN_CHILD_BYTES]
    big = set(large)
    small = [path for path in paths if path not in big]
    workers = max(1, min(len(large), os.cpu_count() or 1, 8))
    with ThreadPoolExecutor(max_workers=workers) as pool:
        futures = {path: pool.submit(count_pages_isolated, path) for path in large}
        for path in small:
            counts[path] = _pdf_pages(path)
        for path, future in futures.items():
            counts[path] = future.result()
    return counts


def remember_page_counts(workspace: Path, items: list[InventoryItem]) -> None:
    """Hand each PDF's page count to the page store, so the run does not count the pages again."""
    store = PageStore(workspace / PAGE_STORE_DIR)
    for item in items:
        if item.page_count and item.extension == ".pdf" and item.status == READABLE:
            store.set_page_count(item.sha256, EXTRACTOR, item.page_count)


def package_manifest(
    project_id: str, mode: Mode, source: str, items: list[InventoryItem]
) -> PackageManifest:
    files = [
        PackageFile(
            path=item.path,
            size=item.size,
            sha256=item.sha256,
            extension=item.extension,
            document_type=DocType(item.document_type) if item.document_type else None,
            status=item.status,  # type: ignore[arg-type]
            reason=item.reason,
            page_count=item.page_count,
            type_reason=item.type_reason,
        )
        for item in items
    ]
    return PackageManifest(
        project_id=project_id,
        mode=mode,
        source=source,  # type: ignore[arg-type]
        files=files,
        readable=sum(1 for item in items if item.status == READABLE),
        not_read=sum(1 for item in items if item.status not in (READABLE, PACKAGE_MANIFEST)),
    )


def read_package_manifest(workspace: Path) -> PackageManifest | None:
    path = workspace / PACKAGE_MANIFEST_FILE
    if not path.is_file():
        return None
    try:
        return PackageManifest.model_validate(read_json(path))
    except (OSError, ValueError):
        return None


def read_package_state(workspace: Path) -> PackageManifest | None:
    """The stored package with the officer's confirmed types applied: the types the next run uses."""
    manifest = read_package_manifest(workspace)
    if manifest is None:
        return None
    confirmed = read_confirmed_types(workspace)
    files = [
        item.model_copy(
            update={
                "document_type": confirmed[item.path],
                "type_confirmed": True,
                "type_reason": None,
            }
        )
        if item.status == READABLE and item.path in confirmed
        else item.model_copy(update={"type_confirmed": False})
        for item in manifest.files
    ]
    return manifest.model_copy(update={"files": files})


def read_confirmed_types(workspace: Path) -> dict[str, DocType]:
    """The document types the officer confirmed at intake, by package path."""
    path = workspace / PACKAGE_TYPES_FILE
    if not path.is_file():
        return {}
    try:
        payload = read_json(path)
    except (OSError, ValueError):
        return {}
    if not isinstance(payload, dict):
        return {}
    return {
        str(relative): DocType(value)
        for relative, value in payload.items()
        if isinstance(value, str) and value in _DOC_TYPES
    }


def apply_confirmed_types(
    items: list[InventoryItem], confirmed: dict[str, DocType]
) -> list[InventoryItem]:
    """Replace the guessed type of each readable file the officer confirmed."""
    return [
        replace(item, document_type=confirmed[item.path].value)
        if item.status == READABLE and item.path in confirmed
        else item
        for item in items
    ]


def confirm_file_type(
    workspace: Path, manifest: PackageManifest, relative: str, doc_type: DocType
) -> PackageFile:
    """Record the officer's type for one readable file and return its updated record.

    The stored run used the previous type, so it is cleared, as a package replacement clears it.
    """
    files = [
        item.model_copy(
            update={"document_type": doc_type, "type_confirmed": True, "type_reason": None}
        )
        if item.path == relative
        else item
        for item in manifest.files
    ]
    confirmed = read_confirmed_types(workspace)
    confirmed[relative] = doc_type
    write_json(
        workspace / PACKAGE_TYPES_FILE,
        {key: value.value for key, value in sorted(confirmed.items())},
    )
    write_json(
        workspace / PACKAGE_MANIFEST_FILE,
        manifest.model_copy(update={"files": files}).model_dump(mode="json"),
    )
    clear_run(workspace)
    return next(item for item in files if item.path == relative)


def clear_run(workspace: Path) -> None:
    shutil.rmtree(workspace / RUN_DIR, ignore_errors=True)


def _reset(path: Path) -> None:
    shutil.rmtree(path, ignore_errors=True)


def install(workspace: Path, staged: Path, manifest: PackageManifest) -> None:
    """Swap the staged package in, write its manifest, and clear the previous run.

    Confirmed types belong to the package they were given for, so a new package drops them.
    """
    workspace.mkdir(parents=True, exist_ok=True)
    target = workspace / PACKAGE_DIR
    previous = workspace / ".package-previous"
    _reset(previous)
    if target.exists():
        target.rename(previous)
    staged.rename(target)
    _reset(previous)
    (workspace / PACKAGE_TYPES_FILE).unlink(missing_ok=True)
    write_json(workspace / PACKAGE_MANIFEST_FILE, manifest.model_dump(mode="json"))
    clear_run(workspace)


def store_zip(
    workspace: Path, archive: Path, project_id: str, limits: PackageLimits
) -> PackageManifest:
    return store_zips(workspace, [archive], project_id, limits)


def store_zips(
    workspace: Path, archives: list[Path], project_id: str, limits: PackageLimits
) -> PackageManifest:
    """Stage one or more checked zip archives into a single package and install it."""
    if not archives:
        raise WorkspaceError("PACKAGE_EMPTY", "no package was uploaded")
    staging = workspace / STAGING_DIR
    _reset(staging)
    workspace.mkdir(parents=True, exist_ok=True)
    try:
        for archive in archives:
            extract_zip(archive, staging, limits)
        return _finish(workspace, staging, project_id, "ZIP")
    except BaseException:
        _reset(staging)
        raise


def store_folder(
    workspace: Path,
    source: Path,
    project_id: str,
    limits: PackageLimits,
    *,
    source_kind: str,
) -> PackageManifest:
    staging = workspace / STAGING_DIR
    _reset(staging)
    workspace.mkdir(parents=True, exist_ok=True)
    try:
        copy_folder(source, staging, limits)
        return _finish(workspace, staging, project_id, source_kind)
    except BaseException:
        _reset(staging)
        raise


def _finish(workspace: Path, staging: Path, project_id: str, source: str) -> PackageManifest:
    items = inventory(staging)
    if not items:
        raise WorkspaceError("PACKAGE_EMPTY", "the package holds no files")
    manifest = package_manifest(project_id, package_mode(staging), source, items)
    install(workspace, staging, manifest)
    remember_page_counts(workspace, items)
    return manifest
