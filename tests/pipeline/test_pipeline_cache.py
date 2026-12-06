from __future__ import annotations

from pathlib import Path

from roadster.pipeline.cache import StepCache, key_for, read_json, write_json


def test_key_for_is_stable_and_sensitive_to_parts() -> None:
    assert key_for("extract", "1", ["a"]) == key_for("extract", "1", ["a"])
    assert key_for("extract", "1", ["a"]) != key_for("extract", "2", ["a"])


def test_step_is_cached_until_key_or_output_changes(tmp_path: Path) -> None:
    output = tmp_path / "claims.json"
    write_json(output, {"n": 1})
    cache = StepCache(tmp_path)
    assert not cache.cached("extract", "k1", output)

    cache.record("extract", "k1", output)
    assert cache.cached("extract", "k1", output)
    assert not cache.cached("extract", "k2", output)

    write_json(output, {"n": 2})
    assert not cache.cached("extract", "k1", output)


def test_cache_state_survives_reopening(tmp_path: Path) -> None:
    output = tmp_path / "candidates.json"
    write_json(output, [])
    StepCache(tmp_path).record("engines", "k", output)
    assert StepCache(tmp_path).cached("engines", "k", output)
    assert read_json(tmp_path / "run.json")["engines"]["key"] == "k"


def test_unchecked_output_is_cached_on_key_alone(tmp_path: Path) -> None:
    output = tmp_path / "ledger.sqlite"
    output.write_bytes(b"first")
    cache = StepCache(tmp_path)
    cache.record("ledger", "k", output, check_content=False)
    output.write_bytes(b"changed")
    assert cache.cached("ledger", "k", output, check_content=False)
    output.unlink()
    assert not cache.cached("ledger", "k", output, check_content=False)
