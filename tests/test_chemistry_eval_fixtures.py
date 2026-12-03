"""Frozen chemistry fixtures and the offline runner that checks them."""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import replace
from pathlib import Path

import pytest

from edcraft_validator.domains.chemistry.catalogue import load_catalogue
from scripts import evaluate_chemistry_fixtures as evaluation

FIXTURES = evaluation.load_fixtures()
FIXTURE_IDS = [fixture.id for fixture in FIXTURES]


@pytest.mark.parametrize("fixture", FIXTURES, ids=FIXTURE_IDS)
def test_fixture_matches_its_expectation(fixture):
    result = evaluation.evaluate_fixture(fixture)

    assert result.actual == fixture.expected, result.findings
    if fixture.expected_code is not None:
        assert fixture.expected_code in result.codes, result.codes
    assert result.matched, result.mismatch_reasons

    if result.actual == "pass":
        assert result.determinism is not None
        assert result.determinism["identical"] is True
        assert result.determinism["no_external_calls"] is True
        assert result.determinism["external_calls"] == []
        assert result.determinism["error"] is None


def test_fixture_set_covers_the_declared_categories_and_targets():
    assert len(FIXTURES) >= 24
    counts = Counter(fixture.category for fixture in FIXTURES)
    assert counts["correct"] >= 10
    assert counts["incorrect"] >= 5
    assert counts["equivalent"] >= 3
    assert counts["unsupported"] >= 5
    assert counts["edge"] >= 4
    assert len(set(FIXTURE_IDS)) == len(FIXTURES)
    assert all(fixture.schema_error is None for fixture in FIXTURES)

    families = {family.id for family in load_catalogue().families}
    correct_items = [
        fixture.item
        for fixture in FIXTURES
        if fixture.category == "correct" and fixture.item is not None
    ]
    equation_families = {
        item.family for item in correct_items if item.target.kind == "balanced_equation"
    }
    coefficient_items = [
        item for item in correct_items if item.target.kind == "coefficient"
    ]
    assert equation_families == families
    assert len(coefficient_items) >= 2
    assert len({item.family for item in coefficient_items}) >= 2

    unsupported = [fixture for fixture in FIXTURES if fixture.category == "unsupported"]
    assert all(fixture.kind == "equation" for fixture in unsupported)
    assert {
        "CHEM_FORMULA_CHARGE",
        "CHEM_FORMULA_STATE_SYMBOL",
        "CHEM_FORMULA_ELECTRON",
        "CHEM_AMBIGUOUS_BALANCE",
        "CHEM_NO_BALANCE",
        "CHEM_FORMULA_ISOTOPE",
    } <= {fixture.expected_code for fixture in unsupported}

    edge_kinds = {
        (fixture.kind, fixture.expected_code)
        for fixture in FIXTURES
        if fixture.category == "edge"
    }
    assert ("template", "CHEM_DISTRACTOR_CORRECT") in edge_kinds
    assert ("template", "CHEM_DISTRACTOR_UNUSABLE") in edge_kinds
    assert ("equation", "CHEM_COEFFICIENT_LIMIT") in edge_kinds
    assert ("template", None) in edge_kinds


def test_sampled_coefficient_grid_records_partial_coverage():
    fixture = next(
        fixture for fixture in FIXTURES if fixture.id == "edge-sampled-coefficient-grid"
    )
    result = evaluation.evaluate_fixture(fixture)

    assert result.actual == "pass"
    assert result.declared_domain_size == 45
    assert result.declared_domain_size > evaluation.SETTINGS.max_examples
    assert result.checks["options"]["whole_domain"] is False
    assert 0 < result.examples_checked <= evaluation.SETTINGS.max_examples


def test_tampered_and_spelled_snapshots_use_their_embedded_catalogue():
    tampered = next(
        fixture for fixture in FIXTURES if fixture.id == "incorrect-tampered-snapshot"
    )
    spelled = next(
        fixture
        for fixture in FIXTURES
        if fixture.id == "equivalent-hydrate-dot-spelling"
    )

    assert tampered.catalogue_override is not None
    assert tampered.spec is not None
    assert tampered.spec.catalogue.reactions[0].products == ["CO", "H2O"]
    assert spelled.catalogue_override is not None
    assert spelled.spec is not None
    assert spelled.spec.catalogue.reactions[0].reactants == ["CuSO4.5H2O"]


def test_summary_counts_outcomes_and_lists_every_mismatch(tmp_path):
    passing = next(fixture for fixture in FIXTURES if fixture.expected == "pass")
    rejecting = next(fixture for fixture in FIXTURES if fixture.expected == "reject")
    good = evaluation.evaluate_fixture(passing)
    bad = replace(
        evaluation.evaluate_fixture(rejecting),
        actual="pass",
        matched=False,
        mismatch_reasons=["expected reject, observed pass"],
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
            "kind": rejecting.kind,
            "expected": rejecting.expected,
            "actual": "pass",
            "expected_code": rejecting.expected_code,
            "codes": bad.codes,
            "reasons": ["expected reject, observed pass"],
        }
    ]

    records = [json.loads(line) for line in output.read_text().splitlines()]
    assert [record["id"] for record in records] == [passing.id, rejecting.id]
    summary_path = tmp_path / "records.summary.json"
    assert json.loads(summary_path.read_text()) == summary


def test_main_returns_nonzero_when_a_fixture_mismatches(monkeypatch):
    monkeypatch.setattr(
        evaluation,
        "run",
        lambda fixtures_dir, output: {"mismatched": 1},
    )

    assert evaluation.main([]) == 1


def test_default_output_is_a_git_ignored_outputs_path():
    default = evaluation.DEFAULT_OUTPUT

    assert default.parts[0] == "outputs"
    ignored = (Path(__file__).resolve().parents[1] / ".gitignore").read_text()
    assert "outputs/" in ignored
