"""Schema and validator tests for the chemistry domain."""

from typing import Any

import pytest
from pydantic import ValidationError

from edcraft_validator.domains.chemistry.catalogue import (
    catalogue_sha256,
    load_catalogue,
)
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryItemSpec,
    ChemistryQuestionInstance,
    ChemistryTemplateCandidate,
    ChemistryTemplateContent,
    ChemistryTemplateSpec,
)


def equation_item() -> dict[str, Any]:
    return {
        "schema_version": "chem-balance/0.1",
        "family": "alkane_combustion",
        "parameters": [{"name": "reaction", "values": ["comb.methane", "comb.ethane"]}],
        "target": {"kind": "balanced_equation"},
        "answer_recipe": {"kind": "normalised_coefficients"},
        "distractors": [
            {
                "kind": "perturb_coefficient",
                "slot": "reactant:2",
                "delta": 1,
                "misconception": "unbalanced_element",
            },
            {
                "kind": "scale_balanced",
                "factor": 2,
                "misconception": "non_reduced_coefficients",
            },
            {
                "kind": "swap_species",
                "variant": "O2_as_O",
                "misconception": "wrong_species",
            },
            {
                "kind": "swap_coefficients",
                "slot_a": "reactant:1",
                "slot_b": "reactant:2",
                "misconception": "misassigned_coefficients",
            },
            {
                "kind": "skeleton_coefficients",
                "misconception": "unbalanced_skeleton",
            },
        ],
    }


def coefficient_item() -> dict[str, Any]:
    return {
        "schema_version": "chem-balance/0.1",
        "family": "carbonate_acid",
        "parameters": [
            {"name": "reaction", "values": ["carbonate.calcium_hcl"]},
            {"name": "species", "values": ["reactant:2"]},
        ],
        "target": {"kind": "coefficient"},
        "answer_recipe": {"kind": "normalised_coefficients"},
        "distractors": [
            {
                "kind": "perturb_coefficient",
                "slot": "asked",
                "delta": 1,
                "misconception": "unbalanced_element",
            },
            {
                "kind": "swap_coefficients",
                "slot_a": "asked",
                "slot_b": "reactant:1",
                "misconception": "misassigned_coefficients",
            },
        ],
    }


def catalogue_snapshot(*reaction_ids: str) -> dict[str, Any]:
    catalogue = load_catalogue()
    family = catalogue.reaction(reaction_ids[0]).family
    family_entry = catalogue.family(family)
    return {
        "catalogue_version": catalogue.catalogue_version,
        "catalogue_sha256": catalogue_sha256(),
        "family": {
            "id": family_entry.id,
            "title": family_entry.title,
            "description": family_entry.description,
        },
        "reactions": [
            {
                "id": reaction.id,
                "family": reaction.family,
                "name": reaction.name,
                "reactants": reaction.reactants,
                "products": reaction.products,
                "source": reaction.source,
                "variants": {
                    name: variant.model_dump()
                    for name, variant in reaction.variants.items()
                },
            }
            for reaction in (
                catalogue.reaction(reaction_id) for reaction_id in reaction_ids
            )
        ],
    }


def test_valid_equation_target_item_round_trips() -> None:
    item = ChemistryItemSpec.model_validate(equation_item())

    assert item.target.kind == "balanced_equation"
    assert item.distractors[2].kind == "swap_species"


def test_valid_coefficient_target_item_round_trips() -> None:
    item = ChemistryItemSpec.model_validate(coefficient_item())

    assert item.target.kind == "coefficient"
    assert item.parameters[1].name == "species"


def test_proposal_with_a_lead_in_is_rejected_with_a_clear_message() -> None:
    payload = {**equation_item(), "lead_in": "Balance this reaction."}

    with pytest.raises(
        ValidationError, match="lead_in is no longer authored. The application uses"
    ):
        ChemistryTemplateContent.model_validate({"item": payload})


def test_snapshot_family_must_match_the_item_family() -> None:
    snapshot = catalogue_snapshot("comb.methane", "comb.ethane")
    snapshot["family"] = {
        "id": "element_synthesis",
        "title": "Synthesis from elements",
        "description": "Two elements combine to form a single compound.",
    }

    with pytest.raises(ValidationError, match="does not match item family"):
        ChemistryTemplateSpec.model_validate(
            {
                "item": ChemistryItemSpec.model_validate(equation_item()),
                "catalogue": snapshot,
            }
        )


def test_snapshot_must_match_the_reaction_parameter() -> None:
    item = ChemistryItemSpec.model_validate(equation_item())

    spec = ChemistryTemplateSpec.model_validate(
        {
            "item": item,
            "catalogue": catalogue_snapshot("comb.methane", "comb.ethane"),
        }
    )
    assert [reaction.id for reaction in spec.catalogue.reactions] == [
        "comb.methane",
        "comb.ethane",
    ]

    with pytest.raises(ValidationError, match="catalogue reactions must match"):
        ChemistryTemplateSpec.model_validate(
            {
                "item": item,
                "catalogue": catalogue_snapshot("comb.ethane", "comb.methane"),
            }
        )


REJECTION_CASES = [
    (
        {**equation_item(), "family": "unknown_family"},
        "unknown family",
    ),
    (
        {
            **equation_item(),
            "parameters": [{"name": "reaction", "values": ["comb.missing"]}],
        },
        "unknown reaction",
    ),
    (
        {
            **equation_item(),
            "parameters": [{"name": "reaction", "values": ["synth.ammonia"]}],
        },
        "belongs to family",
    ),
    (
        {
            **equation_item(),
            "distractors": [
                {
                    "kind": "perturb_coefficient",
                    "slot": "reactant:3",
                    "delta": 1,
                    "misconception": "unbalanced_element",
                }
            ],
        },
        "out of range",
    ),
    (
        {
            **equation_item(),
            "distractors": [
                {
                    "kind": "perturb_coefficient",
                    "slot": "asked",
                    "delta": 1,
                    "misconception": "unbalanced_element",
                }
            ],
        },
        "asked is only valid for the coefficient target",
    ),
    (
        {
            **coefficient_item(),
            "distractors": [
                {
                    "kind": "swap_species",
                    "variant": "O2_as_O",
                    "misconception": "wrong_species",
                }
            ],
        },
        "swap_species distractors are only valid",
    ),
    (
        {
            **coefficient_item(),
            "parameters": [{"name": "reaction", "values": ["carbonate.calcium_hcl"]}],
        },
        "requires exactly one species parameter",
    ),
    (
        {
            **equation_item(),
            "distractors": [
                {
                    "kind": "swap_species",
                    "variant": "H2_as_H",
                    "misconception": "wrong_species",
                }
            ],
        },
        "is not declared by reaction",
    ),
    (
        {**equation_item(), "lead_in": "Balance 2 reactions."},
        "lead_in is no longer authored",
    ),
    (
        {
            **equation_item(),
            "parameters": [
                {"name": "reaction", "values": ["comb.methane"]},
                {"name": "species", "values": ["reactant:1"]},
            ],
        },
        "equation target must not declare a species parameter",
    ),
    (
        {
            **coefficient_item(),
            "distractors": [
                {
                    "kind": "swap_coefficients",
                    "slot_a": "reactant:1",
                    "slot_b": "reactant:1",
                    "misconception": "misassigned_coefficients",
                }
            ],
        },
        "swap_coefficients slots must differ",
    ),
]


@pytest.mark.parametrize(("payload", "message"), REJECTION_CASES)
def test_item_rejects_inconsistent_chemistry(
    payload: dict[str, Any], message: str
) -> None:
    with pytest.raises(ValidationError, match=message):
        ChemistryTemplateContent.model_validate({"item": payload})


def question_payload(**overrides: Any) -> dict[str, Any]:
    payload = {
        "template_id": "chemistry.easy.abc123",
        "seed": 7,
        "parameters": {"reaction": "comb.methane"},
        "reaction_id": "comb.methane",
        "question": "Balance the equation CH4 + O2 = CO2 + H2O.",
        "choices": [
            "CH4 + 2 O2 \u2192 CO2 + 2 H2O",
            "CH4 + O2 \u2192 CO2 + H2O",
        ],
        "correct_index": 0,
        "answer": "CH4 + 2 O2 \u2192 CO2 + 2 H2O",
    }
    return payload | overrides


def test_question_instance_accepts_a_consistent_question() -> None:
    question = ChemistryQuestionInstance.model_validate(question_payload())

    assert question.answer == question.choices[question.correct_index]
    assert question.requires_manual_review is True


def test_question_instance_rejects_inconsistent_choices() -> None:
    with pytest.raises(ValidationError, match="answer must equal"):
        ChemistryQuestionInstance.model_validate(
            question_payload(answer="CH4 + O2 \u2192 CO2 + H2O")
        )
    with pytest.raises(ValidationError, match="correct_index"):
        ChemistryQuestionInstance.model_validate(question_payload(correct_index=2))
    with pytest.raises(ValidationError, match="choices must be distinct"):
        ChemistryQuestionInstance.model_validate(
            question_payload(choices=["same", "same"])
        )


def test_question_instance_requires_structured_choices_to_match() -> None:
    with pytest.raises(ValidationError, match="choices_structured"):
        ChemistryQuestionInstance.model_validate(
            question_payload(choices_structured=[])
        )

    structured = {
        "reactants": [{"coefficient": 1, "formula": "CH4"}],
        "products": [{"coefficient": 1, "formula": "CO2"}],
    }
    question = ChemistryQuestionInstance.model_validate(
        question_payload(choices_structured=[structured, structured])
    )

    assert question.choices_structured is not None
    assert len(question.choices_structured) == len(question.choices)


def test_saved_candidate_depends_only_on_its_snapshot() -> None:
    """A later catalogue edit must not stop a saved template from loading."""
    snapshot = catalogue_snapshot("comb.methane", "comb.ethane")
    for reaction in snapshot["reactions"]:
        reaction["id"] = reaction["id"].replace("comb.", "retired.")
    item = equation_item()
    item["parameters"] = [
        {"name": "reaction", "values": ["retired.methane", "retired.ethane"]}
    ]

    candidate = ChemistryTemplateCandidate.model_validate(
        {
            "item": item,
            "template_id": "chemistry.easy.abc123",
            "difficulty": "easy",
            "catalogue": snapshot,
        }
    )

    assert candidate.template_spec().catalogue.reactions[0].id == "retired.methane"
    with pytest.raises(ValidationError, match="unknown reaction"):
        ChemistryTemplateContent.model_validate({"item": item})
