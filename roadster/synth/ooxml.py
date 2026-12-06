"""Deterministic zip containers for OOXML and KMZ payloads.

Three things make a producer's bytes irreproducible:

* ``openpyxl`` and ``python-pptx`` stamp zip entries with the wall clock, and openpyxl
  additionally overwrites ``docProps/core.xml`` with ``datetime.now()`` on save;
* every producer deflates with ``zlib``, whose compressed output depends on the
  implementation — CPython 3.12 links zlib 1.3.1, CPython 3.14 links 1.3.1.zlib-ng, and
  the two emit different deflate streams for the same content;
* ``zipfile`` records the host OS in ``create_system``, so a Windows and a Linux run
  differ in the local headers.

``normalise`` therefore re-writes a container with pinned entry metadata and *stored*
(never deflated) entries. A stored entry is byte-identical on any zlib build and any OS,
and git compresses the committed fixture anyway.
"""

from __future__ import annotations

import io
import re
import zipfile

#: MS-DOS timestamp of every archive entry (the fixture date, not the wall clock).
FIXED_DATE = (2026, 12, 6, 0, 0, 0)
#: W3CDTF stamp written into ``docProps/core.xml`` (created and modified).
FIXED_TIMESTAMP = "2026-12-06T00:00:00Z"
CORE_PART = "docProps/core.xml"
#: Unix mode in the high half of ``external_attr``; fixed so the host OS never leaks in.
FIXED_EXTERNAL_ATTR = 0o600 << 16

_TIMESTAMP = re.compile(r"(<dcterms:(created|modified)\b[^>]*>)[^<]*(</dcterms:\2>)")


def _stamp_core(payload: bytes, timestamp: str) -> bytes:
    text = payload.decode("utf-8")
    text = _TIMESTAMP.sub(lambda match: f"{match.group(1)}{timestamp}{match.group(3)}", text)
    return text.encode("utf-8")


def _info(
    name: str, date_time: tuple[int, int, int, int, int, int] = FIXED_DATE
) -> zipfile.ZipInfo:
    info = zipfile.ZipInfo(name, date_time=date_time)
    info.compress_type = zipfile.ZIP_STORED
    info.create_system = 0  # MS-DOS entry attributes: same bytes on every host OS
    info.external_attr = FIXED_EXTERNAL_ATTR
    return info


def write_zip(
    entries: list[tuple[str, bytes]],
    date_time: tuple[int, int, int, int, int, int] = FIXED_DATE,
) -> bytes:
    """Build a stored (uncompressed) archive with fixed entry metadata."""
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_STORED) as target:
        for name, payload in entries:
            target.writestr(_info(name, date_time), payload)
    return buffer.getvalue()


def normalise(
    data: bytes,
    date_time: tuple[int, int, int, int, int, int] = FIXED_DATE,
    timestamp: str | None = FIXED_TIMESTAMP,
) -> bytes:
    """Return ``data`` re-zipped with fixed timestamps (entry order preserved)."""
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        entries = [(info.filename, source.read(info.filename)) for info in source.infolist()]
    if timestamp is not None:
        entries = [
            (name, _stamp_core(payload, timestamp) if name == CORE_PART else payload)
            for name, payload in entries
        ]
    return write_zip(entries, date_time=date_time)
