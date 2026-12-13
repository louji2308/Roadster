"""Read points and declared alignment lines from local KMZ archives."""

import re
from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

_KML = "{http://www.opengis.net/kml/2.2}"
_MAX_KML_BYTES = 20 * 1024 * 1024
_ALIGNMENT = re.compile(
    r"(?:project\s+)?(?:design|proposed)\s+(?:road\s+)?(?:alignment|cent(?:re|er)\s*line)", re.I
)


@dataclass(frozen=True)
class Placemark:
    name: str
    coordinates: str


@dataclass(frozen=True)
class Alignment:
    label: str
    member: str
    element: int
    coordinates: str


def extract_map(path: Path) -> tuple[tuple[Placemark, ...], tuple[Alignment, ...]]:
    points: list[Placemark] = []
    alignments: list[Alignment] = []
    with ZipFile(path) as archive:
        for member in archive.infolist():
            if not member.filename.lower().endswith(".kml"):
                continue
            if member.file_size > _MAX_KML_BYTES:
                raise ValueError("KML member exceeds size limit")
            data = archive.read(member)
            try:
                text = data.decode("utf-8-sig")
            except UnicodeDecodeError as exc:
                raise ValueError("KML must be UTF-8") from exc
            if "\x00" in text or "<!DOCTYPE" in text.upper():
                raise ValueError("KML document type declarations are unsupported")
            root = ElementTree.fromstring(text)
            for index, item in enumerate(root.iter(f"{_KML}Placemark"), start=1):
                name = item.findtext(f"{_KML}name", default="")
                for point in item.iter(f"{_KML}Point"):
                    raw = point.findtext(f"{_KML}coordinates", default="")
                    points.append(Placemark(name, raw))
                lines = list(item.iter(f"{_KML}LineString"))
                if lines and _ALIGNMENT.fullmatch(name.strip()):
                    raw = lines[0].findtext(f"{_KML}coordinates", default="") if len(lines) == 1 else ""
                    alignments.append(Alignment(name, member.filename, index, raw))
    return tuple(points), tuple(alignments)


def extract_placemarks(path: Path) -> tuple[Placemark, ...]:
    return extract_map(path)[0]
