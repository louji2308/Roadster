"""Seed-driven defect plan: which entity carries each defect and which values it uses.

Seed 0 is the demo seed. Its plan is the frozen :data:`CANONICAL` constant, so
``build_package(0, ...)`` keeps reproducing the committed fixture byte for byte. Every other
seed draws one choice per defect from a SHA-256 stream keyed by the seed and the field name
(``sha256("roadster.synth.plan:<seed>:<field>")``), so a plan is deterministic, independent of
the Python ``random`` implementation, and different seeds move the defects to different
structures and change the injected numbers.

What the seed controls (one row per family; see :mod:`roadster.synth.defects` for evidence):

============================  =======================================================  ==========
Family                        Seeded choice                                            Values
============================  =======================================================  ==========
D01 line amount               duplicate BOQ item quantity and rate; stated amount      digit swap
D02 numerals vs words         report cost in figures and in words                      both
D03 chainage transposition    target structure; transposed chainage                     swapped
D04 outside project limits    target culvert; proposed chainage beyond 12+000           chainage
D05 basis mixing              target structure placed by its existing chainage           target
D06 attribute drift           target structure; carriageway width and span drift        values
D07 count mismatch            report summary structure count                           count
D08 missing structure         structure absent from the report table                    target
D09 extra structure           report-only structure and its chainage                    both
D10 edition citation          edition year cited by report Chapter 6                    year
D12 BOQ duplicate             duplicated item code                                      code
D13 BOQ unit error            item code billed in two units                             code
D14 BOQ quantity vs length    length and width of the area line                         values
D15 identity mismatch         report cover code and name                                both
D16 sheet gap / empty slide   footer gap page, printed total, empty slide index         pages
D17 workbook error / override error-cell item code; subtotal override delta               code/value
D18 TCS gap and overlap       gap reach and overlap reach boundaries                    metres
D19 KMZ marker spacing        target structure and marker offset                        both
D20 derivation chain          report total length                                       km
============================  =======================================================  ==========

The hard negatives (H01-H07) stay where they are: they are the same trap for every seed.
"""

from __future__ import annotations

import hashlib
from dataclasses import dataclass
from decimal import Decimal

__all__ = ["CANONICAL", "DefectPlan", "plan_for_seed"]

#: Design chainage limits (metres), mirrored from ``roadster.synth.model``.
LIMIT_END_M = Decimal("12000")
#: The Annex-I station equation: existing 2+000 equals design 2+050.
STATION_EQUATION_DESIGN_M = Decimal("2050")

#: Values the seeded choices may take. Every pool keeps the defect detectable.
OUTLIER_CHAINAGES = tuple(Decimal(text) for text in ("12150", "12350", "12600", "12900", "13200"))
#: For seeds other than the demo, FLY-01 sits inside the limits so only one structure breaches them.
INTERIOR_FLYOVER_CHAINAGES = tuple(Decimal(text) for text in ("11350", "11500", "11750", "11950"))
EXTRA_CHAINAGES = tuple(Decimal(text) for text in ("4700", "6500", "8900", "10350"))
EXTRA_KEYS = ("BR-07", "BR-08", "BR-09")
WIDTH_DRIFTS = tuple(Decimal(text) for text in ("8.50", "9.50", "10.50", "11.00"))
MARKER_OFFSETS = tuple(Decimal(text) for text in ("50", "60", "75", "100"))
COST_FIGURES = tuple(Decimal(text) for text in ("25000000", "38000000", "42000000", "57500000"))
REPORT_LENGTHS = ("11.500", "12.250", "12.350", "12.500", "12.750")
EDITION_YEARS = ("1998", "2005", "2016", "2020", "2025")
REPORT_CODES = ("NH-031", "NH-048", "NH-052", "NH-064")
REPORT_NAMES = (
    "Bypur-Ganjpur Bypass",
    "Ganjpur-Nasirabad Bypass",
    "Sitapur-Rampur Link",
    "Testpur-Bypur Bypass",
)
BOQ_LENGTHS = tuple(Decimal(text) for text in ("1000.00", "1250.00", "1500.00", "1750.00"))
BOQ_WIDTHS = tuple(Decimal(text) for text in ("7.00", "7.50", "8.00"))
RCC_QUANTITIES = tuple(Decimal(text) for text in ("420.00", "450.00", "486.00", "520.00"))
RCC_RATES = tuple(Decimal(text) for text in ("8500.00", "8950.00", "9400.00", "9750.00"))
SUBTOTAL_DELTAS = tuple(Decimal(text) for text in ("100.00", "150.00", "250.00", "400.00"))
GAP_STARTS = tuple(Decimal(text) for text in ("4000", "4500", "5000", "5500"))
GAP_SIZES = tuple(Decimal(text) for text in ("300", "500", "700"))
TCS_SPANS = tuple(Decimal(text) for text in ("2200", "2500", "2800"))
TCS_OVERLAPS = tuple(Decimal(text) for text in ("300", "500", "700"))
PAGE_GAPS = (3, 4, 5, 6, 7)
PRINTED_TOTALS = (18, 22, 26)
EMPTY_SLIDES = (2, 3, 4, 5, 6)


@dataclass(frozen=True)
class DefectPlan:
    """One seed's placements and injected values. Frozen so a plan cannot drift mid-build."""

    seed: int
    # D04 / D03 / D05 / D06 placements
    outlier_key: str
    outlier_chainage_m: Decimal
    flyover_chainage_m: Decimal
    transpose_key: str
    transpose_schedule_m: Decimal
    transposed_chainage_m: Decimal
    basis_key: str
    basis_existing_m: Decimal
    width_key: str
    drifted_carriageway_m: Decimal
    span_key: str
    span_schedule: str
    drifted_span: str
    # D07 / D08 / D09 / D15
    report_structure_count: int
    missing_key: str
    extra_key: str
    extra_chainage_m: Decimal
    report_code: str
    report_name: str
    # D10 / D16 / D19
    report_edition_year: str
    page_gap: int
    printed_pages: int
    empty_slide: int
    marker_key: str
    marker_schedule_m: Decimal
    marker_offset_m: Decimal
    # D01 / D12 / D13 / D14 / D17 values
    boq_area_item: str
    boq_duplicate_item: str
    boq_error_item: str
    boq_length_m: Decimal
    boq_width_m: Decimal
    boq_area_quantity: Decimal
    rcc_quantity: Decimal
    rcc_rate: Decimal
    rcc_amount_stated: Decimal
    subtotal_delta: Decimal
    # D02 / D18 / D20 values
    cost_figures: Decimal
    cost_words: str
    tcs2_end_m: Decimal
    tcs3_start_m: Decimal
    tcs3_end_m: Decimal
    tcs4_start_m: Decimal
    tcs4_end_m: Decimal
    report_length_km: str


#: The demo plan. Every field reproduces the values the generator had before seeding.
CANONICAL = DefectPlan(
    seed=0,
    outlier_key="FLY-01",
    outlier_chainage_m=Decimal("12900"),
    flyover_chainage_m=Decimal("12900"),
    transpose_key="BR-03",
    transpose_schedule_m=Decimal("6800"),
    transposed_chainage_m=Decimal("8600"),
    basis_key="BR-02",
    basis_existing_m=Decimal("5150"),
    width_key="BR-03",
    drifted_carriageway_m=Decimal("10.50"),
    span_key="BR-04",
    span_schedule="4 x 20 m",
    drifted_span="5 x 20 m",
    report_structure_count=24,
    missing_key="CD-04",
    extra_key="BR-07",
    extra_chainage_m=Decimal("6500"),
    report_code="NH-048",
    report_name="Testpur-Bypur Bypass",
    report_edition_year="2020",
    page_gap=7,
    printed_pages=18,
    empty_slide=4,
    marker_key="BR-02",
    marker_schedule_m=Decimal("5200"),
    marker_offset_m=Decimal("50"),
    boq_area_item="WMM-01",
    boq_duplicate_item="RCC-M30",
    boq_error_item="DR-01",
    boq_length_m=Decimal("1250.00"),
    boq_width_m=Decimal("7.50"),
    boq_area_quantity=Decimal("9000.00"),
    rcc_quantity=Decimal("486.00"),
    rcc_rate=Decimal("8950.00"),
    rcc_amount_stated=Decimal("4394700.00"),
    subtotal_delta=Decimal("100.00"),
    cost_figures=Decimal("38000000.00"),
    cost_words="Rupees Three Crore Fifty Lakh only",
    tcs2_end_m=Decimal("4500"),
    tcs3_start_m=Decimal("5000"),
    tcs3_end_m=Decimal("7500"),
    tcs4_start_m=Decimal("7000"),
    tcs4_end_m=Decimal("9000"),
    report_length_km="12.500",
)

_CENTS = Decimal("0.01")

_DIGIT_WORDS = (
    "Zero",
    "One",
    "Two",
    "Three",
    "Four",
    "Five",
    "Six",
    "Seven",
    "Eight",
    "Nine",
    "Ten",
    "Eleven",
    "Twelve",
    "Thirteen",
    "Fourteen",
    "Fifteen",
    "Sixteen",
    "Seventeen",
    "Eighteen",
    "Nineteen",
)
_TENS_WORDS = (
    "",
    "",
    "Twenty",
    "Thirty",
    "Forty",
    "Fifty",
    "Sixty",
    "Seventy",
    "Eighty",
    "Ninety",
)


def _pick[T](seed: int, field: str, pool: tuple[T, ...]) -> T:
    if not pool:  # pragma: no cover - every pool is a non-empty constant
        raise ValueError(f"empty pool for {field}")
    digest = hashlib.sha256(f"roadster.synth.plan:{seed}:{field}".encode()).digest()
    return pool[int.from_bytes(digest[:8], "big") % len(pool)]


def _pick_unused(seed: int, field: str, pool: tuple[str, ...], used: set[str]) -> str:
    remaining = tuple(item for item in pool if item not in used)
    if not remaining:
        raise ValueError(f"all candidates for {field} are already used")
    return str(_pick(seed, field, remaining))


def _swap_first_two_digits(metres: Decimal) -> Decimal:
    """Swap the first two digits of a whole-metre chainage; digit multiset is preserved."""
    digits = list(str(int(metres)))
    if len(digits) < 2 or digits[0] == digits[1]:
        raise ValueError(f"chainage {metres} has no transposable first two digits")
    digits[0], digits[1] = digits[1], digits[0]
    return Decimal("".join(digits))


def _swapped_amount(amount: Decimal) -> Decimal:
    """Return the same digits in a different order so the printed amount is wrong.

    Adjacent positions from the third digit onward are tried first so the swap never moves a
    leading zero in front of the number (which would also change the digit count).
    """
    digits = list(str(int(amount)))
    order = [2, 3, 1, 4, 0, *range(5, len(digits) - 1)]
    for index in order:
        if index + 1 < len(digits) and digits[index] != digits[index + 1]:
            digits[index], digits[index + 1] = digits[index + 1], digits[index]
            return Decimal("".join(digits))
    raise ValueError(
        f"amount {amount} has no two adjacent different digits to swap"
    )  # pragma: no cover


def _under_hundred(value: int) -> str:
    if value < 20:
        return _DIGIT_WORDS[value]
    tens, ones = divmod(value, 10)
    return _TENS_WORDS[tens] + (f" {_DIGIT_WORDS[ones]}" if ones else "")


def _three_digit_words(value: int) -> str:
    hundreds, rest = divmod(value, 100)
    parts = []
    if hundreds:
        parts.append(f"{_DIGIT_WORDS[hundreds]} Hundred")
    if rest:
        parts.append(_under_hundred(rest))
    return " ".join(parts)


def amount_words(value: Decimal) -> str:
    """Indian-system words for a whole-rupee amount (crore, lakh, thousand, hundred)."""
    whole = int(value)
    crore, whole = divmod(whole, 10_000_000)
    lakh, whole = divmod(whole, 100_000)
    thousand, rest = divmod(whole, 1_000)
    parts = []
    if crore:
        parts.append(f"{_under_hundred(crore)} Crore")
    if lakh:
        parts.append(f"{_under_hundred(lakh)} Lakh")
    if thousand:
        parts.append(f"{_under_hundred(thousand)} Thousand")
    if rest:
        parts.append(_three_digit_words(rest))
    return " ".join(parts)


def _transposable(chainage_m: Decimal) -> bool:
    digits = str(int(chainage_m))
    return len(digits) == 4 and digits[0] != digits[1] and chainage_m <= LIMIT_END_M


def plan_for_seed(seed: int, structures: dict[str, tuple[Decimal, str]]) -> DefectPlan:
    """Derive the plan for ``seed`` from the canonical structure table.

    ``structures`` maps entity key to ``(design chainage, span arrangement)`` and is used to
    filter the placement pools so every chosen target can actually carry the defect.
    """
    if seed == 0:
        return CANONICAL

    keys = tuple(sorted(structures))
    # FLY-01 is the only structure relocated by the outlier/flyover rule, so no other defect
    # may use its base chainage.
    placeable = tuple(key for key in keys if key != "FLY-01")
    transpose_pool = tuple(key for key in placeable if _transposable(structures[key][0]))
    basis_pool = tuple(
        key
        for key in placeable
        if key != "BR-01" and structures[key][0] >= STATION_EQUATION_DESIGN_M
    )
    outlier_pool = tuple(key for key in keys if key.startswith("CD-"))
    if not (transpose_pool and basis_pool and outlier_pool):  # pragma: no cover - fixed table
        raise ValueError("structure table cannot host the seeded defect placements")

    used: set[str] = set()
    outlier_key = _pick_unused(seed, "outlier", outlier_pool, used)
    used.add(outlier_key)
    transpose_key = _pick_unused(seed, "transpose", transpose_pool, used)
    used.add(transpose_key)
    basis_key = _pick_unused(seed, "basis", basis_pool, used)
    used.add(basis_key)
    width_key = _pick_unused(seed, "width", placeable, used)
    used.add(width_key)
    span_key = _pick_unused(seed, "span", placeable, used)
    used.add(span_key)
    marker_key = _pick_unused(seed, "marker", placeable, used)
    used.add(marker_key)
    missing_key = _pick_unused(seed, "missing", placeable, used)
    used.add(missing_key)

    length = _pick(seed, "boq_length", BOQ_LENGTHS)
    width = _pick(seed, "boq_width", BOQ_WIDTHS)
    assert isinstance(length, Decimal) and isinstance(width, Decimal)
    area_quantity = (length * (width - Decimal("0.30"))).quantize(_CENTS)
    rcc_quantity = _pick(seed, "rcc_quantity", RCC_QUANTITIES)
    rcc_rate = _pick(seed, "rcc_rate", RCC_RATES)
    assert isinstance(rcc_quantity, Decimal) and isinstance(rcc_rate, Decimal)
    cost_figures = _pick(seed, "cost_figures", COST_FIGURES)
    assert isinstance(cost_figures, Decimal)

    gap_start = _pick(seed, "tcs_gap_start", GAP_STARTS)
    gap_size = _pick(seed, "tcs_gap_size", GAP_SIZES)
    tcs_span = _pick(seed, "tcs_span", TCS_SPANS)
    tcs_overlap = _pick(seed, "tcs_overlap", TCS_OVERLAPS)
    assert isinstance(gap_start, Decimal) and isinstance(gap_size, Decimal)
    assert isinstance(tcs_span, Decimal) and isinstance(tcs_overlap, Decimal)
    tcs3_end = gap_start + tcs_span
    tcs4_start = tcs3_end - tcs_overlap

    return DefectPlan(
        seed=seed,
        outlier_key=outlier_key,
        outlier_chainage_m=_pick(seed, "outlier_chainage", OUTLIER_CHAINAGES),
        flyover_chainage_m=_pick(seed, "flyover_chainage", INTERIOR_FLYOVER_CHAINAGES),
        transpose_key=transpose_key,
        transpose_schedule_m=structures[transpose_key][0],
        transposed_chainage_m=_swap_first_two_digits(structures[transpose_key][0]),
        basis_key=basis_key,
        basis_existing_m=structures[basis_key][0] - Decimal("50"),
        width_key=width_key,
        drifted_carriageway_m=_pick(seed, "width_drift", WIDTH_DRIFTS),
        span_key=span_key,
        span_schedule=structures[span_key][1],
        drifted_span=_span_drift(structures[span_key][1]),
        report_structure_count=25 - int(_pick(seed, "count_offset", (1, 2))),
        missing_key=missing_key,
        extra_key=str(_pick(seed, "extra_key", EXTRA_KEYS)),
        extra_chainage_m=_pick(seed, "extra_chainage", EXTRA_CHAINAGES),
        report_code=str(_pick(seed, "report_code", REPORT_CODES)),
        report_name=str(_pick(seed, "report_name", REPORT_NAMES)),
        report_edition_year=str(_pick(seed, "edition_year", EDITION_YEARS)),
        page_gap=int(_pick(seed, "page_gap", PAGE_GAPS)),
        printed_pages=int(_pick(seed, "printed_pages", PRINTED_TOTALS)),
        empty_slide=int(_pick(seed, "empty_slide", EMPTY_SLIDES)),
        marker_key=marker_key,
        marker_schedule_m=structures[marker_key][0],
        marker_offset_m=_pick(seed, "marker_offset", MARKER_OFFSETS),
        boq_area_item="WMM-01",
        boq_duplicate_item=str(_pick(seed, "duplicate_item", ("RCC-M30", "RCC-M35", "RCC-M40"))),
        boq_error_item=str(_pick(seed, "error_item", ("DR-01", "DR-02", "DR-03"))),
        boq_length_m=length,
        boq_width_m=width,
        boq_area_quantity=area_quantity,
        rcc_quantity=rcc_quantity,
        rcc_rate=rcc_rate,
        rcc_amount_stated=_swapped_amount((rcc_quantity * rcc_rate).quantize(_CENTS)),
        subtotal_delta=_pick(seed, "subtotal_delta", SUBTOTAL_DELTAS),
        cost_figures=cost_figures,
        cost_words=f"Rupees {amount_words(cost_figures - Decimal('3000000'))} only",
        tcs2_end_m=gap_start - gap_size,
        tcs3_start_m=gap_start,
        tcs3_end_m=tcs3_end,
        tcs4_start_m=tcs4_start,
        tcs4_end_m=tcs4_start + Decimal("2000"),
        report_length_km=str(_pick(seed, "report_length", REPORT_LENGTHS)),
    )


def _span_drift(arrangement: str) -> str:
    """Add one span to an ``n x L m`` arrangement, keeping the printed format."""
    spans, _, rest = arrangement.partition(" x ")
    if not rest.endswith(" m"):
        raise ValueError(f"unexpected span arrangement: {arrangement!r}")
    return f"{int(spans) + 1} x {rest}"
