"""Difficulty rubric and blinded payload tests for the physics domain."""

from __future__ import annotations

import json

from physics_helpers import acceleration_from_forces_spec

from edcraft_validator.application.difficulty_rubrics import difficulty_rubric
from edcraft_validator.domains.physics.difficulty import (
    PHYSICS_DIFFICULTY_RUBRIC_ID,
    PhysicsDifficultyDimensions,
    blinded_physics_template_payload,
    load_physics_difficulty_rubric,
)
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsTemplateCandidate,
    PhysicsTemplateSpec,
)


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
