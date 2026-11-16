"""Unit tests for pure chemistry recipe evaluation and rendering."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from edcraft_validator.domains.chemistry.balance import balance_equation
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryItemSpec,
    EquationTerm,
    NormalisedCoefficientsRecipe,
    PerturbCoefficient,
    ReactionSnapshot,
    ScaleBalanced,
    SkeletonCoefficients,
    StructuredEquation,
    SwapCoefficients,
    SwapSpecies,
)
from edcraft_validator.domains.chemistry.options import (
    Recipe,
    evaluate_recipe,
    format_equation,
    option_key,
    prove_option,
    render_stem,
    slot_index,
    structured_equation,
)
from tests.chemistry_helpers import reaction_snapshot

METHANE = "comb.methane"
PROPANE = "comb.propane"
HYDRATE = "hydrate.copper_sulfate"


def answer_recipe() -> NormalisedCoefficientsRecipe:
    return NormalisedCoefficientsRecipe(kind="normalised_coefficients")


def perturb(slot: str = "reactant:2", delta: int = 1) -> PerturbCoefficient:
    return PerturbCoefficient(
        kind="perturb_coefficient",
        slot=slot,
        delta=delta,
        misconception="unbalanced_element",
    )


EQUATION_RECIPES = [
    pytest.param(perturb, "ELEMENT_UNBALANCED", id="perturb"),
    pytest.param(
        lambda: ScaleBalanced(
            kind="scale_balanced", factor=2, misconception="non_reduced_coefficients"
        ),
        "NOT_REDUCED",
        id="scale",
    ),
    pytest.param(
        lambda: SkeletonCoefficients(
            kind="skeleton_coefficients", misconception="unbalanced_skeleton"
        ),
        "ELEMENT_UNBALANCED",
        id="skeleton",
    ),
    pytest.param(
        lambda: SwapCoefficients(
            kind="swap_coefficients",
            slot_a="reactant:1",
            slot_b="reactant:2",
            misconception="misassigned_coefficients",
        ),
        "ELEMENT_UNBALANCED",
        id="swap-coefficients",
    ),
    pytest.param(
        lambda: SwapSpecies(
            kind="swap_species", variant="O2_as_O", misconception="wrong_species"
        ),
        "SPECIES_CHANGED",
        id="swap-species",
    ),
]


@pytest.mark.parametrize("reaction_id", [METHANE, PROPANE])
@pytest.mark.parametrize(("make_recipe", "code"), EQUATION_RECIPES)
def test_every_equation_recipe_is_a_wrong_option(
    reaction_id: str, make_recipe: Callable[[], Recipe], code: str
) -> None:
    reaction = reaction_snapshot(reaction_id)
    key = balance_equation(reaction.reactants, reaction.products).coefficients

    option = prove_option(make_recipe(), reaction, key, None)

    assert option.verdict == "wrong"
    assert option.reason["code"] == code


COEFFICIENT_RECIPES = [
    pytest.param(lambda: perturb("asked", 1), id="perturb"),
    pytest.param(
        lambda: ScaleBalanced(
            kind="scale_balanced", factor=2, misconception="non_reduced_coefficients"
        ),
        id="scale",
    ),
    pytest.param(
        lambda: SkeletonCoefficients(
            kind="skeleton_coefficients", misconception="unbalanced_skeleton"
        ),
        id="skeleton",
    ),
    pytest.param(
        lambda: SwapCoefficients(
            kind="swap_coefficients",
            slot_a="asked",
            slot_b="reactant:1",
            misconception="misassigned_coefficients",
        ),
        id="swap-coefficients",
    ),
]


@pytest.mark.parametrize("reaction_id", [METHANE, PROPANE])
@pytest.mark.parametrize("make_recipe", COEFFICIENT_RECIPES)
def test_every_coefficient_recipe_asks_for_a_different_number(
    reaction_id: str, make_recipe: Callable[[], Recipe]
) -> None:
    reaction = reaction_snapshot(reaction_id)
    key = balance_equation(reaction.reactants, reaction.products).coefficients
    asked_slot = "reactant:2"

    option = prove_option(make_recipe(), reaction, key, asked_slot)

    assert option.verdict == "wrong"
    assert option.reason == {
        "code": "COEFFICIENT_DIFFERS",
        "expected": key[1],
        "actual": option.value,
    }
    assert option.value != key[1]


@pytest.mark.parametrize("reaction_id", [METHANE, PROPANE])
@pytest.mark.parametrize("asked_slot", [None, "reactant:2"])
def test_answer_recipe_is_the_key(reaction_id: str, asked_slot: str | None) -> None:
    reaction = reaction_snapshot(reaction_id)
    key = balance_equation(reaction.reactants, reaction.products).coefficients

    option = evaluate_recipe(answer_recipe(), reaction, key, asked_slot)

    assert option.verdict == "key"
    assert option.coefficients == key
    if asked_slot is not None:
        assert option.value == key[slot_index(asked_slot, len(reaction.reactants))]


def test_species_change_names_the_expected_and_actual_formula() -> None:
    reaction = reaction_snapshot(METHANE)
    key = (1, 2, 1, 2)

    option = prove_option(
        SwapSpecies(
            kind="swap_species", variant="O2_as_O", misconception="wrong_species"
        ),
        reaction,
        key,
        None,
    )

    assert option.reason == {
        "code": "SPECIES_CHANGED",
        "slot": "reactant:2",
        "expected": "O2",
        "actual": "O",
    }


def test_unbalanced_element_reports_the_first_element_and_counts() -> None:
    reaction = reaction_snapshot(METHANE)

    option = prove_option(
        SkeletonCoefficients(
            kind="skeleton_coefficients", misconception="unbalanced_skeleton"
        ),
        reaction,
        (1, 2, 1, 2),
        None,
    )

    assert option.reason == {
        "code": "ELEMENT_UNBALANCED",
        "element": "H",
        "left": 4,
        "right": 2,
    }


def test_scaled_balance_is_rejected_as_not_reduced() -> None:
    reaction = reaction_snapshot(METHANE)

    option = prove_option(
        ScaleBalanced(
            kind="scale_balanced", factor=3, misconception="non_reduced_coefficients"
        ),
        reaction,
        (1, 2, 1, 2),
        None,
    )

    assert option.reason == {"code": "NOT_REDUCED", "divisor": 3}


def test_skeleton_that_is_already_balanced_is_the_correct_answer() -> None:
    reaction = reaction_snapshot("neutral.hcl_naoh")
    key = balance_equation(reaction.reactants, reaction.products).coefficients

    option = prove_option(
        SkeletonCoefficients(
            kind="skeleton_coefficients", misconception="unbalanced_skeleton"
        ),
        reaction,
        key,
        None,
    )

    assert key == (1, 1, 1, 1)
    assert option.verdict == "correct"
    assert option.reason == {}


def test_coefficient_below_one_is_unusable() -> None:
    reaction = reaction_snapshot(METHANE)

    option = prove_option(perturb("reactant:1", -1), reaction, (1, 2, 1, 2), None)

    assert option.verdict == "unusable"
    assert option.reason["code"] == "COEFFICIENT_UNUSABLE"
    assert option.coefficients is not None
    assert option.coefficients[0] == 0


def test_coefficient_above_ninety_nine_is_unusable() -> None:
    reaction = reaction_snapshot(METHANE)

    option = prove_option(
        ScaleBalanced(
            kind="scale_balanced", factor=2, misconception="non_reduced_coefficients"
        ),
        reaction,
        (1, 60, 1, 2),
        None,
    )

    assert option.verdict == "unusable"
    assert option.reason["code"] == "COEFFICIENT_UNUSABLE"


def test_duplicate_options_share_a_canonical_key_for_hydrate_spellings() -> None:
    canonical = reaction_snapshot(HYDRATE)
    dotted = ReactionSnapshot.model_validate(
        {
            **canonical.model_dump(),
            "reactants": ["CuSO4.5H2O"],
        }
    )
    key = balance_equation(canonical.reactants, canonical.products).coefficients

    first = evaluate_recipe(answer_recipe(), canonical, key, None)
    second = evaluate_recipe(answer_recipe(), dotted, key, None)

    assert first.coefficients == second.coefficients == (1, 1, 5)
    assert option_key(first) == option_key(second)


def test_duplicate_coefficient_options_share_their_value() -> None:
    reaction = reaction_snapshot(METHANE)
    key = (1, 2, 1, 2)

    first = prove_option(perturb("asked", 1), reaction, key, "reactant:1")
    second = prove_option(
        SwapCoefficients(
            kind="swap_coefficients",
            slot_a="reactant:1",
            slot_b="reactant:2",
            misconception="misassigned_coefficients",
        ),
        reaction,
        key,
        "reactant:1",
    )

    assert first.value == second.value == 2
    assert option_key(first) == option_key(second)


def test_format_equation_omits_unit_coefficients_and_uses_canonical_dots() -> None:
    assert (
        format_equation(["CH4", "O2"], ["CO2", "H2O"], [1, 2, 1, 2])
        == "CH4 + 2 O2 \u2192 CO2 + 2 H2O"
    )
    assert (
        format_equation(["CuSO4.5H2O"], ["CuSO4", "H2O"], [1, 1, 5])
        == "CuSO4\u00b75H2O \u2192 CuSO4 + 5 H2O"
    )
    assert (
        format_equation(["CH4", "O2"], ["CO2", "H2O"], [1, 1, 1, 1])
        == "CH4 + O2 \u2192 CO2 + H2O"
    )


def test_structured_equation_matches_the_rendered_string() -> None:
    structured = structured_equation(["CH4", "O2"], ["CO2", "H2O"], [1, 2, 1, 2])

    assert structured == StructuredEquation(
        reactants=[
            EquationTerm(coefficient=1, formula="CH4"),
            EquationTerm(coefficient=2, formula="O2"),
        ],
        products=[
            EquationTerm(coefficient=1, formula="CO2"),
            EquationTerm(coefficient=2, formula="H2O"),
        ],
    )


def equation_item_spec(lead_in: str | None) -> ChemistryItemSpec:
    return ChemistryItemSpec.model_validate(
        {
            "schema_version": "chem-balance/0.1",
            "family": "alkane_combustion",
            "parameters": [
                {"name": "reaction", "values": [METHANE]},
            ],
            "target": {"kind": "balanced_equation"},
            "lead_in": lead_in,
            "answer_recipe": {"kind": "normalised_coefficients"},
            "distractors": [
                {
                    "kind": "skeleton_coefficients",
                    "misconception": "unbalanced_skeleton",
                }
            ],
        }
    )


def coefficient_item_spec() -> ChemistryItemSpec:
    return ChemistryItemSpec.model_validate(
        {
            "schema_version": "chem-balance/0.1",
            "family": "alkane_combustion",
            "parameters": [
                {"name": "reaction", "values": [METHANE]},
                {"name": "species", "values": ["reactant:2"]},
            ],
            "target": {"kind": "coefficient"},
            "lead_in": None,
            "answer_recipe": {"kind": "normalised_coefficients"},
            "distractors": [
                {
                    "kind": "perturb_coefficient",
                    "slot": "asked",
                    "delta": 1,
                    "misconception": "unbalanced_element",
                }
            ],
        }
    )


def test_equation_stem_includes_the_lead_in_and_instruction() -> None:
    reaction = reaction_snapshot(METHANE)

    stem = render_stem(
        equation_item_spec("Balance this combustion reaction."), reaction, None
    )

    assert stem == (
        "Balance this combustion reaction. Balance the equation "
        "CH4 + O2 \u2192 CO2 + H2O. Use the smallest whole-number coefficients."
    )


def test_equation_stem_omits_a_missing_lead_in() -> None:
    reaction = reaction_snapshot(METHANE)

    stem = render_stem(equation_item_spec(None), reaction, None)

    assert stem.startswith("Balance the equation CH4 + O2")


def test_coefficient_stem_names_the_asked_species() -> None:
    reaction = reaction_snapshot(METHANE)

    stem = render_stem(coefficient_item_spec(), reaction, "reactant:2")

    assert stem == (
        "When the equation CH4 + O2 \u2192 CO2 + H2O is balanced using the smallest "
        "whole-number coefficients, what is the coefficient of O2?"
    )


@pytest.mark.parametrize(
    ("slot", "reactant_count", "expected"),
    [
        ("reactant:1", 2, 0),
        ("reactant:2", 2, 1),
        ("product:1", 2, 2),
        ("product:2", 3, 4),
    ],
)
def test_slot_index_maps_slots_onto_the_coefficient_vector(
    slot: str, reactant_count: int, expected: int
) -> None:
    assert slot_index(slot, reactant_count) == expected
