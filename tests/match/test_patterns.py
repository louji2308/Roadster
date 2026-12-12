from __future__ import annotations

from pathlib import Path

import pytest
from roadster.match.patterns import PatternError, load_patterns, pattern

TESTED_IDS = {
    "cost_in_figures_label",
    "cost_in_words_label",
    "design_chainage_phrase",
    "chainage_limits_label",
    "structure_count_label",
    "edition_citation_irc",
    "span_arrangement_header",
    "carriageway_width_header",
    "structure_code_prefix",
    "schedule_chainage_header",
    "schedule_count_header",
    "project_length_prose",
    "design_speed_prose",
    "chainage_limits_prose",
    "structure_count_prose",
    "lanes_prose",
    "nh_number_identity",
    "section_name_identity",
}


def test_cost_in_figures_label_matches_only_the_figures_label() -> None:
    assert pattern("cost_in_figures_label").test("Estimated Cost (Rs.)") is not None
    assert pattern("cost_in_figures_label").test("Estimated cost in words") is None


def test_cost_in_words_label_matches_only_the_words_label() -> None:
    assert pattern("cost_in_words_label").test("Estimated cost in words") is not None
    assert pattern("cost_in_words_label").test("Estimated cost (Rs.)") is None


def test_design_chainage_phrase_matches_the_sentence_anywhere_in_the_page() -> None:
    assert (
        pattern("design_chainage_phrase").test(
            "note: all chainages in this schedule are design chainages."
        )
        is not None
    )
    assert pattern("design_chainage_phrase").test("chainages are existing chainages") is None


def test_chainage_limits_label_matches_the_whole_label_only() -> None:
    assert pattern("chainage_limits_label").test("Chainage limits") is not None
    assert pattern("chainage_limits_label").test("Chainage limits from the survey") is None


def test_structure_count_label_matches_the_two_count_labels() -> None:
    assert pattern("structure_count_label").test("Structures proposed") is not None
    assert pattern("structure_count_label").test("Total structures") is not None
    assert pattern("structure_count_label").test("Structures existing") is None


def test_edition_citation_irc_matches_a_code_with_colon_and_year() -> None:
    assert pattern("edition_citation_irc").test("IRC:SP:13-2015") is not None
    assert pattern("edition_citation_irc").test("IRC 13 of 2015") is None


def test_span_arrangement_header_matches_a_leading_span_label() -> None:
    assert pattern("span_arrangement_header").test("span arrangement (m)") is not None
    assert pattern("span_arrangement_header").test("length of span") is None


def test_carriageway_width_header_matches_leading_carriageway_labels() -> None:
    assert pattern("carriageway_width_header").test("carriageway width (m)") is not None
    assert pattern("carriageway_width_header").test("cw (m)") is not None
    assert pattern("carriageway_width_header").test("width of road") is None


def test_structure_code_prefix_captures_the_code_at_the_start() -> None:
    match = pattern("structure_code_prefix").test("BR-02 Minor bridge")
    assert match is not None
    assert match.group(1) == "BR-02"
    assert pattern("structure_code_prefix").test("Bridge BR-02") is None
    assert pattern("structure_code_prefix").test("br-02 minor bridge") is None


def test_schedule_chainage_header_matches_the_chainage_word() -> None:
    assert pattern("schedule_chainage_header").test("Ch. (km)") is not None
    assert pattern("schedule_chainage_header").test("Chainage") is not None
    assert pattern("schedule_chainage_header").test("Length (m)") is None


def test_schedule_count_header_matches_a_count_word() -> None:
    assert pattern("schedule_count_header").test("Sl. No.") is not None
    assert pattern("schedule_count_header").test("Description") is None


def test_project_length_prose_reads_the_stated_length_and_not_the_km_form() -> None:
    match = pattern("project_length_prose").test("Project length 12.5 km")
    assert match is not None
    assert match.group("value") == "12.5 km"
    assert pattern("project_length_prose").test("Project length (km) 12.5") is None
    assert pattern("project_length_prose").test("Road length 12.5 km") is None
    connective = pattern("project_length_prose").test("The project length is 12.5 km")
    assert connective is not None
    assert connective.group("value") == "12.5 km"


def test_design_speed_prose_reads_the_stated_speed() -> None:
    match = pattern("design_speed_prose").test("Design speed 100 kmph")
    assert match is not None
    assert match.group("value") == "100 kmph"
    assert pattern("design_speed_prose").test("Design capacity 1000 PCU") is None


def test_chainage_limits_prose_reads_a_span_after_the_label() -> None:
    match = pattern("chainage_limits_prose").test("Chainage limits 0+000 to 12+500")
    assert match is not None
    assert match.group("value") == "0+000 to 12+500"
    match = pattern("chainage_limits_prose").test("from chainage 0+000 to 12+500")
    assert match is not None
    assert match.group("value") == "0+000 to 12+500"
    assert pattern("chainage_limits_prose").test("Chainage survey was done in 2024") is None


def test_structure_count_prose_reads_the_stated_count() -> None:
    match = pattern("structure_count_prose").test("Total structures 4")
    assert match is not None
    assert match.group("value") == "4"
    assert pattern("structure_count_prose").test("Total length 4 km") is None


def test_lanes_prose_reads_the_stated_lane_count() -> None:
    match = pattern("lanes_prose").test("Lanes 4")
    assert match is not None
    assert match.group("value") == "4"
    assert pattern("lanes_prose").test("Two-lane carriageway") is None


def test_registry_patterns_are_exactly_the_tested_ids() -> None:
    assert set(load_patterns()) == TESTED_IDS


def test_unknown_pattern_id_fails_loudly() -> None:
    with pytest.raises(PatternError, match="unknown extraction pattern"):
        pattern("no_such_pattern")


def test_duplicate_pattern_id_is_rejected(tmp_path: Path) -> None:
    source = tmp_path / "patterns.yaml"
    source.write_text(
        "patterns:\n"
        "  - id: dup\n    purpose: one\n    pattern: 'a'\n    mode: search\n"
        "  - id: dup\n    purpose: two\n    pattern: 'b'\n    mode: search\n",
        encoding="utf-8",
    )
    with pytest.raises(PatternError, match="duplicate pattern id"):
        load_patterns(source)
