"""Minimal dependency-free PNG rendering for the evidence-crop endpoint.

The real crop renderer lands with the extraction lane. Until then the endpoint returns a
deterministic placeholder card drawn from the design palette so the workbench layout and
content-type behaviour are exercised end to end. No document content is rendered.
"""

from __future__ import annotations

import struct
import zlib

INK = (0, 0, 0)
PAPER = (255, 255, 255)
BAND = (220, 238, 255)
HIGHLIGHT = (255, 210, 122)
MUTED = (204, 204, 204)


def _chunk(kind: bytes, data: bytes) -> bytes:
    return (
        struct.pack(">I", len(data))
        + kind
        + data
        + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    )


def _rows(width: int, height: int) -> list[bytearray]:
    rows: list[bytearray] = []
    for y in range(height):
        row = bytearray([0])  # filter type 0
        for x in range(width):
            if y < 28:
                colour = BAND
            elif 40 <= y < 96 and 24 <= x < width - 24:
                colour = HIGHLIGHT
            elif (
                y in (28, height - 2)
                or x in (0, width - 1)
                or (40 <= y < 96 and (x == 24 or x == width - 25))
            ):
                colour = INK
            elif 108 <= y < 150 and 24 <= x < width - 24 and (x // 12) % 2 == 0:
                colour = MUTED
            else:
                colour = PAPER
            row.extend(colour)
        rows.append(row)
    return rows


def evidence_png(width: int = 480, height: int = 180) -> bytes:
    """Return a deterministic placeholder evidence card as PNG bytes."""
    raw = b"".join(bytes(row) for row in _rows(width, height))
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + _chunk(b"IHDR", header)
        + _chunk(b"IDAT", zlib.compress(raw, 9))
        + _chunk(b"IEND", b"")
    )
