"""Page map (target architecture S2): one cheap record for every page, before any expensive read.

The map is built from what the text layer already gives us: character and word counts, font sizes,
image area, line and rectangle counts. It costs one pass over a page that was open anyway, and it lets
the pipeline decide per page what a page is, rather than treating every page as digital text.

Classes follow ``docs/ARCHITECTURE-TARGET.md`` S2 with one honest omission: PHOTO is defined but never
produced, because telling a photograph from a scan needs the pixels, not the text layer. A page whose
only content is an image is SCANNED until an image reader exists. That gap is recorded in
``docs/LIMITATIONS.md``.

No model and no threshold learned from the confidential sample is used here: the constants below are
stated parameters, tuned on public documents and on pages rendered in tests (PLAN D-54).
"""

from __future__ import annotations

import re
import statistics
from collections import Counter
from dataclasses import dataclass
from hashlib import sha256
from typing import Any

from roadster.extract.pdf import Page

PAGE_MAP_VERSION = "1"
DIGITAL_TEXT = "DIGITAL_TEXT"
SCANNED = "SCANNED"
HYBRID_OCR = "HYBRID_OCR"
VECTOR_DRAWING = "VECTOR_DRAWING"
RASTER_DRAWING = "RASTER_DRAWING"
BROKEN_FONT = "BROKEN_FONT"
PHOTO = "PHOTO"
BLANK = "BLANK"
CORRUPT = "CORRUPT"
ENCRYPTED = "ENCRYPTED"
NOT_READ = "NOT_READ"
CLASSES = (
    DIGITAL_TEXT,
    SCANNED,
    HYBRID_OCR,
    VECTOR_DRAWING,
    RASTER_DRAWING,
    BROKEN_FONT,
    PHOTO,
    BLANK,
    CORRUPT,
    ENCRYPTED,
    NOT_READ,
)
PAGE_CLASSES_READ = frozenset({DIGITAL_TEXT, VECTOR_DRAWING, RASTER_DRAWING})

# Stated parameters, not measurements of the confidential sample (PLAN D-54).
IMAGE_COVERAGE = 0.5
HYBRID_IMAGE_COVERAGE = 0.5
GARBLED_RATIO = 0.02
SMALL_FONT_PT = 7.0
LARGE_PAGE_PT2 = 1_200_000.0
DRAWING_MAX_WORDS = 120
DRAWING_MIN_LINES = 20
HEADING_WINDOW = 0.2
HEADING_MAX_WORDS = 15
HEADING_MAX_CHARS = 120

_GARBLED = re.compile(r"\(cid:[0-9]+\)|[\ue000-\uf8ff\ufffd]")


@dataclass(frozen=True)
class PageMapEntry:
    """One page's class and features. Serialisable with ``as_payload``."""

    file_sha: str
    page_index: int
    page_class: str
    flags: tuple[str, ...]
    width_pt: float
    height_pt: float
    chars: int
    words: int
    min_font_pt: float | None
    median_font_pt: float | None
    garbled_ratio: float
    image_area_ratio: float
    line_count: int
    rect_count: int
    table_count: int
    heading: str | None
    keywords: tuple[str, ...]
    fingerprint: str | None
    cost_estimate: str

    def as_payload(self) -> dict[str, object]:
        return {
            "file_sha": self.file_sha,
            "page_index": self.page_index,
            "printed_page": None,
            "class": self.page_class,
            "flags": list(self.flags),
            "page_size_pt": [self.width_pt, self.height_pt],
            "text": {
                "chars": self.chars,
                "words": self.words,
                "min_font_pt": self.min_font_pt,
                "median_font_pt": self.median_font_pt,
                "garbled_ratio": round(self.garbled_ratio, 4),
            },
            "image": {"area_ratio": round(self.image_area_ratio, 4), "dpi_effective": None},
            "lines": {"horizontal": self.line_count, "vertical": self.rect_count},
            "tables": self.table_count,
            "keywords": list(self.keywords),
            "heading": self.heading,
            "fingerprint": {"text_simhash": self.fingerprint, "image_phash": None},
            "cost_estimate": self.cost_estimate,
        }


def text_of(page: Page) -> str:
    return "".join(character.text for character in page.characters)


def garbled_ratio(page: Page) -> float:
    text = text_of(page)
    if not text:
        return 0.0
    return len(_GARBLED.findall(text)) / len(text)


def image_area_ratio(page: Page) -> float:
    area = page.width * page.height
    if area <= 0:
        return 0.0
    return min(1.0, page.image_area / area)


def classify(page: Page, garbled: float | None = None) -> str:
    """The page's class, from the text layer and the vector shapes only.

    `garbled` is the page's garbled ratio when the caller already has it (it costs a pass over the text).
    """
    if page.failed:
        return CORRUPT
    chars = len(page.characters)
    words = len(page.words)
    images = image_area_ratio(page)
    if chars == 0 and words == 0:
        if images >= IMAGE_COVERAGE:
            return SCANNED
        if page.line_count == 0 and page.rect_count <= 1:
            return BLANK
    if chars > 0 and (garbled_ratio(page) if garbled is None else garbled) >= GARBLED_RATIO:
        return BROKEN_FONT
    if words == 0 and images >= IMAGE_COVERAGE:
        return SCANNED
    if words > 0 and images >= HYBRID_IMAGE_COVERAGE and chars > 0:
        return HYBRID_OCR
    large = page.width * page.height >= LARGE_PAGE_PT2
    if (
        large
        and words <= DRAWING_MAX_WORDS
        and page.line_count + page.rect_count >= DRAWING_MIN_LINES
    ):
        return VECTOR_DRAWING
    if images >= 0.3 and words <= 60:
        return RASTER_DRAWING
    return DIGITAL_TEXT


def _flags(page: Page, page_class: str, garbled: float | None = None) -> tuple[str, ...]:
    flags: list[str] = []
    sizes = page.font_sizes
    if sizes and min(sizes) < SMALL_FONT_PT:
        flags.append("small_font")
    if page.rotation:
        flags.append(f"rotated_{page.rotation}")
    if page.tables:
        flags.append("has_ruled_table")
    if page.width * page.height >= LARGE_PAGE_PT2:
        flags.append("large_page")
    if (garbled_ratio(page) if garbled is None else garbled) >= GARBLED_RATIO:
        flags.append("garbled_text")
    if page_class in {SCANNED, HYBRID_OCR, RASTER_DRAWING}:
        flags.append("image_only_values")
    return tuple(flags)


def _heading(page: Page) -> str | None:
    """The largest-font text in the top of the page: a cheap stand-in for a detected heading."""
    characters = [char for char in page.characters if char.size > 0 and char.text.strip()]
    if not characters or page.height <= 0:
        return None
    top = [char for char in characters if (char.bbox[1] - 0.0) <= page.height * HEADING_WINDOW]
    if not top:
        top = characters
    largest = max(char.size for char in top)
    line = ""
    previous_x1: float | None = None
    for char in sorted(top, key=lambda item: (item.bbox[1], item.bbox[0])):
        if abs(char.size - largest) >= 0.5:
            continue
        if previous_x1 is not None and char.bbox[0] - previous_x1 > 0.25 * char.size:
            line += " "
        line += char.text
        previous_x1 = char.bbox[2]
    line = " ".join(line.split())
    if not line:
        return None
    words = line.split()
    if len(words) > HEADING_MAX_WORDS:
        return None
    return line[:HEADING_MAX_CHARS]


def _keywords(page: Page, heading: str | None) -> tuple[str, ...]:
    """Words from the heading and the first line of the page, lower-cased and de-duplicated."""
    tokens: list[str] = []
    if heading:
        tokens.extend(heading.lower().split())
    for word in page.words[:40]:
        text = word.text.strip().lower()
        if text and text.isalpha():
            tokens.append(text)
    seen: list[str] = []
    for token in tokens:
        if token not in seen:
            seen.append(token)
    return tuple(seen[:8])


def simhash(page: Page) -> str | None:
    """A deterministic 64-bit text fingerprint, for near-duplicate page matching across revisions."""
    # A word repeated n times adds n votes to the same bits, so each distinct word is hashed once and
    # counted n times: the sums, and so the fingerprint, are the same as one vote per occurrence.
    counts = Counter(word.text for word in page.words)
    if not counts:
        return None
    vector = [0] * 64
    for text, votes in counts.items():
        digest = int.from_bytes(sha256(text.encode("utf-8")).digest()[:8], "little")
        for bit in range(64):
            if digest >> bit & 1:
                vector[bit] += votes
            else:
                vector[bit] -= votes
    value = 0
    for bit, weight in enumerate(vector):
        if weight > 0:
            value |= 1 << bit
    return f"{value:016x}"


def _cost(page_class: str, tables: int) -> str:
    if page_class in {SCANNED, HYBRID_OCR, BROKEN_FONT, CORRUPT}:
        return "heavy"
    if page_class in {VECTOR_DRAWING, RASTER_DRAWING} or tables > 3:
        return "medium"
    return "light"


def entry_for(file_sha: str, page: Page) -> PageMapEntry:
    garbled = garbled_ratio(page)
    page_class = classify(page, garbled)
    heading = _heading(page)
    sizes = list(page.font_sizes)
    return PageMapEntry(
        file_sha=file_sha,
        page_index=page.number,
        page_class=page_class,
        flags=_flags(page, page_class, garbled),
        width_pt=round(page.width, 2),
        height_pt=round(page.height, 2),
        chars=len(page.characters),
        words=len(page.words),
        min_font_pt=round(min(sizes), 2) if sizes else None,
        median_font_pt=round(statistics.median(sizes), 2) if sizes else None,
        garbled_ratio=garbled,
        image_area_ratio=image_area_ratio(page),
        line_count=page.line_count,
        rect_count=page.rect_count,
        table_count=len(page.tables),
        heading=heading,
        keywords=_keywords(page, heading),
        fingerprint=simhash(page),
        cost_estimate=_cost(page_class, len(page.tables)),
    )


def build_page_map(file_sha: str, pages: tuple[Page, ...] | list[Page]) -> list[PageMapEntry]:
    return [entry_for(file_sha, page) for page in pages]


def summary(entries: list[PageMapEntry]) -> dict[str, Any]:
    """Counts by class and cost, for the run record and the certificate."""
    by_class: dict[str, int] = {}
    by_cost: dict[str, int] = {}
    for entry in entries:
        by_class[entry.page_class] = by_class.get(entry.page_class, 0) + 1
        by_cost[entry.cost_estimate] = by_cost.get(entry.cost_estimate, 0) + 1
    return {
        "pages": len(entries),
        "classes": dict(sorted(by_class.items())),
        "cost": dict(sorted(by_cost.items())),
    }
