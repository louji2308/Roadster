"""Deterministic zip rewriting for OOXML and KMZ payloads.

``openpyxl`` and ``python-pptx`` stamp zip entries with the current time, and openpyxl
additionally overwrites ``docProps/core.xml`` with ``datetime.now()`` on save. Either
would make two runs of the same seed differ by a few bytes. ``normalise`` rewrites the
container and the core-properties timestamp so the same seed always gives the same bytes.
"""

from __future__ import annotations

import io
import re
import zipfile

FIXED_DATE = (1980, 1, 1, 0, 0, 0)
#: W3CDTF stamp written into ``docProps/core.xml`` (created and modified).
FIXED_TIMESTAMP = "2019-01-01T00:00:00Z"
CORE_PART = "docProps/core.xml"

_TIMESTAMP = re.compile(r"(<dcterms:(created|modified)\b[^>]*>)[^<]*(</dcterms:\2>)")


def _stamp_core(payload: bytes, timestamp: str) -> bytes:
    text = payload.decode("utf-8")
    text = _TIMESTAMP.sub(lambda match: f"{match.group(1)}{timestamp}{match.group(3)}", text)
    return text.encode("utf-8")


def normalise(
    data: bytes,
    date_time: tuple[int, int, int, int, int, int] = FIXED_DATE,
    timestamp: str | None = FIXED_TIMESTAMP,
) -> bytes:
    """Return ``data`` re-zipped with fixed timestamps (entry order preserved)."""
    with zipfile.ZipFile(io.BytesIO(data)) as source:
        entries = [
            (info.filename, source.read(info.filename), info.compress_type, info.external_attr)
            for info in source.infolist()
        ]
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as target:
        for name, payload, compress_type, external_attr in entries:
            if timestamp is not None and name == CORE_PART:
                payload = _stamp_core(payload, timestamp)
            info = zipfile.ZipInfo(name, date_time=date_time)
            info.compress_type = compress_type
            info.external_attr = external_attr or (0o600 << 16)
            target.writestr(info, payload)
    return buffer.getvalue()
