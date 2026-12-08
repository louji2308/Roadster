"""Deterministic synthetic project truth for fixtures.

Everything here is invented for tests: no real project, place, organisation or sample
content. Values are ``Decimal`` throughout (AGENTS §2.2) and depend only on the seed.
The renderers print *statements about* this truth; the injected defects and the hard
negatives are declared in :mod:`roadster.synth.defects` and referenced by stable keys.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from decimal import Decimal

from roadster.synth.plan import DefectPlan, plan_for_seed

D0 = Decimal("0")
CENTS = Decimal("0.01")

#: Design chainage limits of the synthetic project (metres).
DESIGN_START_M = Decimal("0")
DESIGN_END_M = Decimal("12000")

#: Station equation in Schedule A Annex-I: existing 2+000 == design 2+050.
STATION_EQUATION_EXISTING_M = Decimal("2000")
STATION_EQUATION_DESIGN_M = Decimal("2050")
STATION_OFFSET_M = STATION_EQUATION_DESIGN_M - STATION_EQUATION_EXISTING_M

BID_DATE = "2019-03-15"


def q(value: str | Decimal) -> Decimal:
    """Parse a decimal quantity; fixtures never use ``float``."""
    return Decimal(str(value))


def chainage_text(metres: Decimal) -> str:
    """Render metres as ``km+m`` (e.g. 2550 -> ``2+550``); no float arithmetic."""
    metres = metres.quantize(CENTS)
    km = int(metres // 1000)
    rest = metres - Decimal(km) * 1000
    return f"{km}+{rest:06.3f}"


def parse_chainage(literal: str) -> Decimal:
    """Inverse of :func:`chainage_text`: ``2+550`` -> ``2550``."""
    km, _, rest = literal.partition("+")
    if not rest:
        raise ValueError(f"not a km+m chainage: {literal!r}")
    return Decimal(km) * 1000 + Decimal(rest)


def money(value: Decimal) -> str:
    """Indian grouping for amounts (digits only; grouping is cosmetic)."""
    value = value.quantize(CENTS)
    whole = int(value)
    paise = int((value - whole) * 100)
    text = str(whole)
    if len(text) > 3:
        head, tail = text[:-3], text[-3:]
        parts: list[str] = []
        while len(head) > 2:
            parts.insert(0, head[-2:])
            head = head[:-2]
        if head:
            parts.insert(0, head)
        text = ",".join(parts) + "," + tail
    return f"{text}.{paise:02d}"


@dataclass(frozen=True)
class Structure:
    key: str
    kind: str
    name: str
    design_chainage_m: Decimal
    span_arrangement: str
    spans: int
    span_length_m: Decimal
    carriageway_m: Decimal
    deck_width_m: Decimal
    skew_deg: Decimal

    @property
    def existing_chainage_m(self) -> Decimal:
        """Existing chainage via the Annex-I station equation (identity before 2+000)."""
        if self.design_chainage_m >= STATION_EQUATION_DESIGN_M:
            return self.design_chainage_m - STATION_OFFSET_M
        return self.design_chainage_m


@dataclass(frozen=True)
class Facility:
    key: str
    kind: str
    chainage_m: Decimal
    description: str


@dataclass(frozen=True)
class Deviation:
    key: str
    subject: str
    provision: str
    edition: str
    standard_value: str
    adopted_value: str
    note: str


@dataclass(frozen=True)
class TcsInterval:
    key: str
    start_m: Decimal
    end_m: Decimal
    surface: str


@dataclass(frozen=True)
class BoqLine:
    key: str
    description: str
    unit: str
    length_m: Decimal | None
    width_m: Decimal | None
    quantity: Decimal
    rate: Decimal
    amount: Decimal
    kind: str = "ITEM"  # ITEM | SUBTOTAL | CARRIED_FORWARD


@dataclass(frozen=True)
class CurvePoint:
    key: str
    station_m: Decimal
    radius_m: Decimal
    superelevation: str


@dataclass(frozen=True)
class ProjectTruth:
    seed: int
    plan: DefectPlan
    project_code: str
    project_name: str
    package_name: str
    district: str
    state: str
    report_total_length_km: str
    structures: tuple[Structure, ...]
    facilities: tuple[Facility, ...]
    deviations: tuple[Deviation, ...]
    tcs_intervals: tuple[TcsInterval, ...]
    boq_lines: tuple[BoqLine, ...]
    curve_points: tuple[CurvePoint, ...]
    report_chapter_title: str = "Chapter 6 - Structures"
    notes: tuple[str, ...] = field(default_factory=tuple)

    def structure(self, key: str) -> Structure:
        for item in self.structures:
            if item.key == key:
                return item
        raise KeyError(key)


#: 25 structures on a 12 km synthetic corridor. Chainages are spaced, not sorted by kind.
_STRUCTURE_ROWS: tuple[tuple[str, str, str, str, str, int, str, str, str, str], ...] = (
    (
        "CD-01",
        "CULVERT",
        "Box culvert, single cell",
        "1250",
        "1 x 1.5 m",
        1,
        "1.5",
        "7.5",
        "9.0",
        "0",
    ),
    ("VUP-01", "VUP", "Vehicular underpass", "1800", "1 x 12 m", 1, "12", "7.5", "12.0", "15"),
    (
        "BR-01",
        "BRIDGE",
        "Minor bridge over seasonal nala",
        "2550",
        "3 x 25 m",
        3,
        "25",
        "7.5",
        "12.0",
        "0",
    ),
    (
        "CD-02",
        "CULVERT",
        "Pipe culvert, twin row",
        "3300",
        "2 x 1.2 m",
        2,
        "1.2",
        "7.5",
        "8.0",
        "0",
    ),
    ("CD-03", "CULVERT", "Slab culvert", "4450", "1 x 3 m", 1, "3", "7.5", "9.0", "10"),
    ("BR-02", "BRIDGE", "Major bridge over river", "5200", "4 x 20 m", 4, "20", "7.5", "12.5", "0"),
    ("CD-04", "CULVERT", "Box culvert, double cell", "5900", "2 x 2 m", 2, "2", "7.5", "9.0", "0"),
    ("VUP-02", "VUP", "Vehicular underpass", "6100", "1 x 12 m", 1, "12", "7.5", "12.0", "20"),
    (
        "BR-03",
        "BRIDGE",
        "Minor bridge over canal",
        "6800",
        "3 x 16 m",
        3,
        "16",
        "7.5",
        "11.5",
        "25",
    ),
    ("CD-05", "CULVERT", "Box culvert, single cell", "7700", "1 x 2 m", 1, "2", "7.5", "9.0", "0"),
    (
        "CD-06",
        "CULVERT",
        "Pipe culvert, single row",
        "8600",
        "1 x 1.0 m",
        1,
        "1",
        "7.5",
        "8.0",
        "0",
    ),
    (
        "BR-04",
        "BRIDGE",
        "Minor bridge over irrigation channel",
        "9150",
        "4 x 20 m",
        4,
        "20",
        "7.5",
        "11.5",
        "0",
    ),
    ("CD-07", "CULVERT", "Slab culvert", "9700", "1 x 2.5 m", 1, "2.5", "7.5", "9.0", "5"),
    (
        "BR-05",
        "BRIDGE",
        "Major bridge over tributary",
        "10400",
        "5 x 25 m",
        5,
        "25",
        "7.5",
        "12.5",
        "0",
    ),
    (
        "CD-08",
        "CULVERT",
        "Box culvert, double cell",
        "10800",
        "2 x 1.5 m",
        2,
        "1.5",
        "7.5",
        "9.0",
        "0",
    ),
    (
        "ROB-01",
        "ROB",
        "Road overbridge at crossing",
        "11200",
        "1 x 30 m",
        1,
        "30",
        "7.5",
        "10.5",
        "30",
    ),
    (
        "CD-09",
        "CULVERT",
        "Pipe culvert, twin row",
        "11600",
        "2 x 1.2 m",
        2,
        "1.2",
        "7.5",
        "8.0",
        "0",
    ),
    (
        "FLY-01",
        "FLYOVER",
        "Vehicular flyover at junction",
        "12900",
        "6 x 30 m",
        6,
        "30",
        "7.5",
        "10.5",
        "0",
    ),
    ("CD-10", "CULVERT", "Slab culvert", "8400", "1 x 3 m", 1, "3", "7.5", "9.0", "0"),
    (
        "CD-11",
        "CULVERT",
        "Box culvert, single cell",
        "7200",
        "1 x 1.5 m",
        1,
        "1.5",
        "7.5",
        "9.0",
        "0",
    ),
    (
        "CD-12",
        "CULVERT",
        "Pipe culvert, single row",
        "6600",
        "1 x 1.0 m",
        1,
        "1",
        "7.5",
        "8.0",
        "0",
    ),
    (
        "BR-06",
        "BRIDGE",
        "Minor bridge over field drain",
        "4800",
        "2 x 12 m",
        2,
        "12",
        "7.5",
        "11.0",
        "0",
    ),
    ("CD-13", "CULVERT", "Box culvert, double cell", "3600", "2 x 2 m", 2, "2", "7.5", "9.0", "0"),
    ("CD-14", "CULVERT", "Slab culvert", "2400", "1 x 2.5 m", 1, "2.5", "7.5", "9.0", "0"),
    ("CD-15", "CULVERT", "Box culvert, single cell", "1500", "1 x 2 m", 1, "2", "7.5", "9.0", "0"),
)


def _structures() -> tuple[Structure, ...]:
    return tuple(
        Structure(
            key=key,
            kind=kind,
            name=name,
            design_chainage_m=q(chainage),
            span_arrangement=arrangement,
            spans=spans,
            span_length_m=q(span_length),
            carriageway_m=q(carriageway),
            deck_width_m=q(deck_width),
            skew_deg=q(skew),
        )
        for key, kind, name, chainage, arrangement, spans, span_length, carriageway, deck_width, skew in _STRUCTURE_ROWS
    )


def _boq_lines(plan: DefectPlan) -> tuple[BoqLine, ...]:
    """Cost workbook lines, including the seeded defects and the H03 decoy rows."""
    length = plan.boq_length_m
    width = plan.boq_width_m
    earthwork_qty = (length * width * q("0.30")).quantize(CENTS)
    gsb_qty = (length * width).quantize(CENTS)
    wmm_qty = plan.boq_area_quantity  # wrong: D14
    rcc_qty = plan.rcc_quantity
    rcc_rate = plan.rcc_rate
    rcc_amount_stated = plan.rcc_amount_stated  # digit swap from qty x rate -> D01
    duplicate_code = plan.boq_duplicate_item
    earthwork_amount = earthwork_qty * q("245.50")
    gsb_amount = gsb_qty * q("1180.00")
    wmm_amount = wmm_qty * q("1420.00")
    duplicate_amount = rcc_qty * rcc_rate
    component_total = (
        earthwork_amount + gsb_amount + wmm_amount + rcc_amount_stated + duplicate_amount
    )
    hardcoded_total = component_total + plan.subtotal_delta  # D17: above the components
    lines = [
        BoqLine(
            "EW-01",
            "Roadway excavation in ordinary soil",
            "CUM",
            length,
            width,
            earthwork_qty,
            q("245.50"),
            earthwork_amount,
        ),
        BoqLine(
            "GSB-01",
            "Granular sub-base, grading II",
            "SQM",
            length,
            width,
            gsb_qty,
            q("1180.00"),
            gsb_amount,
        ),
        BoqLine(
            plan.boq_area_item,
            "Wet mix macadam, 250 mm compacted",
            "SQM",
            length,
            width,
            wmm_qty,
            q("1420.00"),
            wmm_qty * q("1420.00"),
        ),
        BoqLine(
            duplicate_code,
            f"RCC M{duplicate_code.split('-M')[-1]} in bridge substructure",
            "CUM",
            None,
            None,
            rcc_qty,
            rcc_rate,
            rcc_amount_stated,
        ),
        BoqLine(
            duplicate_code,
            f"RCC M{duplicate_code.split('-M')[-1]} in bridge substructure",
            "CUM",
            None,
            None,
            rcc_qty,
            rcc_rate,
            duplicate_amount,
        ),
        # A zero-value duplicate preserves the unit conflict without double-counting
        # the same WMM item when downstream comparisons group by item code.
        BoqLine(
            plan.boq_area_item,
            "Wet mix macadam, 250 mm compacted",
            "CUM",
            None,
            None,
            D0,
            q("1420.00"),
            D0,
        ),
        BoqLine(
            "SUB-TOTAL",
            "Sub total of items above",
            "",
            None,
            None,
            D0,
            D0,
            hardcoded_total,
            kind="SUBTOTAL",
        ),
        BoqLine(
            "CARRIED-FWD",
            "Carried forward to summary",
            "",
            None,
            None,
            D0,
            D0,
            hardcoded_total,
            kind="CARRIED_FORWARD",
        ),
    ]
    return tuple(lines)


def _tcs_intervals(plan: DefectPlan) -> tuple[TcsInterval, ...]:
    """Traffic-control-section intervals with a seeded gap and overlap (D18)."""
    return (
        TcsInterval("TCS-01", q("0"), q("2000"), "Dense bituminous macadam"),
        TcsInterval("TCS-02", q("2000"), plan.tcs2_end_m, "Dense bituminous macadam"),
        # gap between TCS-02 and TCS-03
        TcsInterval("TCS-03", plan.tcs3_start_m, plan.tcs3_end_m, "Bituminous concrete"),
        # overlap between TCS-03 and TCS-04
        TcsInterval("TCS-04", plan.tcs4_start_m, plan.tcs4_end_m, "Bituminous concrete"),
        TcsInterval("TCS-05", plan.tcs4_end_m, q("12000"), "Stone matrix asphalt"),
    )


def _curve_points() -> tuple[CurvePoint, ...]:
    return (
        CurvePoint("C-01", q("1200"), q("480"), "4.0%"),
        CurvePoint("C-02", q("2750"), q("320"), "5.0%"),
        CurvePoint("C-03", q("4400"), q("610"), "3.5%"),
        CurvePoint("C-04", q("6250"), q("250"), "6.0%"),
        CurvePoint("C-05", q("8100"), q("410"), "4.5%"),
        CurvePoint("C-06", q("9950"), q("300"), "5.5%"),
        CurvePoint("C-07", q("11350"), q("520"), "4.0%"),
    )


def _deviations() -> tuple[Deviation, ...]:
    return (
        Deviation(
            "DEV-01",
            "Shoulder width on approaches to BR-03",
            "IRC:SP:73",
            "2015",
            "2.00 m",
            "1.20 m",
            "Schedule D deviation approved for constrained urban reach",
        ),
        Deviation(
            "DEV-02",
            "Concrete grade for bridge deck",
            "IRC:112",
            "2011",
            "M40",
            "M35 with waterproofing",
            "Schedule D deviation for low-traffic minor bridge",
        ),
    )


def _facilities() -> tuple[Facility, ...]:
    return (
        Facility("FAC-01", "LAYBY", q("3200"), "Truck lay-by, 30 m length"),
        Facility("FAC-02", "BUSBAY", q("6400"), "Bus bay with shelter"),
        Facility("FAC-03", "JUNCTION", q("9000"), "Junction improvement, 4-arm"),
    )


def _place(structure: Structure, plan: DefectPlan) -> Structure:
    """Move the plan's breach structure beyond the limits and keep FLY-01 inside them."""
    if structure.key == plan.outlier_key:
        return replace(structure, design_chainage_m=plan.outlier_chainage_m)
    if structure.key == "FLY-01" and plan.outlier_key != "FLY-01":
        return replace(structure, design_chainage_m=plan.flyover_chainage_m)
    return structure


def build_truth(seed: int) -> ProjectTruth:
    """Build the project truth for a seed.

    The seed picks the defect plan (:mod:`roadster.synth.plan`): which structure carries each
    defect and which values it uses. Seed 0 is the frozen demo plan, so it reproduces the
    committed fixture exactly.
    """
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise ValueError("seed must be a non-negative integer")
    suffixes = ("A", "B", "C", "D", "E", "F")
    suffix = suffixes[seed % len(suffixes)]
    base_structures = _structures()
    plan = plan_for_seed(
        seed,
        {item.key: (item.design_chainage_m, item.span_arrangement) for item in base_structures},
    )
    structures = tuple(_place(item, plan) for item in base_structures)
    notes = (
        f"Package suffix {suffix} chosen by seed {seed}.",
        "All content is invented for tests; it does not describe any real project.",
        "Report total length is deliberately inconsistent with the chainage limits (D20).",
    )
    return ProjectTruth(
        seed=seed,
        plan=plan,
        project_code="NH-000",
        project_name="Synthetic Corridor",
        package_name=f"Synthetic Corridor - Package {suffix}",
        district="Testpur",
        state="Teststate",
        report_total_length_km=plan.report_length_km,
        structures=structures,
        facilities=_facilities(),
        deviations=_deviations(),
        tcs_intervals=_tcs_intervals(plan),
        boq_lines=_boq_lines(plan),
        curve_points=_curve_points(),
        notes=notes,
    )


def split_for_seed(seed: int) -> str:
    """DP-16: train seeds 0-99, frozen test seeds 100-199, anything else is holdout."""
    if 0 <= seed <= 99:
        return "train"
    if 100 <= seed <= 199:
        return "test"
    return "holdout"
