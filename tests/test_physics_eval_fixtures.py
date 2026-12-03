"""Frozen physics fixtures and the offline runner that checks them."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace

import pytest

from scripts import evaluate_physics_fixtures as evaluation

FIXTURES = evaluation.load_fixtures()
FIXTURE_IDS = [fixture.id for fixture in FIXTURES]
EXPECTED_CATEGORY_COUNTS = {
    "correct": 6,
    "incorrect": 6,
    "equivalent": 3,
    "unsupported": 5,
    "edge": 8,
}


@pytest.mark.parametrize("fixture", FIXTURES, ids=FIXTURE_IDS)
def test_fixture_matches_its_expectation(fixture):
    result = evaluation.evaluate_fixture(fixture)

    assert result.matched, result.mismatch_reasons
    assert result.actual["schema"] == fixture.expected["schema"]
    if fixture.expected["schema"] == "schema_rejected":
        assert fixture.template is None
        assert fixture.schema_error is not None
        assert fixture.expected["message_contains"] in fixture.schema_error
        assert result.codes["schema"] == ["SCHEMA_INVALID"]
    else:
        assert fixture.template is not None
        for name, wanted in fixture.expected["tools"].items():
            observed = result.actual["tools"][name]
            assert observed["status"] == wanted["status"]
            for code in wanted["codes"]:
                assert code in observed["codes"]


def test_fixture_set_covers_the_declared_categories_and_counts():
    assert len(FIXTURES) == 28
    counts = Counter(fixture.category for fixture in FIXTURES)
    assert dict(counts) == EXPECTED_CATEGORY_COUNTS
    assert len(set(FIXTURE_IDS)) == len(FIXTURES)
    assert all(fixture.description for fixture in FIXTURES)

    accepted = [
        fixture for fixture in FIXTURES if fixture.expected["schema"] == "accepted"
    ]
    rejected = [
        fixture
        for fixture in FIXTURES
        if fixture.expected["schema"] == "schema_rejected"
    ]
    assert len(accepted) + len(rejected) == len(FIXTURES)
    assert all(
        set(fixture.expected["tools"]) == set(evaluation.TOOL_NAMES)
        for fixture in accepted
    )
    assert all(fixture.expected["message_contains"] for fixture in rejected)


def test_equal_expectations_cover_targets_and_answer_forms():
    templates = [
        fixture.template for fixture in FIXTURES if fixture.template is not None
    ]
    assert templates

    shapes = {
        (template.body.target, template.body.answer_form) for template in templates
    }
    assert {
        ("acceleration", "magnitude_and_direction"),
        ("acceleration", "signed_component"),
        ("net_force", "magnitude_and_direction"),
        ("net_force", "signed_component"),
        ("mass", "magnitude"),
        ("missing_force", "magnitude"),
    } <= shapes


def test_failed_fixtures_name_the_specific_checker_codes():
    expected_codes = {
        "PHYSICS_ANSWER_MISMATCH",
        "PHYSICS_DIMENSION_MISMATCH",
        "DISTRACTOR_EQUALS_KEY",
        "DISTRACTOR_DUPLICATE",
        "PHYSICS_CONTRADICTORY_ASSUMPTIONS",
        "PHYSICS_ANSWER_NOT_EXACT",
        "LITERAL_NUMBER_IN_TEXT",
        "FIDELITY_MISMATCH",
    }
    observed_codes = {
        code
        for fixture in FIXTURES
        if fixture.expected["schema"] == "accepted"
        for entry in fixture.expected["tools"].values()
        for code in entry["codes"]
    }
    assert expected_codes <= observed_codes


def test_text_that_fails_the_anchors_also_fails_the_identity_parse_back():
    fixture = next(
        item for item in FIXTURES if item.id == "unsupported-literal-number-in-stem"
    )
    result = evaluation.evaluate_fixture(fixture)
    observed = result.actual["tools"][evaluation.PHYSICS_FIDELITY_TOOL]

    assert observed == {"status": "failed", "codes": ["FIDELITY_MISMATCH"]}
    assert fixture.expected["tools"][evaluation.PHYSICS_FIDELITY_TOOL] == observed


def test_large_domain_is_sampled_rather_than_swept():
    fixture = next(item for item in FIXTURES if item.id == "edge-large-sampled-domain")
    result = evaluation.evaluate_fixture(fixture)

    assert result.details["item"]["whole_domain"] is False
    assert result.details["item"]["declared_domain_size"] > 32
    assert result.matched


def test_a_changed_expectation_is_a_mismatch():
    fixture = next(item for item in FIXTURES if item.id == "correct-mass-magnitude")
    expected = {
        **fixture.expected,
        "tools": {
            **fixture.expected["tools"],
            evaluation.PHYSICS_ITEM_TOOL: {"status": "failed", "codes": ["WRONG"]},
        },
    }

    result = evaluation.evaluate_fixture(replace(fixture, expected=expected))

    assert result.matched is False
    assert any("physics_verify_item" in reason for reason in result.mismatch_reasons)


def test_a_changed_schema_message_is_a_mismatch():
    fixture = next(
        item for item in FIXTURES if item.id == "unsupported-mass-unit-grams"
    )
    expected = {**fixture.expected, "message_contains": "not the real message"}

    result = evaluation.evaluate_fixture(replace(fixture, expected=expected))

    assert result.matched is False
    assert any("message containing" in reason for reason in result.mismatch_reasons)


def test_summary_counts_outcomes_and_lists_every_mismatch(tmp_path):
    passing = next(
        fixture for fixture in FIXTURES if fixture.id == "correct-mass-magnitude"
    )
    rejecting = next(
        fixture for fixture in FIXTURES if fixture.id == "incorrect-inverted-ratio-key"
    )
    good = evaluation.evaluate_fixture(passing)
    bad = replace(
        evaluation.evaluate_fixture(rejecting),
        actual={"schema": "accepted", "tools": {}},
        matched=False,
        mismatch_reasons=["expected a failed item check, observed a pass"],
    )

    output = tmp_path / "records.jsonl"
    summary = evaluation.write_results([good, bad], output)

    assert summary["fixture_count"] == 2
    assert summary["matched"] == 1
    assert summary["mismatched"] == 1
    assert summary["mismatches"] == [
        {
            "id": rejecting.id,
            "category": rejecting.category,
            "expected": rejecting.expected,
            "actual": {"schema": "accepted", "tools": {}},
            "reasons": ["expected a failed item check, observed a pass"],
        }
    ]

    records = [json.loads(line) for line in output.read_text().splitlines()]
    assert [record["id"] for record in records] == [passing.id, rejecting.id]
    summary_path = tmp_path / "records.summary.json"
    assert json.loads(summary_path.read_text()) == summary


def test_header_rejects_an_unknown_category(tmp_path):
    payload = json.loads(
        (evaluation.FIXTURES_DIR / "correct-mass-magnitude.json").read_text()
    )
    payload["category"] = "tricky"
    payload["id"] = "bad-category"
    path = tmp_path / "bad-category.json"
    path.write_text(json.dumps(payload))

    with pytest.raises(ValueError, match="unknown category"):
        evaluation.load_fixture(path)


def test_main_returns_nonzero_when_a_fixture_mismatches(monkeypatch):
    monkeypatch.setattr(
        evaluation,
        "run",
        lambda fixtures_dir, output: {"mismatched": 1},
    )

    assert evaluation.main([]) == 1
