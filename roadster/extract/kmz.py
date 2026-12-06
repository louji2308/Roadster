"""Read placemark text from local KMZ archives without resolving external links."""

from dataclasses import dataclass
from pathlib import Path
from xml.etree import ElementTree
from zipfile import ZipFile

_KML = "{http://www.opengis.net/kml/2.2}"
_MAX_KML_BYTES = 20 * 1024 * 1024


@dataclass(frozen=True)
class Placemark:
    name: str
    coordinates: str


def extract_placemarks(path: Path) -> tuple[Placemark, ...]:
    results = []
    with ZipFile(path) as archive:
        for member in archive.infolist():
            if not member.filename.lower().endswith(".kml"):
                continue
            if member.file_size > _MAX_KML_BYTES:
                raise ValueError("KML member exceeds size limit")
            data = archive.read(member)
            if b"<!DOCTYPE" in data.upper():
                raise ValueError("KML document type declarations are unsupported")
            root = ElementTree.fromstring(data)
            for item in root.iter(f"{_KML}Placemark"):
                name = item.findtext(f"{_KML}name", default="")
                for coordinates in item.iter(f"{_KML}coordinates"):
                    results.append(Placemark(name=name, coordinates=coordinates.text or ""))
    return tuple(results)
