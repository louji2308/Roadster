"""Export letter as a minimal .docx built with zipfile and WordprocessingML (no python-docx)."""

from __future__ import annotations

import io
import zipfile
from xml.sax.saxutils import escape

from roadster.export.rows import MACHINE_LINE, MODE, SYNTHETIC_FINDINGS

_CONTENT_TYPES = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
<Default Extension="xml" ContentType="application/xml"/>
<Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>"""

_RELS = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>"""

_NS = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'


def _paragraph(text: str, bold: bool = False) -> str:
    run_props = "<w:rPr><w:b/></w:rPr>" if bold else ""
    return f'<w:p><w:r>{run_props}<w:t xml:space="preserve">{escape(text)}</w:t></w:r></w:p>'


def letter_paragraphs(findings: list[dict[str, str]] | None = None) -> list[str]:
    rows = findings if findings is not None else SYNTHETIC_FINDINGS
    lines = [
        (f"[{MODE}] Draft review letter — Roadster DPR validation", True),
        (MACHINE_LINE, True),
        (
            "This letter lists machine-generated observations for officer review. It is not a decision.",
            False,
        ),
        ("Each observation states what each document says. It does not state a verdict.", False),
    ]
    for row in rows:
        lines.append(
            (
                f"{row['finding_id']} | {row['severity']} | chainage {row['chainage']} | "
                f"{row['rule_id']} | review mark {row['review_mark']}",
                True,
            )
        )
        lines.append((row["summary"], False))
    lines.append(("Prototype; confers no right or preference in any NHAI procurement.", False))
    return [_paragraph(text, bold) for text, bold in lines]


def build_letter_docx(findings: list[dict[str, str]] | None = None) -> bytes:
    body = "".join(letter_paragraphs(findings))
    document = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        f"<w:document {_NS}><w:body>{body}"
        '<w:sectPr><w:pgSz w:w="11906" w:h="16838"/>'
        '<w:pgMar w:top="1440" w:right="1440" w:bottom="1440" w:left="1440" '
        'w:header="708" w:footer="708" w:gutter="0"/></w:sectPr>'
        "</w:body></w:document>"
    )
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("[Content_Types].xml", _CONTENT_TYPES)
        archive.writestr("_rels/.rels", _RELS)
        archive.writestr("word/document.xml", document)
    return buffer.getvalue()
