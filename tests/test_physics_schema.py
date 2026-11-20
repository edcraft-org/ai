"""Schema tests for the one-dimensional physics pilot."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

import pytest
from pydantic import ValidationError

from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsQuestionInstance,
    PhysicsTemplateSpec,
)
from tests import physics_helpers


def _acceleration() -> dict[str, Any]:
    return deepcopy(physics_helpers.acceleration_from_forces_spec())


@pytest.mark.parametrize("builder", physics_helpers.SPEC_BUILDERS)
def test_every_fixture_validates(builder: Any) -> None:
    spec = PhysicsTemplateSpec.model_validate(builder())
    assert spec.schema_version == "physics-1d/0.1"
    assert len(spec.parameters) >= 1


def test_unsupported_unit_is_named() -> None:
    spec = _acceleration()
    spec["parameters"][0]["unit"] = "g"
    with pytest.raises(ValidationError, match="unsupported unit 'g' for mass"):
        PhysicsTemplateSpec.model_validate(spec)

    spec = _acceleration()
    spec["parameters"][2]["unit"] = "km/h"
    with pytest.raises(ValidationError, match="unsupported unit 'km/h' for force"):
        PhysicsTemplateSpec.model_validate(spec)


def test_vertical_axis_is_rejected() -> None:
    spec = _acceleration()
    spec["axis"]["orientation"] = "vertical"
    with pytest.raises(ValidationError, match="horizontal"):
        PhysicsTemplateSpec.model_validate(spec)


def test_out_of_scope_angle_key_is_named() -> None:
    spec = _acceleration()
    spec["angle"] = 30
    with pytest.raises(ValidationError, match="angle is not supported"):
        PhysicsTemplateSpec.model_validate(spec)

    spec = _acceleration()
    spec["body"]["angle"] = 30
    with pytest.raises(ValidationError, match="angle is not supported"):
        PhysicsTemplateSpec.model_validate(spec)


def test_zero_mass_is_rejected() -> None:
    spec = _acceleration()
    spec["parameters"][0]["values"] = ["0", "4"]
    with pytest.raises(ValidationError, match="outside the pilot range"):
        PhysicsTemplateSpec.model_validate(spec)


def test_force_above_the_range_is_rejected() -> None:
    spec = _acceleration()
    spec["parameters"][1]["values"] = ["10001"]
    with pytest.raises(ValidationError, match="outside the pilot range"):
        PhysicsTemplateSpec.model_validate(spec)


def test_four_decimal_places_are_rejected() -> None:
    spec = _acceleration()
    spec["parameters"][0]["values"] = ["1.2345"]
    with pytest.raises(ValidationError, match="at most 3"):
        PhysicsTemplateSpec.model_validate(spec)


def test_negative_value_is_rejected() -> None:
    spec = _acceleration()
    spec["parameters"][0]["values"] = ["-3"]
    with pytest.raises(ValidationError, match="non-negative"):
        PhysicsTemplateSpec.model_validate(spec)


def test_duplicate_values_by_exact_value_are_rejected() -> None:
    spec = _acceleration()
    spec["parameters"][0]["values"] = ["2", "2.0"]
    with pytest.raises(ValidationError, match="distinct by exact value"):
        PhysicsTemplateSpec.model_validate(spec)


def test_unused_parameter_is_rejected() -> None:
    spec = _acceleration()
    spec["parameters"].append(
        {"name": "x", "quantity": "mass", "unit": "kg", "values": ["1"]}
    )
    with pytest.raises(ValidationError, match="unused: x"):
        PhysicsTemplateSpec.model_validate(spec)


def test_parameter_in_two_roles_is_rejected() -> None:
    spec = _acceleration()
    spec["body"]["forces"][1]["param"] = "F1"
    spec["body"]["forces"][1]["label"] = "drag"
    spec["body"]["forces"].append(
        {"param": "F2", "direction": "positive", "label": "wind"}
    )
    with pytest.raises(ValidationError, match="used more than once: F1"):
        PhysicsTemplateSpec.model_validate(spec)


def test_wrong_role_quantity_is_rejected() -> None:
    spec = _acceleration()
    spec["body"]["mass"] = "F1"
    with pytest.raises(ValidationError, match="mass must refer to a mass"):
        PhysicsTemplateSpec.model_validate(spec)


def test_unknown_recipe_parameter_is_rejected() -> None:
    spec = _acceleration()
    spec["body"]["answer_recipe"] = {"param": "F9"}
    with pytest.raises(ValidationError, match="undeclared parameter 'F9'"):
        PhysicsTemplateSpec.model_validate(spec)


def test_recipe_depth_six_is_rejected() -> None:
    node: dict[str, Any] = {"param": "m"}
    for _ in range(5):
        node = {"op": "neg", "args": [node]}
    spec = _acceleration()
    spec["body"]["answer_recipe"] = node
    with pytest.raises(ValidationError, match="levels deep"):
        PhysicsTemplateSpec.model_validate(spec)


def test_sixteen_node_recipe_is_rejected() -> None:
    four = ["F1", "F2", "m", "F1"]
    spec = _acceleration()
    spec["body"]["answer_recipe"] = {
        "op": "add",
        "args": [
            {"op": "mul", "args": [{"param": name} for name in four]},
            {"op": "mul", "args": [{"param": name} for name in four]},
            {"op": "mul", "args": [{"param": name} for name in four]},
        ],
    }
    with pytest.raises(ValidationError, match="16 nodes"):
        PhysicsTemplateSpec.model_validate(spec)


def test_wrong_answer_form_is_rejected() -> None:
    spec = _acceleration()
    spec["body"]["answer_form"] = "magnitude"
    with pytest.raises(ValidationError, match="acceleration answers must use"):
        PhysicsTemplateSpec.model_validate(spec)


def test_missing_required_role_is_rejected() -> None:
    spec = physics_helpers.net_force_spec()
    del spec["body"]["acceleration"]
    with pytest.raises(
        ValidationError, match="net_force templates require acceleration"
    ):
        PhysicsTemplateSpec.model_validate(spec)


def test_forbidden_role_is_rejected() -> None:
    spec = _acceleration()
    spec["parameters"].append(
        {
            "name": "a",
            "quantity": "acceleration",
            "unit": "m/s^2",
            "values": ["1"],
        }
    )
    spec["body"]["acceleration"] = {"param": "a", "direction": "positive"}
    with pytest.raises(ValidationError, match="acceleration is not a role"):
        PhysicsTemplateSpec.model_validate(spec)


def test_duplicate_force_labels_are_rejected() -> None:
    spec = _acceleration()
    spec["body"]["forces"][1]["label"] = "push"
    with pytest.raises(ValidationError, match="labels must be distinct"):
        PhysicsTemplateSpec.model_validate(spec)


def test_question_instance_requires_a_matching_answer() -> None:
    payload = {
        "template_id": "physics.easy.abc",
        "seed": 1,
        "parameters": {"m": "2"},
        "question": "A 2 kg box accelerates.",
        "choices": ["4 m/s²", "8 m/s²"],
        "correct_index": 1,
        "answer": "4 m/s²",
        "topic": "school.newton_second_law",
        "target": "acceleration",
        "unit": "m/s^2",
        "assumptions": ["Take right as the positive direction."],
    }
    with pytest.raises(ValidationError, match="answer must equal the choice"):
        PhysicsQuestionInstance.model_validate(payload)

    payload["correct_index"] = 0
    instance = PhysicsQuestionInstance.model_validate(payload)
    assert instance.requires_manual_review is True
