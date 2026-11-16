"""Regression tests for adversarial findings against the chemistry checker.

Each test reproduces one confirmed counterexample from the adversarial review
recorded in the chemistry domain document, then asserts the fixed behaviour.
"""

from __future__ import annotations

from typing import Any

import pytest
from chemistry_helpers import build_chemistry_spec, catalogue_snapshot, snapshot_entry
from pydantic import ValidationError

from edcraft_validator.domains.chemistry.balance import balance_equation
from edcraft_validator.domains.chemistry.catalogue import ReactionEntry, SpeciesVariant
from edcraft_validator.domains.chemistry.checks import check_balance
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateContent,
    ReactionSnapshot,
    SwapSpecies,
)
from edcraft_validator.domains.chemistry.options import prove_option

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


def _methane_item(lead_in: str | None) -> dict[str, Any]:
    return {
        "schema_version": "chem-balance/0.1",
        "family": "alkane_combustion",
        "parameters": [{"name": "reaction", "values": ["comb.methane"]}],
        "target": {"kind": "balanced_equation"},
        "lead_in": lead_in,
        "answer_recipe": {"kind": "normalised_coefficients"},
        "distractors": [PERTURB, SCALE],
    }


def _oxygen_spelt_as(formula: str) -> dict[str, Any]:
    entry = snapshot_entry("comb.methane")
    entry["variants"]["O2_as_O"]["formula"] = formula
    return entry


# Finding 2: a variant with the same composition is not a wrong species.


def test_same_composition_variant_is_proved_correct_not_wrong() -> None:
    # Bypass validation to reach the proof with a tampered saved snapshot.
    entry = _oxygen_spelt_as("(O2)")
    entry["variants"] = {"O2_as_O": SpeciesVariant(slot="reactant:2", formula="(O2)")}
    reaction = ReactionSnapshot.model_construct(**entry)
    key = balance_equation(reaction.reactants, reaction.products).coefficients
    recipe = SwapSpecies(
        kind="swap_species", variant="O2_as_O", misconception="wrong_species"
    )

    option = prove_option(recipe, reaction, key, None)

    assert option.verdict == "correct"


def test_snapshot_rejects_a_variant_with_the_original_composition() -> None:
    with pytest.raises(ValidationError, match="composition"):
        ReactionSnapshot.model_validate(_oxygen_spelt_as("(O2)"))


def test_catalogue_entry_rejects_a_variant_with_the_original_composition() -> None:
    with pytest.raises(ValidationError, match="composition"):
        ReactionEntry.model_validate(_oxygen_spelt_as("(O2)"))


# Finding 3: the lead-in must not make claims about coefficients or answers.


@pytest.mark.parametrize(
    "lead_in",
    [
        "The oxygen coefficient is three.",
        "Select the equation with the largest coefficients.",
        "Twice as much oxygen is needed.",
        "Pick the correct answer.",
        "Keep the ratio simple.",
    ],
)
def test_lead_in_rejects_claims_about_coefficients_or_answers(lead_in: str) -> None:
    with pytest.raises(ValidationError, match="lead_in"):
        ChemistryTemplateContent.model_validate({"item": _methane_item(lead_in)})


# Finding 4: the claimed catalogue identity is compared, not echoed.


@pytest.mark.parametrize(
    ("field", "value"),
    [("catalogue_version", "made-up"), ("catalogue_sha256", "0" * 64)],
)
def test_balance_check_rejects_a_forged_catalogue_identity(
    field: str, value: str
) -> None:
    catalogue = catalogue_snapshot("comb.methane")
    catalogue[field] = value
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        distractors=[PERTURB],
        catalogue=catalogue,
    )

    report = check_balance(spec)

    assert report["status"] == "failed"
    assert "CHEM_CATALOGUE_MISMATCH" in {
        finding["code"] for finding in report["findings"]
    }


# Finding 5: ordinary acronyms are not formulas.


@pytest.mark.parametrize(
    "lead_in",
    ["Practise for your GCSE examination.", "Review the IUPAC convention."],
)
def test_lead_in_accepts_ordinary_acronyms(lead_in: str) -> None:
    content = ChemistryTemplateContent.model_validate({"item": _methane_item(lead_in)})

    assert content.item.lead_in == lead_in


@pytest.mark.parametrize("word", ["NaCl", "CO", "CH", "KBr"])
def test_lead_in_still_rejects_formula_words(word: str) -> None:
    with pytest.raises(ValidationError, match="chemical formulas"):
        ChemistryTemplateContent.model_validate(
            {"item": _methane_item(f"Consider the {word} reaction.")}
        )
