"""Difficulty rubric and blinded payload tests for the physics domain."""

from __future__ import annotations

import json

import pytest
from physics_helpers import acceleration_from_forces_spec

from edcraft_validator.application.difficulty_rubrics import difficulty_rubric
from edcraft_validator.application.template_difficulty import (
    build_template_decision_request,
)
from edcraft_validator.domains.physics.difficulty import (
    H2_PHYSICS_DIFFICULTY_RUBRIC_ID,
    PHYSICS_DIFFICULTY_RUBRIC_ID,
    PhysicsDifficultyDimensions,
    blinded_physics_template_payload,
    load_h2_physics_difficulty_rubric,
    load_physics_difficulty_rubric,
)
from edcraft_validator.domains.physics.h2_authoring import H2CompactProposal
from edcraft_validator.domains.physics.h2_statement_data import H2StatementProposal
from edcraft_validator.domains.physics.physics_domain import PhysicsDomain
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsTemplateCandidate,
    PhysicsTemplateSpec,
)
from edcraft_validator.mcp.server import create_validation_server
from edcraft_validator.validation.check_names import TEMPLATE_DIFFICULTY_CHECK


def test_physics_rubric_is_registered_with_four_provisional_dimensions() -> None:
    rubric = load_physics_difficulty_rubric()

    assert rubric.rubric_id == PHYSICS_DIFFICULTY_RUBRIC_ID
    assert rubric.version == "physics-1d-v0.1"
    assert rubric.assessment_conditions_version == "calculator-untimed-v0.1"
    assert tuple(PhysicsDifficultyDimensions.model_fields) == (
        "model_setup",
        "relation_use",
        "direction_reasoning",
        "answer_discrimination",
    )
    assert difficulty_rubric(PHYSICS_DIFFICULTY_RUBRIC_ID) == rubric
    assert "provisional" in rubric.text.lower()
    assert "uncalibrated" in rubric.text.lower()


def test_reference_contains_the_dimension_table_and_three_anchors() -> None:
    reference = load_physics_difficulty_rubric().reference

    assert "| Dimension | Low | Moderate | High |" in reference
    for label in (
        "| Model set-up |",
        "| Relation use |",
        "| Direction reasoning |",
        "| Answer discrimination |",
    ):
        assert label in reference
    assert "### easy" in reference
    assert "### medium" in reference
    assert "### hard" in reference
    assert "A net force of 12 N" in reference
    assert "A 5 kg cart" in reference
    assert "A 2 kg block" in reference


def test_blinded_payload_drops_identity_and_topic() -> None:
    candidate = PhysicsTemplateCandidate(
        template_id="physics.easy.test",
        difficulty="easy",
        item=PhysicsTemplateSpec.model_validate(acceleration_from_forces_spec()),
    )

    payload = json.loads(blinded_physics_template_payload(candidate))

    assert "template_id" not in payload["template"]
    assert "difficulty" not in payload["template"]
    assert "topic" not in payload["template"]["item"]
    assert payload["template"]["item"]["body"]["text"]


def test_h2_rubric_is_registered_for_the_shared_advisory_cascade() -> None:
    create_validation_server()
    rubric = difficulty_rubric(H2_PHYSICS_DIFFICULTY_RUBRIC_ID)
    assert rubric == load_h2_physics_difficulty_rubric()
    assert rubric.version == "physics-h2-9478-v0.1"
    assert rubric.assessment_conditions_version == "calculator-untimed-v0.1"
    assert tuple(rubric.dimensions_model.model_fields) == (
        "physical_model",
        "representation_interpretation",
        "reasoning_chain",
        "answer_discrimination",
    )
    request = build_template_decision_request(
        rubric=rubric, question_payload="Question with options and graph coordinates"
    )
    messages = " ".join(row["content"] for row in request.messages)
    for phrase in ("Absolute temperature", "capacitor graph", "particle-beam"):
        assert phrase.lower() in messages.lower()
    assert "one horizontal axis" not in messages


@pytest.mark.parametrize("statement", (False, True))
def test_h2_binding_uses_visible_variant_and_h2_rubric(statement: bool) -> None:
    domain = PhysicsDomain()
    if statement:
        prompt = "Write an H2 Physics 9478 outcome 3(c) MCQ using a motion graph."
        proposal = H2StatementProposal(
            skill_id="3c", key=0, distractors=[1, 2, 4, 8, 3, 5]
        )
    else:
        prompt = "Write an H2 Physics wave-speed question."
        proposal = H2CompactProposal(
            family_id="wave_speed",
            answer="f*w",
            distractors=[
                {"expression": f"f*w+{offset}", "explanation": "Test recipe."}
                for offset in range(1, 7)
            ],
        )
    request = domain.request_model(
        prompt=prompt, difficulty="medium", num_distractors=3
    )
    candidate = domain.build_candidate(request, proposal)
    binding = domain.tool_bindings(request, candidate, TEMPLATE_DIFFICULTY_CHECK)
    assert binding["rubric_id"] == "physics-h2"
    assert binding["distractor_count"] == 3
    sample = json.loads(binding["question_payload"])["template"]
    assert set(sample) == (
        {"question", "choices", "stimulus"} if statement else {"question", "choices"}
    )
    assert len(sample["choices"]) == 4
    if statement:
        assert sample["stimulus"]["kind"] == "graph"
        assert "Which listed statements" in sample["question"]
    else:
        assert "propagation speed" in sample["question"]
    assert "recipe" not in binding["question_payload"]
