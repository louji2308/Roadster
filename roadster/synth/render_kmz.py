"""KMZ renderer: one placemark per structure, stdlib zip only.

The placemark name is the structure key and its description carries the chainage a
detector must compare with Schedule B. Coordinates are Decimal-derived strings; no
geospatial computation beyond a fixed linear mapping of chainage.
"""

from __future__ import annotations

import io
import zipfile
from decimal import Decimal
from xml.sax.saxutils import escape

from roadster.synth import defects as D
from roadster.synth.anchors import Anchor, AnchorSpec, make_sheet_anchor
from roadster.synth.model import ProjectTruth
from roadster.synth.ooxml import normalise
from roadster.synth.variant import CANONICAL, Variant

REVISION = "R3"
FIXED_DATE = (1980, 1, 1, 0, 0, 0)
SHEET = "placemarks"

#: BR-02's marker is deliberately 50 m past its scheduled chainage (D19).
MARKER_OFFSETS_M: dict[str, Decimal] = {"BR-02": Decimal("50")}

LON_ORIGIN = Decimal("77.000000")
LAT_ORIGIN = Decimal("28.000000")
LON_PER_M = Decimal("0.000001")
LAT_PER_M = Decimal("0.0000005")


def _coordinate(chainage_m: Decimal) -> tuple[str, str]:
    lon = (LON_ORIGIN + chainage_m * LON_PER_M).quantize(Decimal("0.000001"))
    lat = (LAT_ORIGIN + chainage_m * LAT_PER_M).quantize(Decimal("0.000001"))
    return f"{lon:f}", f"{lat:f}"


def _placemark(structure_key: str, chainage_m: Decimal, description: str) -> str:
    lon, lat = _coordinate(chainage_m)
    return (
        "    <Placemark>\n"
        f"      <name>{escape(structure_key)}</name>\n"
        f"      <description>{escape(description)}</description>\n"
        "      <Point>\n"
        f"        <coordinates>{lon},{lat},0</coordinates>\n"
        "      </Point>\n"
        "    </Placemark>\n"
    )


def build_kmz(truth: ProjectTruth, variant: Variant = CANONICAL) -> tuple[bytes, list[Anchor]]:
    placemarks: list[str] = []
    anchors: list[Anchor] = []
    for structure in sorted(truth.structures, key=lambda s: s.design_chainage_m):
        offset = MARKER_OFFSETS_M.get(structure.key, Decimal("0"))
        marker_chainage = structure.design_chainage_m + offset
        literal = variant.chainage(marker_chainage)
        description = (
            f"{structure.kind} {structure.key}; chainage {literal}; "
            f"{structure.span_arrangement}; synthetic fixture"
        )
        placemarks.append(_placemark(structure.key, marker_chainage, description))
        anchors.append(
            make_sheet_anchor(
                AnchorSpec(
                    "STRUCTURE",
                    structure.key,
                    "kmz_marker",
                    literal,
                    value_decimal=marker_chainage,
                    unit="m",
                    chainage_m=marker_chainage,
                ),
                D.KMZ,
                REVISION,
                SHEET,
                structure.key,
            )
        )

    kml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<kml xmlns="http://www.opengis.net/kml/2.2">\n'
        "  <Document>\n"
        "    <name>Synthetic Corridor alignment markers</name>\n"
        "    <description>SYNTHETIC fixture: generated markers, not a real alignment.</description>\n"
        f"{''.join(placemarks)}"
        "  </Document>\n"
        "</kml>\n"
    )

    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        info = zipfile.ZipInfo("doc.kml", date_time=FIXED_DATE)
        info.compress_type = zipfile.ZIP_DEFLATED
        info.external_attr = 0o600 << 16
        archive.writestr(info, kml.encode("utf-8"))
    return normalise(buffer.getvalue()), anchors
