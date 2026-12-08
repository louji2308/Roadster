"""Document renderers for the synthetic DPR package (PDF parts).

Each renderer prints statements about :class:`roadster.synth.model.ProjectTruth` and
returns anchors for every cell a detector may need. The seeded defects are values in the
rendered text; the ground truth itself lives in the model. A :class:`Variant` may change
notation, header wording or row order without changing any value.
"""

from __future__ import annotations

from decimal import Decimal
from typing import ClassVar

from roadster.synth import defects as D
from roadster.synth.anchors import AnchorSpec
from roadster.synth.model import ProjectTruth, Structure, money
from roadster.synth.pdfdoc import CONTENT_W, PdfBuilder, PdfDocument
from roadster.synth.variant import CANONICAL, Variant

REVISION = "R3"
BID_DATE_TEXT = "15-03-2019"


def _fmt(value: Decimal) -> str:
    return f"{value:.2f}"


class _Renderer(PdfDocument):
    """Shared plumbing: truth plus presentation variant."""

    def __init__(
        self, doc_id: str, title: str, truth: ProjectTruth, variant: Variant = CANONICAL
    ) -> None:
        super().__init__(doc_id, title, REVISION)
        self.truth = truth
        self.variant = variant

    def _structure_row(self, index: int, structure: Structure) -> list[str]:
        return [
            str(index + 1),
            structure.kind,
            f"{structure.key} - {structure.name}",
            self.variant.chainage(structure.design_chainage_m),
            structure.span_arrangement,
            _fmt(structure.carriageway_m),
            _fmt(structure.deck_width_m),
            f"{structure.skew_deg:g}°",
        ]

    def _structure_anchors(
        self,
        structure: Structure,
        row: int,
        chainage_m: Decimal | None = None,
        basis: str = "DESIGN",
        carriageway: str | None = None,
        span_arrangement: str | None = None,
    ) -> dict[tuple[int, int], AnchorSpec]:
        chainage = structure.design_chainage_m if chainage_m is None else chainage_m
        literal = self.variant.chainage(chainage)
        return {
            (row, 3): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "chainage",
                literal,
                value_decimal=chainage,
                unit="m",
                chainage_m=chainage,
                basis=basis,
            ),
            (row, 4): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "span_arrangement",
                span_arrangement or structure.span_arrangement,
            ),
            (row, 5): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "carriageway_width",
                carriageway or _fmt(structure.carriageway_m),
                value_decimal=structure.carriageway_m,
                unit="m",
            ),
            (row, 6): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "deck_width",
                _fmt(structure.deck_width_m),
                value_decimal=structure.deck_width_m,
                unit="m",
            ),
        }


class ScheduleA(_Renderer):
    """Schedule A: existing site facts, including the Annex-I station equation."""

    def __init__(self, truth: ProjectTruth, variant: Variant = CANONICAL) -> None:
        super().__init__(D.SCH_A, "Schedule A - Existing site facts", truth, variant)

    def body(self, b: PdfBuilder) -> None:
        v = self.variant
        b.heading("A.1 Existing site facts")
        b.paragraph(
            "Existing chainages below are measured on the existing road. Design chainages "
            "in Schedule B follow the station equation in Annexure-I."
        )
        b.heading("Annexure-I - Station equations", 11)
        existing = v.chainage(Decimal("2000"))
        design = v.chainage(Decimal("2050"))
        stations = {
            (0, 1): AnchorSpec(
                "ANNEXURE",
                "ANNEX-I",
                "station_equation",
                "Existing 2+000 equals design 2+050",
            ),
            (0, 2): AnchorSpec(
                "ANNEXURE",
                "ANNEX-I",
                "chainage",
                existing,
                value_decimal=Decimal("2000"),
                unit="m",
                chainage_m=Decimal("2000"),
                basis="EXISTING",
            ),
            (0, 3): AnchorSpec(
                "ANNEXURE",
                "ANNEX-I",
                "chainage",
                design,
                value_decimal=Decimal("2050"),
                unit="m",
                chainage_m=Decimal("2050"),
                basis="DESIGN",
            ),
        }
        b.table(
            v.headers(["Sl.", "Equation", "Existing chainage", "Design chainage", "Remark"]),
            [
                [
                    "1",
                    "Existing 2+000 equals design 2+050",
                    existing,
                    design,
                    "Design chainage is 50 m ahead of existing chainage",
                ]
            ],
            [22, 160, 90, 90, 149.28],
            anchors=stations,
        )

        b.heading("A.2 Structures on the existing road", 11)
        rows: list[list[str]] = []
        anchors: dict[tuple[int, int], AnchorSpec] = {}
        ordered = v.order(sorted(self.truth.structures, key=lambda s: s.design_chainage_m))
        for index, structure in enumerate(ordered):
            literal = v.chainage(structure.existing_chainage_m)
            rows.append([str(index + 1), structure.key, structure.kind, literal, ""])
            if structure.key in {"BR-01", "BR-02"} or structure.key == self.truth.plan.basis_key:
                anchors[(index, 3)] = AnchorSpec(
                    "STRUCTURE",
                    structure.key,
                    "chainage",
                    literal,
                    value_decimal=structure.existing_chainage_m,
                    unit="m",
                    chainage_m=structure.existing_chainage_m,
                    basis="EXISTING",
                )
        b.table(
            v.headers(["Sl.", "Structure", "Type", "Existing chainage (km+m)", "Remark"]),
            rows,
            [22, 90, 80, 130, 189.28],
            anchors=anchors,
        )
        b.note("Existing chainages are not design chainages; see Annexure-I for the equation.")


class ScheduleB(_Renderer):
    """Schedule B: proposed works, with header variants across pages."""

    HEADER_A: ClassVar[list[str]] = [
        "Sl.",
        "Type",
        "Description",
        "Chainage (km+m)",
        "Span arrangement",
        "Carriageway (m)",
        "Deck width (m)",
        "Skew",
    ]
    HEADER_B: ClassVar[list[str]] = [
        "Sl.",
        "Type",
        "Description",
        "Ch. (m)",
        "Spans",
        "CW (m)",
        "DW (m)",
        "Skew",
    ]
    WIDTHS: ClassVar[list[float]] = [22, 50, 150, 64, 70, 58, 52, 45.28]

    def __init__(self, truth: ProjectTruth, variant: Variant = CANONICAL) -> None:
        super().__init__(D.SCH_B, "Schedule B - Proposed works", truth, variant)

    def body(self, b: PdfBuilder) -> None:
        v = self.variant
        b.heading("Schedule B - Statement of proposed works")
        cover = {
            (0, 1): AnchorSpec(
                "PROJECT", "COVER", "project_identity", "NH-000 - Synthetic Corridor"
            ),
            (1, 1): AnchorSpec("PROJECT", "COVER", "package_name", self.truth.package_name),
            (2, 1): AnchorSpec("PROJECT", "COVER", "bid_date", BID_DATE_TEXT),
            (3, 1): AnchorSpec("PROJECT", "PROJECT", "chainage_limits", "0+000 to 12+000"),
            (4, 1): AnchorSpec(
                "PROJECT", "PROJECT", "structure_count", "25", value_decimal=Decimal(25)
            ),
        }
        b.table(
            None,
            [
                ["Project code", "NH-000 - Synthetic Corridor"],
                ["Package", self.truth.package_name],
                ["Bid date", BID_DATE_TEXT],
                ["Chainage limits", "0+000 to 12+000"],
                ["Structures proposed", "25"],
            ],
            [140, 371.28],
            anchors=cover,
        )
        b.paragraph(
            "All chainages in this schedule are design chainages. Structures are listed in "
            "order of chainage; span arrangements are written as number of spans times span."
        )

        structures = v.order(sorted(self.truth.structures, key=lambda s: s.design_chainage_m))
        half = (len(structures) + 1) // 2
        first, second = structures[:half], structures[half:]

        b.heading("B.1 Proposed structures", 11)
        rows: list[list[str]] = []
        anchors: dict[tuple[int, int], AnchorSpec] = {}
        for index, structure in enumerate(first):
            rows.append(self._structure_row(index, structure))
            anchors.update(self._structure_anchors(structure, index))
        b.table(v.headers(self.HEADER_A), rows, self.WIDTHS, anchors=anchors)

        b.page_break()
        b.heading("B.1 Proposed structures (continued)", 11)
        rows = []
        anchors = {}
        for index, structure in enumerate(second):
            rows.append(self._structure_row(index, structure))
            anchors.update(self._structure_anchors(structure, index))
        b.table(v.headers(self.HEADER_B), rows, self.WIDTHS, anchors=anchors)
        b.note("Header spelling varies between pages of the issued schedule; see the cover note.")
        b.note(
            "Deck width includes footways and crash barriers; carriageway width is the paved width."
        )


class ScheduleC(_Renderer):
    """Schedule C: facilities, including an explicit NIL table (hard negative H06)."""

    def __init__(self, truth: ProjectTruth, variant: Variant = CANONICAL) -> None:
        super().__init__(D.SCH_C, "Schedule C - Facilities", truth, variant)

    def body(self, b: PdfBuilder) -> None:
        v = self.variant
        b.heading("Schedule C - Facilities proposed")
        rows: list[list[str]] = []
        anchors: dict[tuple[int, int], AnchorSpec] = {}
        for index, facility in enumerate(v.order(list(self.truth.facilities))):
            literal = v.chainage(facility.chainage_m)
            rows.append([str(index + 1), facility.kind, facility.description, literal, ""])
            anchors[(index, 3)] = AnchorSpec(
                "FACILITY",
                facility.key,
                "facility_location",
                literal,
                value_decimal=facility.chainage_m,
                unit="m",
                chainage_m=facility.chainage_m,
            )
            anchors[(index, 2)] = AnchorSpec(
                "FACILITY",
                facility.key,
                "facility_description",
                facility.description,
            )
        b.table(
            v.headers(["Sl.", "Type", "Description", "Chainage (km+m)", "Remark"]),
            rows,
            [22, 70, 190, 90, 139.28],
            anchors=anchors,
        )

        b.heading("C.2 Truck parking facilities", 11)
        b.paragraph(
            "The reach provides no truck parking bay. The table below is an explicit NIL statement."
        )
        b.table(
            ["Proposal", "Provision", "Remark"],
            [["Truck parking bays", "Nil", "No provision in this reach (NIL table)"]],
            [130, 70, 311.28],
            anchors={
                (0, 1): AnchorSpec(
                    "FACILITY",
                    "NIL-TABLE",
                    "facility_list",
                    "Nil",
                    empty_state="NIL",
                ),
            },
        )


class ScheduleD(_Renderer):
    """Schedule D: standards and deviations (hard negatives H05 and H07)."""

    def __init__(self, truth: ProjectTruth, variant: Variant = CANONICAL) -> None:
        super().__init__(D.SCH_D, "Schedule D - Standards and deviations", truth, variant)

    def body(self, b: PdfBuilder) -> None:
        b.heading("Schedule D - Standards and deviations")
        b.paragraph(
            "Deviations listed here are specific to this project and override the general "
            "standard for the reach named. Edition citations are those in force at the bid date."
        )
        rows: list[list[str]] = []
        anchors: dict[tuple[int, int], AnchorSpec] = {}
        for index, deviation in enumerate(self.truth.deviations):
            citation = f"{deviation.provision}-{deviation.edition}"
            rows.append(
                [
                    deviation.key,
                    deviation.subject,
                    citation,
                    deviation.standard_value,
                    deviation.adopted_value,
                    deviation.note,
                ]
            )
            anchors[(index, 2)] = AnchorSpec(
                "DEVIATION",
                deviation.key,
                "edition_citation",
                citation,
            )
            anchors[(index, 4)] = AnchorSpec(
                "DEVIATION",
                deviation.key,
                "adopted_value",
                deviation.adopted_value,
            )
        anchors[(0, 4)] = AnchorSpec(
            "DEVIATION",
            "DEV-01",
            "shoulder_width",
            "1.20 m",
            value_decimal=Decimal("1.20"),
            unit="m",
        )
        b.table(
            ["Sl.", "Subject", "Provision (edition)", "Standard", "Adopted", "Remark"],
            rows,
            [46, 150, 105, 55, 100, 55.28],
            anchors=anchors,
        )
        b.note("DEV-01: shoulder width 1.20 m on BR-03 approaches, approved for this reach.")
        b.note("DEV-02: concrete grade M35 with waterproofing, approved for minor bridges.")
        b.note("IRC:112-2011 is the edition in force at the bid date and governs this design.")


class TcsSchedule(_Renderer):
    """Traffic control section intervals, with a seeded gap and overlap (D18)."""

    def __init__(self, truth: ProjectTruth, variant: Variant = CANONICAL) -> None:
        super().__init__(D.TCS, "Traffic control section schedule", truth, variant)

    def body(self, b: PdfBuilder) -> None:
        v = self.variant
        b.heading("Traffic control sections - surface intervals")
        rows: list[list[str]] = []
        anchors: dict[tuple[int, int], AnchorSpec] = {}
        for index, interval in enumerate(self.truth.tcs_intervals):
            start = v.chainage(interval.start_m)
            end = v.chainage(interval.end_m)
            length = interval.end_m - interval.start_m
            rows.append([interval.key, start, end, _fmt(length), interval.surface])
            anchors[(index, 1)] = AnchorSpec(
                "TCS",
                interval.key,
                "tcs_from",
                start,
                value_decimal=interval.start_m,
                unit="m",
                chainage_m=interval.start_m,
            )
            anchors[(index, 2)] = AnchorSpec(
                "TCS",
                interval.key,
                "tcs_to",
                end,
                value_decimal=interval.end_m,
                unit="m",
                chainage_m=interval.end_m,
            )
        b.table(
            v.headers(["Sl.", "From (km+m)", "To (km+m)", "Length (m)", "Surface"]),
            rows,
            [60, 90, 90, 80, 191.28],
            anchors=anchors,
            align_right={3},
        )
        b.note(
            "Intervals are inclusive of their start chainage and exclusive of their end chainage."
        )


class Report(_Renderer):
    """DPR report extract: identity, summary, Chapter 6 structures and cost summary."""

    def __init__(self, truth: ProjectTruth, variant: Variant = CANONICAL) -> None:
        super().__init__(D.REPORT, "DPR Volume I - Report (extract)", truth, variant)
        plan = truth.plan
        self.printed_total = plan.printed_pages
        self.page_offset_from = plan.page_gap + 1
        self.page_offset = 1
        self.footer_specs = {
            plan.page_gap: AnchorSpec(
                "DOCUMENT",
                f"PAGE-{plan.page_gap:02d}",
                "page_number",
                f"Page {plan.page_gap} of {plan.printed_pages}",
            ),
            plan.page_gap + 1: AnchorSpec(
                "DOCUMENT",
                f"PAGE-{plan.page_gap + 1:02d}",
                "page_number",
                f"Page {plan.page_gap + 2} of {plan.printed_pages}",
            ),
        }

    def body(self, b: PdfBuilder) -> None:
        plan = self.truth.plan
        identity = f"{plan.report_code} - {plan.report_name}"
        figures = money(plan.cost_figures)
        length_km = plan.report_length_km
        b.heading("Detailed project report - Volume I")
        b.spacer(6)
        b.table(
            None,
            [
                ["Project code", identity],
                ["Package", "Bypass and widening, Package I"],
                ["Bid date", BID_DATE_TEXT],
                ["Report revision", REVISION],
                ["Prepared by", "Synthetic Consultants Pvt Ltd (test fixture)"],
            ],
            [140, 371.28],
            anchors={
                (0, 1): AnchorSpec(
                    "PROJECT",
                    "COVER",
                    "project_identity",
                    identity,
                ),
            },
        )
        b.paragraph(
            "This is an extract of Volume I. Sheets are numbered as issued; sheet 8 of the "
            "original volume is not part of this extract."
        )

        b.page_break()
        b.heading("Contents")
        for line in (
            "Chapter 1 - Project summary",
            "Chapter 2 - Existing site facts",
            "Chapter 6 - Structures",
            "Chapter 7 - Cost summary",
        ):
            b.paragraph(line)

        b.page_break()
        b.heading("Chapter 1 - Project summary")
        b.table(
            None,
            [
                ["Project length (km)", length_km],
                ["Total structures", str(plan.report_structure_count)],
                ["Estimated cost (Rs.)", figures],
                ["Estimated cost in words", plan.cost_words],
            ],
            [180, 331.28],
            anchors={
                (0, 1): AnchorSpec(
                    "PROJECT",
                    "SUMMARY",
                    "project_length_km",
                    length_km,
                    value_decimal=Decimal(length_km),
                    unit="km",
                ),
                (1, 1): AnchorSpec(
                    "PROJECT",
                    "SUMMARY",
                    "structure_count",
                    str(plan.report_structure_count),
                    value_decimal=Decimal(plan.report_structure_count),
                ),
                (2, 1): AnchorSpec(
                    "COST",
                    "COST",
                    "cost_in_figures",
                    figures,
                    value_decimal=plan.cost_figures,
                    unit="INR",
                ),
                (3, 1): AnchorSpec(
                    "COST",
                    "COST",
                    "cost_in_words",
                    plan.cost_words,
                ),
            },
        )
        b.paragraph(
            "The project provides for widening of the existing two-lane carriageway to four "
            "lanes, with reconstruction of structures and improvement of junctions."
        )
        b.note("Chainages in this report are design chainages unless stated otherwise.")

        b.page_break()
        b.heading("Chapter 2 - Existing site facts")
        b.paragraph(
            "Existing chainages are measured along the existing road. A station equation at "
            "existing 2+000 equates to design 2+050, a difference of 50 m."
        )

        b.page_break()
        b.heading("Chapter 6 - Structures")
        b.table(
            ["Item", "Value"],
            [["Structures proposed", "25"]],
            [200, CONTENT_W - 200],
            anchors={
                (0, 1): AnchorSpec(
                    "DOCUMENT",
                    "TABLE6",
                    "structure_count",
                    "25",
                    value_decimal=Decimal(25),
                ),
            },
        )
        rows, anchors = self._structure_table(start=0, count=13)
        b.table(self.variant.headers(ScheduleB.HEADER_A), rows, ScheduleB.WIDTHS, anchors=anchors)

        b.page_break()
        b.heading("Chapter 6 - Structures (continued)")
        b.spacer(18)
        rows, anchors = self._structure_table(start=13, count=12)
        b.table(self.variant.headers(ScheduleB.HEADER_A), rows, ScheduleB.WIDTHS, anchors=anchors)

        b.page_break()
        b.heading("Chapter 6 - Design standards")
        b.table(
            ["Parameter", "Standard", "Remark"],
            [
                [
                    "Concrete road bridges",
                    f"IRC:112-{plan.report_edition_year}",
                    "Design of concrete road bridges",
                ]
            ],
            [150, 130, 231.28],
            anchors={
                (0, 1): AnchorSpec(
                    "STANDARD",
                    "CH6",
                    "edition_citation",
                    f"IRC:112-{plan.report_edition_year}",
                ),
            },
        )
        b.paragraph(
            "Span arrangements are stated as the number of spans and the clear span length. "
            "Deck width includes footways; carriageway width is the paved width."
        )

        b.page_break()
        b.heading("Chapter 7 - Cost summary")
        b.paragraph(
            f"The estimated cost is Rs. {money(plan.cost_figures)} ({plan.cost_words}). "
            "Item rates are given in the cost workbook issued with this report."
        )

    def _structure_table(
        self, start: int, count: int
    ) -> tuple[list[list[str]], dict[tuple[int, int], AnchorSpec]]:
        """Report Table 6.1: omits one scheduled structure, adds a report-only one."""
        plan = self.truth.plan
        entries: list[tuple[Decimal, Structure | None]] = [
            (structure.design_chainage_m, structure)
            for structure in self.truth.structures
            if structure.key != plan.missing_key
        ]
        entries.append((plan.extra_chainage_m, None))
        ordered = self.variant.order(sorted(entries, key=lambda item: item[0]))

        rows: list[list[str]] = []
        anchors: dict[tuple[int, int], AnchorSpec] = {}
        for row, (_chainage, structure) in enumerate(ordered[start : start + count]):
            if structure is None:
                # The extra structure exists only in the report (D09).
                chainage_m = plan.extra_chainage_m
                cells = [
                    "BRIDGE",
                    f"{plan.extra_key} - Minor bridge over field channel",
                    self.variant.chainage(chainage_m),
                    "2 x 16 m",
                    "7.50",
                    "11.00",
                    "0°",
                ]
                anchors[(row, 3)] = AnchorSpec(
                    "STRUCTURE",
                    plan.extra_key,
                    "chainage",
                    self.variant.chainage(chainage_m),
                    value_decimal=chainage_m,
                    unit="m",
                    chainage_m=chainage_m,
                )
            else:
                cells, specs = self._report_cells(structure, row)
                anchors.update(specs)
            rows.append([str(start + row + 1), *cells])
        return rows, anchors

    def _report_cells(
        self, structure: Structure, row: int
    ) -> tuple[list[str], dict[tuple[int, int], AnchorSpec]]:
        """Cells for one report row, carrying the seeded drift away from Schedule B."""
        plan = self.truth.plan
        kind = structure.kind
        description = f"{structure.key} - {structure.name}"
        chainage = structure.design_chainage_m
        span = structure.span_arrangement
        carriageway = _fmt(structure.carriageway_m)
        deck = _fmt(structure.deck_width_m)
        skew = f"{structure.skew_deg:g}°"
        carriageway_value = structure.carriageway_m
        if structure.key == plan.basis_key:
            # D05: the report locates the structure by its existing chainage in a design table.
            chainage = structure.existing_chainage_m
        if structure.key == plan.transpose_key:
            # D03: transposed digits in the report table.
            chainage = plan.transposed_chainage_m
        if structure.key == plan.width_key:
            # D06: carriageway width drift.
            carriageway = _fmt(plan.drifted_carriageway_m)
            carriageway_value = plan.drifted_carriageway_m
        if structure.key == plan.span_key:
            # D06: span arrangement drift.
            span = plan.drifted_span
        cells = [
            kind,
            description,
            self.variant.chainage(chainage),
            span,
            carriageway,
            deck,
            skew,
        ]
        specs: dict[tuple[int, int], AnchorSpec] = {
            (row, 3): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "chainage",
                self.variant.chainage(chainage),
                value_decimal=chainage,
                unit="m",
                chainage_m=chainage,
            ),
            (row, 4): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "span_arrangement",
                span,
            ),
            (row, 5): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "carriageway_width",
                carriageway,
                value_decimal=carriageway_value,
                unit="m",
            ),
            (row, 6): AnchorSpec(
                "STRUCTURE",
                structure.key,
                "deck_width",
                deck,
                value_decimal=structure.deck_width_m,
                unit="m",
            ),
        }
        return cells, specs


class Drawing(_Renderer):
    """Drawing-lite general arrangement with vector callouts (COULD)."""

    def __init__(self, truth: ProjectTruth, variant: Variant = CANONICAL) -> None:
        super().__init__(D.DRAWING, "General arrangement - BR-04", truth, variant)

    def body(self, b: PdfBuilder) -> None:
        structure = self.truth.structure("BR-04")
        b.heading("General arrangement - BR-04")
        b.paragraph(
            "Schematic only. Dimensions are written values; no dimension is scaled from the "
            "drawing. All dimensions in metres."
        )
        b.spacer(150)
        c = b.canvas
        left = 60.0
        span = 440.0 / 4
        baseline = b.y + 120
        c.setLineWidth(0.8)
        c.setStrokeColorRGB(0, 0, 0)
        for index in range(4):
            x = left + index * span
            c.rect(x, baseline, span, 40, stroke=1, fill=0)
            c.setFont("Helvetica", 7)
            c.drawCentredString(x + span / 2, baseline + 18, f"SPAN {index + 1}")
            c.drawCentredString(x + span / 2, baseline - 12, "20.00")
            c.line(x, baseline - 6, x, baseline - 18)
        c.line(left, baseline - 6, left + 4 * span, baseline - 6)

        b.table(
            ["Callout", "Value", "Note"],
            [
                ["Number of spans", "4", "Clear span 20.00 each"],
                ["Carriageway width", "7.50", "Paved width between kerbs"],
                ["Deck width", "11.50", "Includes footways and barriers"],
                ["Skew angle", "0°", "Square crossing"],
            ],
            [140, 90, 281.28],
            anchors={
                (0, 1): AnchorSpec(
                    "STRUCTURE", "BR-04", "spans", "4", value_decimal=Decimal(4), unit="count"
                ),
                (1, 1): AnchorSpec(
                    "STRUCTURE",
                    "BR-04",
                    "carriageway_width",
                    "7.50",
                    value_decimal=structure.carriageway_m,
                    unit="m",
                ),
                (2, 1): AnchorSpec(
                    "STRUCTURE",
                    "BR-04",
                    "deck_width",
                    "11.50",
                    value_decimal=structure.deck_width_m,
                    unit="m",
                ),
            },
        )


def build_pdf_documents(truth: ProjectTruth, variant: Variant = CANONICAL) -> list[PdfDocument]:
    """All PDF documents of the package, in issue order."""
    return [
        ScheduleA(truth, variant),
        ScheduleB(truth, variant),
        ScheduleC(truth, variant),
        ScheduleD(truth, variant),
        TcsSchedule(truth, variant),
        Report(truth, variant),
        Drawing(truth, variant),
    ]
