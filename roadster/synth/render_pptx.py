"""Presentation renderer (python-pptx): a short DPR deck with one deliberately empty slide."""

from __future__ import annotations

import io
from datetime import UTC, datetime

from pptx import Presentation
from pptx.presentation import Presentation as PresentationObject
from pptx.util import Inches

from roadster.synth import defects as D
from roadster.synth.anchors import Anchor, AnchorSpec, make_sheet_anchor
from roadster.synth.model import ProjectTruth, chainage_text, money
from roadster.synth.ooxml import normalise

REVISION = "R3"
FIXED_TIME = datetime(2026, 1, 1, tzinfo=UTC)

SLIDE_TITLES = (
    "Synthetic Corridor - project summary",
    "Scope of works",
    "Structures proposed",
    "Structure details",
    "Cost summary",
    "Status of this deck",
)


def _add_title_slide(prs: PresentationObject, title: str, subtitle: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[0])
    slide.shapes.title.text = title
    slide.placeholders[1].text = subtitle


def _add_bullets(prs: PresentationObject, title: str, bullets: list[str]) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[1])
    slide.shapes.title.text = title
    frame = slide.placeholders[1].text_frame
    frame.text = bullets[0]
    for line in bullets[1:]:
        frame.add_paragraph().text = line


def _add_title_only(prs: PresentationObject, title: str) -> None:
    slide = prs.slides.add_slide(prs.slide_layouts[5])
    slide.shapes.title.text = title


def build_slides(truth: ProjectTruth) -> tuple[bytes, list[Anchor]]:
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    anchors: list[Anchor] = []
    empty_slide = truth.plan.empty_slide

    _add_title_slide(
        prs,
        "Synthetic Corridor - DPR summary",
        "SYNTHETIC fixture deck. Not a real project. For officer review only.",
    )
    if empty_slide == 2:
        _add_title_only(prs, "Scope of works")
    else:
        _add_bullets(
            prs,
            "Scope of works",
            [
                f"Package: {truth.package_name}",
                "Widening to four lanes over 12.000 km of design chainage",
                "Reconstruction of 25 structures and improvement of 3 facilities",
                "Cost workbook and curve workbook issued separately",
            ],
        )
    bridges = sum(1 for s in truth.structures if s.kind == "BRIDGE")
    if empty_slide == 3:
        _add_title_only(prs, "Structures proposed")
    else:
        _add_bullets(
            prs,
            "Structures proposed",
            [
                f"Total structures: 25 ({bridges} bridges, 2 vehicular underpasses, 1 flyover)",
                f"First structure at {chainage_text(truth.structures[0].design_chainage_m)}",
                "Structures are listed in Schedule B with span arrangements",
            ],
        )
    if empty_slide == 4:
        # One slide carries a title frame only, no body (D16).
        _add_title_only(prs, "Structure details")
    else:
        _add_bullets(
            prs,
            "Structure details",
            [
                "Every structure is listed in Schedule B with its chainage",
                "Span arrangements are stated as spans times span",
                "Written dimensions only; no dimension is scaled from a drawing",
            ],
        )
    if empty_slide == 5:
        _add_title_only(prs, "Cost summary")
    else:
        _add_bullets(
            prs,
            "Cost summary",
            [
                f"Estimated cost: Rs. {money(truth.boq_lines[0].amount)} (first item shown)",
                "Rates are fixture values only",
                "See the cost workbook for item detail",
            ],
        )
    if empty_slide == 6:
        _add_title_only(prs, "Status of this deck")
    else:
        _add_bullets(
            prs,
            "Status of this deck",
            [
                "Generated from a deterministic synthetic seed",
                "No figure is measured from any drawing",
                "Machine-generated; for officer review",
            ],
        )

    for slide_index, slide in enumerate(prs.slides, start=1):
        if slide_index == empty_slide:
            anchors.append(
                make_sheet_anchor(
                    AnchorSpec("SLIDE", f"S{slide_index}", "slide_content", "", empty_state="NIL"),
                    D.SLIDES,
                    REVISION,
                    f"slide-{slide_index}",
                    f"S{slide_index}",
                )
            )
        else:
            title = slide.shapes.title.text if slide.shapes.title is not None else ""
            anchors.append(
                make_sheet_anchor(
                    AnchorSpec("SLIDE", f"S{slide_index}", "slide_content", f"{title}"),
                    D.SLIDES,
                    REVISION,
                    f"slide-{slide_index}",
                    f"S{slide_index}",
                )
            )

    props = prs.core_properties
    props.author = "roadster-synth"
    props.last_modified_by = "roadster-synth"
    props.created = FIXED_TIME
    props.modified = FIXED_TIME
    props.revision = 1
    props.title = "Synthetic Corridor - DPR summary"

    buffer = io.BytesIO()
    prs.save(buffer)
    return normalise(buffer.getvalue()), anchors
