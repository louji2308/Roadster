"""Normal intake produces anchored evidence for cross-references and alignment checks."""

import json
from pathlib import Path
from zipfile import ZipFile

from reportlab.pdfgen.canvas import Canvas
from roadster.pipeline.cache import read_json
from roadster.pipeline.run import ABSTENTIONS_FILE, run_pipeline
from roadster.workspace.packages import sha256_of


def test_run_reads_pdf_references_station_equations_and_kmz_design_alignment(tmp_path: Path) -> None:
    pdf = tmp_path / "report.pdf"
    writer = Canvas(str(pdf))
    for index, line in enumerate(
        (
            "Project design chainage limits: 0+000 to 1+000",
            "Station equation: Existing Km 0+100 = Design Km 0+150",
            "See Table 1.2. See Table 2.4.",
            "Table 1.2: Summary",
            "See the table below for the details.",
        )
    ):
        writer.drawString(72, 720 - 24 * index, line)
    writer.save()
    kmz = tmp_path / "map.kmz"
    with ZipFile(kmz, "w") as archive:
        archive.writestr(
            "doc.kml",
            '<kml xmlns="http://www.opengis.net/kml/2.2"><Document>'
            "<Placemark><name>Design alignment</name><LineString>"
            "<coordinates>72.5,23.1,0 72.51,23.11,0</coordinates>"
            "</LineString></Placemark>"
            "<Placemark><name>Survey boundary</name><LineString>"
            "<coordinates>72.5,23.1,0 72.511,23.11,0</coordinates>"
            "</LineString></Placemark>"
            "<Placemark><name>Design alignment - partial segment</name><LineString>"
            "<coordinates>72.5,23.1,0 72.511,23.11,0</coordinates>"
            "</LineString></Placemark></Document></kml>",
        )
    (tmp_path / "manifest.json").write_text(
        json.dumps({
            "mode": "REAL",
            "project": {"code": "ALIGNMENT-KNOWN-ANSWER", "bid_date": None},
            "documents": [
                {"id": key, "path": path.name, "type": kind, "revision": "R1", "sha256": sha256_of(path)}
                for key, path, kind in (("report", pdf, "REPORT"), ("map", kmz, "KMZ"))
            ],
        }),
        encoding="utf-8",
    )
    out = tmp_path / "out"
    run_pipeline(package=tmp_path, out=out)

    claims = read_json(out / "claims.json")["claims"]
    [equation] = [claim for claim in claims if claim["attribute"] == "station_equation"]
    assert equation["chainage_m"] == "100"
    assert equation["value_decimal"] == "150"
    assert equation["anchor"]["location"]["bbox"][2] > equation["anchor"]["location"]["bbox"][0]
    alignments = [claim for claim in claims if claim["attribute"] == "alignment_length_m"]
    assert len(alignments) == 1
    findings = read_json(out / "findings.json")["findings"]
    [alignment] = [finding for finding in findings if finding["rule_id"] == "ALIGNMENT-LENGTH"]
    assert alignment["verdict"] == "CONFLICT"
    assert "approximate mapped design alignment length" in alignment["observation_text"]
    [unresolved] = [
        row for row in read_json(out / ABSTENTIONS_FILE) if row["rule_id"] == "XREF-DANGLING"
    ]
    assert "table 2.4" in unresolved["reason"]
