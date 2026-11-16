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


# Round 2, A3: the coefficient stem must not call the skeleton balanced.


def test_coefficient_stem_does_not_call_the_skeleton_balanced() -> None:
    from edcraft_validator.domains.chemistry.chemistry_schemas import ChemistryItemSpec
    from edcraft_validator.domains.chemistry.options import render_stem

    item = ChemistryItemSpec.model_validate(
        {
            **_methane_item(None),
            "parameters": [
                {"name": "reaction", "values": ["comb.methane"]},
                {"name": "species", "values": ["reactant:2"]},
            ],
            "target": {"kind": "coefficient"},
            "distractors": [{**PERTURB, "slot": "asked"}],
        }
    )
    reaction = ReactionSnapshot.model_validate(snapshot_entry("comb.methane"))

    stem = render_stem(item, reaction, "reactant:2")

    assert not stem.startswith("The equation")
    assert stem.startswith("When the equation CH4 + O2 → CO2 + H2O is balanced")


# Round 2, A4: options are identified by composition, not spelling.


def test_option_key_treats_respelt_formulas_as_the_same_option() -> None:
    from edcraft_validator.domains.chemistry.options import OptionValue, option_key

    plain = OptionValue(
        verdict="wrong",
        coefficients=(1, 4, 1, 2),
        reactants=("CH4", "O"),
        products=("CO2", "H2O"),
    )
    respelt = OptionValue(
        verdict="wrong",
        coefficients=(1, 4, 1, 2),
        reactants=("CH4", "(O)"),
        products=("CO2", "H2O"),
    )

    assert option_key(plain) == option_key(respelt)


# Round 2, A5: JSON booleans are not integers.


@pytest.mark.parametrize(
    "recipe",
    [
        {**PERTURB, "delta": True},
        {**SCALE, "factor": True},
    ],
)
def test_recipe_integers_reject_booleans(recipe: dict[str, Any]) -> None:
    item = {**_methane_item(None), "distractors": [recipe]}
    with pytest.raises(ValidationError):
        ChemistryTemplateContent.model_validate({"item": item})


# Round 2, A6: oversized snapshots are refused at the boundary.


def test_snapshot_metadata_is_bounded() -> None:
    entry = snapshot_entry("comb.methane")
    entry["source"] = "x" * 100_000
    with pytest.raises(ValidationError):
        ReactionSnapshot.model_validate(entry)


def test_tool_reports_a_transport_failure_as_evidence(monkeypatch) -> None:
    from edcraft_validator.mcp import chemistry_tools

    def too_large(payload, *, timeout_seconds):
        raise ValueError("chemistry validation payload exceeds the limit")

    monkeypatch.setattr(chemistry_tools, "run_isolated", too_large)
    spec = build_chemistry_spec(
        "alkane_combustion", ["comb.methane"], distractors=[PERTURB]
    )

    evidence = chemistry_tools.verify_balance(
        chemistry_tools.ChemistryToolRequest(template=spec)
    )

    assert evidence.status == "error"
    assert evidence.findings[0].code == "VALIDATION_WORKER_ERROR"


# Round 2, B1: the reaction class "double displacement" is ordinary context.


def test_lead_in_accepts_double_displacement() -> None:
    content = ChemistryTemplateContent.model_validate(
        {"item": _methane_item("Consider this double displacement reaction.")}
    )

    assert content.item.lead_in == "Consider this double displacement reaction."
