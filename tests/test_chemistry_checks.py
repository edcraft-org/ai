"""Property-checked balance and option report tests for chemistry templates."""

from __future__ import annotations

from typing import Any

import pytest

from edcraft_validator.domains.chemistry.catalogue import load_catalogue
from edcraft_validator.domains.chemistry.checks import (
    MAX_ROWS,
    check_balance,
    check_options,
)
from edcraft_validator.validation.property_checks import PropertyCheckSettings
from tests.chemistry_helpers import build_chemistry_spec, catalogue_snapshot

PERTURB = {
    "kind": "perturb_coefficient",
    "slot": "reactant:2",
    "delta": 1,
    "misconception": "unbalanced_element",
}
SCALE = {
    "kind": "scale_balanced",
    "factor": 2,
    "misconception": "non_reduced_coefficients",
}
SWAP_COEFFICIENTS = {
    "kind": "swap_coefficients",
    "slot_a": "reactant:1",
    "slot_b": "reactant:2",
    "misconception": "misassigned_coefficients",
}
SKELETON = {
    "kind": "skeleton_coefficients",
    "misconception": "unbalanced_skeleton",
}
SWAP_SPECIES = {
    "kind": "swap_species",
    "variant": "O2_as_O",
    "misconception": "wrong_species",
}


def equation_spec() -> Any:
    return build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane", "comb.ethane"],
        distractors=[PERTURB, SCALE, SWAP_COEFFICIENTS, SKELETON, SWAP_SPECIES],
    )


def coefficient_spec() -> Any:
    return build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane", "comb.ethane"],
        target="coefficient",
        slots=["reactant:1", "reactant:2"],
        distractors=[
            {
                "kind": "perturb_coefficient",
                "slot": "asked",
                "delta": 1,
                "misconception": "unbalanced_element",
            },
            {
                "kind": "perturb_coefficient",
                "slot": "asked",
                "delta": 2,
                "misconception": "unbalanced_element",
            },
        ],
    )


def codes(report: dict[str, Any]) -> list[str]:
    return [finding["code"] for finding in report["findings"]]


def test_passing_equation_balances_the_whole_small_domain() -> None:
    report = check_balance(equation_spec())

    assert report["status"] == "passed"
    assert report["findings"] == []
    assert report["whole_domain"] is True
    assert report["declared_domain_size"] == 2
    assert report["examples_checked"] == 2
    assert report["execution_calls"] == report["examples_checked"] == 2
    assert report["catalogue_version"] == "chem-catalogue-2026.11-pilot.2"
    assert len(report["catalogue_sha256"]) == 64
    assert [row["reaction_id"] for row in report["rows"]] == [
        "comb.methane",
        "comb.ethane",
    ]
    assert report["rows"][0]["coefficients"] == [1, 2, 1, 2]
    assert report["rows"][0]["equation"] == "CH4 + 2 O2 \u2192 CO2 + 2 H2O"
    assert report["rows"][0]["nullity"] == 1
    assert report["rows"][0]["elements"] == ["C", "H", "O"]


def test_passing_option_grid_is_exhaustive_for_a_small_domain() -> None:
    report = check_options(equation_spec())

    assert report["status"] == "passed"
    assert report["whole_domain"] is True
    assert report["declared_domain_size"] == 2
    assert report["examples_checked"] == report["execution_calls"] == 2
    assert len(report["rows"]) == 2 * 6
    key_rows = [row for row in report["rows"] if row["option"] == 0]
    assert [row["verdict"] for row in key_rows] == ["key", "key"]
    assert {row["verdict"] for row in report["rows"] if row["option"]} == {"wrong"}


def test_passing_coefficient_grid_is_exhaustive_for_a_small_domain() -> None:
    report = check_options(coefficient_spec())

    assert report["status"] == "passed"
    assert report["whole_domain"] is True
    assert report["declared_domain_size"] == 4
    assert report["examples_checked"] == report["execution_calls"] == 4
    assert len(report["rows"]) == 4 * 3
    assert {row["asked_slot"] for row in report["rows"]} == {
        "reactant:1",
        "reactant:2",
    }


def test_tampered_snapshot_family_text_is_a_family_mismatch() -> None:
    snapshot = catalogue_snapshot("comb.methane")
    snapshot["family"]["description"] = "An alkane burns to make water."
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        distractors=[PERTURB],
        catalogue=snapshot,
    )

    report = check_balance(spec)

    assert report["status"] == "failed"
    assert codes(report) == ["CHEM_FAMILY_MISMATCH"]
    assert "comb.methane" not in report["findings"][0]["message"]


def test_tampered_snapshot_reaction_is_a_skeleton_mismatch() -> None:
    snapshot = catalogue_snapshot("comb.methane")
    snapshot["reactions"][0]["reactants"] = ["C2H6", "O2"]
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        distractors=[PERTURB],
        catalogue=snapshot,
    )

    report = check_balance(spec)

    assert report["status"] == "failed"
    assert codes(report) == ["CHEM_SKELETON_MISMATCH"]
    assert "comb.methane" in report["findings"][0]["message"]


def test_snapshot_reaction_missing_from_the_catalogue_is_unknown() -> None:
    snapshot = catalogue_snapshot("comb.methane")
    snapshot["reactions"][0]["id"] = "retired.methane"
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["retired.methane"],
        distractors=[PERTURB],
        catalogue=snapshot,
    )

    report = check_balance(spec)

    assert report["status"] == "failed"
    assert codes(report) == ["CHEM_CATALOGUE_UNKNOWN_REACTION"]
    assert "retired.methane" in report["findings"][0]["message"]


def test_an_invalid_snapshot_formula_reports_the_formula_code() -> None:
    snapshot = catalogue_snapshot("comb.methane")
    snapshot["reactions"][0]["reactants"] = ["Xx2", "O2"]
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        distractors=[PERTURB],
        catalogue=snapshot,
    )

    report = check_balance(spec)

    assert report["status"] == "failed"
    assert codes(report) == ["CHEM_FORMULA_UNKNOWN_ELEMENT"]
    assert "comb.methane" in report["findings"][0]["message"]


def test_a_recipe_that_is_correct_only_for_one_reaction_fails() -> None:
    """The skeleton of HCl + NaOH is already the reduced balance."""
    spec = build_chemistry_spec(
        "neutralisation",
        ["neutral.hcl_naoh", "neutral.h2so4_naoh"],
        distractors=[SKELETON],
    )

    report = check_options(spec)

    assert report["status"] == "failed"
    assert codes(report) == ["CHEM_DISTRACTOR_CORRECT"]
    assert "neutral.hcl_naoh" in report["findings"][0]["message"]
    assert "option 1" in report["findings"][0]["message"]


def test_a_perturbation_that_reaches_zero_is_unusable() -> None:
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        distractors=[
            {
                "kind": "perturb_coefficient",
                "slot": "reactant:1",
                "delta": -1,
                "misconception": "unbalanced_element",
            }
        ],
    )

    report = check_options(spec)

    assert report["status"] == "failed"
    assert codes(report) == ["CHEM_DISTRACTOR_UNUSABLE"]
    assert "comb.methane" in report["findings"][0]["message"]
    assert "option 1" in report["findings"][0]["message"]
    assert report["rows"][1]["rendered"] == "0 CH4 + 2 O2 \u2192 CO2 + 2 H2O"


def test_duplicate_distractors_fail_both_options() -> None:
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        distractors=[PERTURB, PERTURB],
    )

    report = check_options(spec)

    assert report["status"] == "failed"
    assert codes(report) == [
        "CHEM_DISTRACTOR_DUPLICATE",
        "CHEM_DISTRACTOR_DUPLICATE",
    ]
    assert "option 1" in report["findings"][0]["message"]
    assert "option 2" in report["findings"][1]["message"]


def test_budget_exhaustion_is_a_failed_report() -> None:
    report = check_options(
        equation_spec(), PropertyCheckSettings(max_execution_calls=1)
    )

    assert report["status"] == "failed"
    assert codes(report) == ["PROPERTY_CHECK_BUDGET_EXCEEDED"]
    assert report["execution_calls"] == 1
    assert report["examples_checked"] == 1
    assert report["whole_domain"] is True


def test_a_grid_beyond_the_example_budget_is_sampled() -> None:
    reaction_ids = [
        reaction.id
        for reaction in load_catalogue().reactions
        if reaction.family == "element_synthesis"
    ]
    spec = build_chemistry_spec(
        "element_synthesis",
        reaction_ids,
        target="coefficient",
        slots=["reactant:1", "reactant:2", "product:1"],
        distractors=[
            {
                "kind": "perturb_coefficient",
                "slot": "asked",
                "delta": 1,
                "misconception": "unbalanced_element",
            },
            {
                "kind": "perturb_coefficient",
                "slot": "asked",
                "delta": 2,
                "misconception": "unbalanced_element",
            },
        ],
    )

    report = check_options(spec)

    assert report["status"] == "passed"
    assert report["declared_domain_size"] == len(reaction_ids) * 3
    assert report["declared_domain_size"] > report["max_examples"]
    assert report["whole_domain"] is False
    assert report["examples_checked"] <= report["max_examples"]
    assert report["execution_calls"] == report["examples_checked"]
    assert report["rows_truncated"] is True
    assert len(report["rows"]) == MAX_ROWS


@pytest.mark.parametrize(
    ("check", "expected_rows"),
    [(check_balance, 2), (check_options, 12)],
)
def test_report_rows_are_bounded(check: Any, expected_rows: int) -> None:
    report = check(equation_spec())

    assert report["status"] == "passed"
    assert len(report["rows"]) == expected_rows
    assert report["rows_truncated"] is False
