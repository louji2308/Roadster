"""Refuses unsafe package content before anything is kept in the workspace.

A zip member or folder file must be a plain relative path: no absolute or drive-rooted name, no
'..' segment, no reserved Windows device name, no control or reserved character. Symbolic links
and encrypted members are refused. Sizes and entry counts are checked from the archive headers
and again while the bytes are written, so a header that understates its size still stops.
"""

from __future__ import annotations

import os
import re
import shutil
import stat
import zipfile
from pathlib import Path, PurePosixPath

from roadster.workspace.errors import WorkspaceError
from roadster.workspace.limits import RATIO_JUDGED_FROM_BYTES, PackageLimits

_DEVICE_NAMES = frozenset(
    {"CON", "PRN", "AUX", "NUL", *(f"COM{n}" for n in range(1, 10)), *(f"LPT{n}" for n in range(1, 10))}
)
_DRIVE = re.compile(r"^[A-Za-z]:")
_RESERVED = re.compile(r'[\x00-\x1f<>:"|?*]')
_CHUNK = 1024 * 1024
_ZIP_ENCRYPTED = 0x1


def clean_relative(name: str, family: str) -> PurePosixPath | None:
    """Return the safe relative path for one name, None for a bare directory marker."""
    normalised = name.replace("\\", "/")
    if normalised.startswith("/") or _DRIVE.match(normalised):
        raise WorkspaceError(f"{family}_ABSOLUTE_PATH", f"{name!r} is an absolute path")
    if _RESERVED.search(name):
        raise WorkspaceError(f"{family}_UNSAFE_PATH", f"{name!r} contains a reserved character")
    parts = [part for part in normalised.split("/") if part not in ("", ".")]
    if any(part == ".." for part in parts):
        raise WorkspaceError(f"{family}_PATH_TRAVERSAL", f"{name!r} leaves the package folder")
    if not parts:
        return None
    for part in parts:
        stem = part.split(".", 1)[0].rstrip(" ").upper()
        if stem in _DEVICE_NAMES:
            raise WorkspaceError(f"{family}_DEVICE_NAME", f"{name!r} uses the device name {stem}")
    return PurePosixPath(*parts)


def extract_zip(archive_path: Path, dest: Path, limits: PackageLimits) -> list[str]:
    """Extract a checked archive into ``dest`` (which must not exist) and list its files."""
    try:
        archive = zipfile.ZipFile(archive_path)
    except (zipfile.BadZipFile, OSError) as exc:
        raise WorkspaceError("NOT_A_ZIP", "the upload is not a readable .zip archive") from exc
    with archive:
        infos = archive.infolist()
        if len(infos) > limits.max_entries:
            raise WorkspaceError(
                "ZIP_TOO_MANY_ENTRIES",
                f"the archive has {len(infos)} entries; the limit is {limits.max_entries}",
            )
        plan: list[tuple[zipfile.ZipInfo, PurePosixPath]] = []
        seen: set[str] = set()
        total = 0
        compressed = 0
        for info in infos:
            if info.flag_bits & _ZIP_ENCRYPTED:
                raise WorkspaceError("ZIP_ENCRYPTED", f"{info.filename!r} is encrypted")
            if stat.S_ISLNK((info.external_attr >> 16) & 0xFFFF):
                raise WorkspaceError("ZIP_SYMLINK", f"{info.filename!r} is a symbolic link")
            relative = clean_relative(info.filename, "ZIP")
            if info.is_dir() or relative is None:
                continue
            key = relative.as_posix().casefold()
            if key in seen:
                raise WorkspaceError("ZIP_DUPLICATE_ENTRY", f"{info.filename!r} appears twice")
            seen.add(key)
            total += info.file_size
            compressed += info.compress_size
            plan.append((info, relative))
        if not plan:
            raise WorkspaceError("PACKAGE_EMPTY", "the archive holds no files")
        if total > limits.max_unpacked_bytes:
            raise WorkspaceError(
                "ZIP_TOO_LARGE",
                f"the archive unpacks to {total} bytes; the limit is {limits.max_unpacked_bytes}",
            )
        if total >= RATIO_JUDGED_FROM_BYTES and total > limits.max_ratio * max(compressed, 1):
            raise WorkspaceError(
                "ZIP_COMPRESSION_RATIO",
                f"the archive compresses {total // max(compressed, 1)} to 1; "
                f"the limit is {limits.max_ratio} to 1",
            )
        return _write_members(archive, plan, dest, limits.max_unpacked_bytes)


def _write_members(
    archive: zipfile.ZipFile,
    plan: list[tuple[zipfile.ZipInfo, PurePosixPath]],
    dest: Path,
    max_bytes: int,
) -> list[str]:
    dest.mkdir(parents=True, exist_ok=False)
    root = dest.resolve()
    written = 0
    names: list[str] = []
    for info, relative in plan:
        target = (dest / relative).resolve()
        if root not in target.parents:
            raise WorkspaceError("ZIP_PATH_TRAVERSAL", f"{info.filename!r} leaves the package folder")
        try:
            target.parent.mkdir(parents=True, exist_ok=True)
            with archive.open(info) as source, target.open("xb") as sink:
                while chunk := source.read(_CHUNK):
                    written += len(chunk)
                    if written > max_bytes:
                        raise WorkspaceError(
                            "ZIP_TOO_LARGE", f"the archive unpacks past {max_bytes} bytes"
                        )
                    sink.write(chunk)
        except (FileExistsError, IsADirectoryError, NotADirectoryError) as exc:
            raise WorkspaceError(
                "ZIP_UNSAFE_PATH", f"{info.filename!r} conflicts with another entry"
            ) from exc
        except (zipfile.BadZipFile, RuntimeError, NotImplementedError, OSError) as exc:
            raise WorkspaceError(
                "ZIP_CORRUPT", f"{info.filename!r} cannot be read from the archive"
            ) from exc
        names.append(relative.as_posix())
    return names


def copy_folder(source: Path, dest: Path, limits: PackageLimits) -> list[str]:
    """Copy a local folder into ``dest`` (which must not exist), refusing links and unsafe names."""
    found: list[tuple[Path, PurePosixPath]] = []
    total = 0
    for root, directories, files in os.walk(source, followlinks=False):
        for name in directories + files:
            full = Path(root) / name
            if full.is_symlink() or os.path.isjunction(full):
                raise WorkspaceError(
                    "FOLDER_SYMLINK", f"{full.name!r} is a link; links are not copied"
                )
        for name in files:
            full = Path(root) / name
            relative = clean_relative(full.relative_to(source).as_posix(), "PACKAGE")
            if relative is None:
                continue
            found.append((full, relative))
            total += full.stat().st_size
            if len(found) > limits.max_entries:
                raise WorkspaceError(
                    "PACKAGE_TOO_MANY_ENTRIES",
                    f"the folder has more than {limits.max_entries} files",
                )
            if total > limits.max_unpacked_bytes:
                raise WorkspaceError(
                    "PACKAGE_TOO_LARGE",
                    f"the folder holds more than {limits.max_unpacked_bytes} bytes",
                )
    if not found:
        raise WorkspaceError("PACKAGE_EMPTY", "the folder holds no files")
    dest.mkdir(parents=True, exist_ok=False)
    names: list[str] = []
    for full, relative in sorted(found, key=lambda item: item[1].as_posix()):
        target = dest / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        with full.open("rb") as source_stream, target.open("xb") as sink:
            shutil.copyfileobj(source_stream, sink, _CHUNK)
        names.append(relative.as_posix())
    return names
