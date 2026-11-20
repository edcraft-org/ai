"""Deterministic question-expansion tests for the chemistry domain."""

from __future__ import annotations

import pytest

from edcraft_validator.domains.chemistry.balance import balance_equation
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateCandidate,
    ChemistryValidationSummary,
    ValidatedChemistryTemplate,
)
from edcraft_validator.domains.chemistry.options import slot_index
from edcraft_validator.domains.chemistry.question_generator import (
    generate_chemistry_question,
)
from edcraft_validator.validation.validation_contracts import ValidationEvidence
from tests.chemistry_helpers import build_chemistry_spec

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
ALKANES = [
    "comb.methane",
    "comb.ethane",
    "comb.propane",
    "comb.butane",
    "comb.pentane",
    "comb.hexane",
    "comb.heptane",
    "comb.octane",
]


def candidate(
    family: str,
    reaction_ids: list[str],
    distractors: list[dict[str, object]],
    *,
    target: str = "balanced_equation",
    slots: list[str] | None = None,
) -> ChemistryTemplateCandidate:
    template = build_chemistry_spec(
        family,
        reaction_ids,
        distractors=distractors,
        target=target,
        slots=slots,
    )
    return ChemistryTemplateCandidate(
        item=template.item,
        template_id="chemistry.easy.fixture",
        difficulty="easy",
        catalogue=template.catalogue,
    )


def validated(template: ChemistryTemplateCandidate) -> ValidatedChemistryTemplate:
    return ValidatedChemistryTemplate(
        artifact_id=None,
        template=template,
        validation=ChemistryValidationSummary(
            checking_mode="property_based",
            examples_checked=1,
            execution_calls=1,
            max_examples=32,
            max_execution_calls=128,
            timeout_seconds=30.0,
            seed=0,
            whole_domain=True,
            declared_domain_size=1,
            catalogue_version=template.catalogue.catalogue_version,
            catalogue_sha256=template.catalogue.catalogue_sha256,
            evidence=[
                ValidationEvidence(check="chemistry_verify_balance", status="passed")
            ],
        ),
    )


def alkane_artifact() -> ValidatedChemistryTemplate:
    return validated(
        candidate(
            "alkane_combustion",
            ALKANES,
            [PERTURB, SCALE, SWAP_COEFFICIENTS],
        )
    )


def coefficient_artifact() -> ValidatedChemistryTemplate:
    return validated(
        candidate(
            "alkane_combustion",
            ["comb.methane", "comb.ethane"],
            [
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
            target="coefficient",
            slots=["reactant:1", "reactant:2"],
        )
    )


def test_generation_is_deterministic_for_a_seed():
    artifact = alkane_artifact()

    first = generate_chemistry_question(artifact, 7)
    second = generate_chemistry_question(artifact, 7)

    assert first == second
    assert first.artifact_id is None
    assert first.requires_manual_review is True


def test_generation_carries_the_saved_artifact_id():
    artifact = alkane_artifact().model_copy(update={"artifact_id": "artifact-123"})

    question = generate_chemistry_question(artifact, 7)

    assert question.artifact_id == "artifact-123"


def test_different_seeds_reach_different_reactions():
    artifact = alkane_artifact()

    reached = {
        generate_chemistry_question(artifact, seed).reaction_id for seed in range(16)
    }

    assert len(reached) > 1


def test_the_key_is_the_reduced_balance():
    artifact = validated(
        candidate(
            "alkane_combustion",
            ["comb.ethane"],
            [PERTURB, SCALE],
        )
    )

    for seed in range(8):
        instance = generate_chemistry_question(artifact, seed)
        assert instance.answer == "2 C2H6 + 7 O2 \u2192 4 CO2 + 6 H2O"
        assert instance.choices[instance.correct_index] == instance.answer


def test_every_choice_is_distinct_for_every_seed():
    artifact = alkane_artifact()

    for seed in range(30):
        instance = generate_chemistry_question(artifact, seed)
        assert len(instance.choices) == len(set(instance.choices)) == 4
        assert len(instance.choices_structured or ()) == 4


def test_coefficient_target_returns_the_asked_coefficient():
    artifact = coefficient_artifact()

    for seed in range(12):
        instance = generate_chemistry_question(artifact, seed)
        reaction = next(
            item
            for item in artifact.template.catalogue.reactions
            if item.id == instance.reaction_id
        )
        asked_slot = instance.parameters["species"]
        key = balance_equation(reaction.reactants, reaction.products).coefficients
        expected = key[slot_index(asked_slot, len(reaction.reactants))]

        assert instance.answer == str(expected)
        assert instance.choices[instance.correct_index] == instance.answer
        assert instance.choices_structured is None
        assert len(instance.choices) == len(set(instance.choices))


def test_generation_uses_only_the_embedded_snapshot(monkeypatch):
    from edcraft_validator.domains.chemistry import catalogue

    def unexpected_call() -> None:
        raise AssertionError("generation must not read the live catalogue")

    monkeypatch.setattr(catalogue, "load_catalogue", unexpected_call)
    artifact = alkane_artifact()

    instance = generate_chemistry_question(artifact, 3)

    assert instance.reaction_id in ALKANES


def test_generation_skips_an_unusable_combination_and_moves_on():
    artifact = validated(
        candidate(
            "neutralisation",
            ["neutral.hcl_naoh", "neutral.h2so4_naoh"],
            [SKELETON],
        )
    )

    for seed in range(12):
        instance = generate_chemistry_question(artifact, seed)
        assert instance.reaction_id == "neutral.h2so4_naoh"
        assert len(instance.choices) == 2


def test_generation_raises_when_no_combination_works():
    artifact = validated(
        candidate(
            "neutralisation",
            ["neutral.hcl_naoh"],
            [SKELETON],
        )
    )

    with pytest.raises(
        ValueError, match="Could not produce a usable question from this template"
    ):
        generate_chemistry_question(artifact, 0)
