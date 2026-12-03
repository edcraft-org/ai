"""Frozen biology fixtures and the offline runner that checks them."""

from __future__ import annotations

from collections import Counter

import pytest

from scripts import evaluate_biology_fixtures as evaluation

FIXTURES = evaluation.load_fixtures()
FIXTURE_IDS = [fixture.id for fixture in FIXTURES]


@pytest.mark.parametrize("fixture", FIXTURES, ids=FIXTURE_IDS)
def test_fixture_matches_its_expectation(fixture):
    result = evaluation.evaluate_fixture(fixture)

    assert result.actual == fixture.expected, result.findings
    assert result.first_code == fixture.expected_code, result.codes
    assert result.matched, result.mismatch_reasons

    if fixture.expected == "pass":
        assert result.anchor is not None
        assert result.anchor["status"] == "passed", result.anchor["reasons"]
        assert result.anchor["mode"] == "anchors and identity parse-back, no model call"


def test_fixture_set_covers_the_declared_categories():
    assert len(FIXTURES) == 35
    counts = Counter(fixture.category for fixture in FIXTURES)
    assert counts == {
        "correct": 8,
        "incorrect": 6,
        "equivalent": 5,
        "unsupported": 6,
        "edge": 10,
    }
    assert len(set(FIXTURE_IDS)) == len(FIXTURES)
    assert all(fixture.schema_error is None for fixture in FIXTURES)
    assert all(fixture.template is not None for fixture in FIXTURES)

    expectations = Counter(fixture.expected for fixture in FIXTURES)
    assert expectations == {"pass": 16, "fail": 19}


def test_runner_reports_a_matched_fixture(tmp_path, capsys):
    fixture = evaluation.FIXTURES_DIR / "correct-conditioned.json"
    (tmp_path / fixture.name).write_bytes(fixture.read_bytes())
    assert evaluation.main(["--fixtures", str(tmp_path)]) == 0

    output = capsys.readouterr().out
    assert "fixtures=1 matched=1 mismatched=0" in output
    assert "anchors=1/1" in output
