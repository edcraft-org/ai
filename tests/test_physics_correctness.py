"""Exact correctness, option and rendering tests for the physics domain."""

from __future__ import annotations

import copy
from fractions import Fraction
from typing import Any

import pytest
from physics_helpers import (
    acceleration_from_forces_spec,
    all_combinations,
    mass_spec,
    missing_force_spec,
    net_force_spec,
    op,
    param,
)
from pydantic import ValidationError

from edcraft_validator.domains.physics.correctness import (
    PhysicsCheckError,
    canonical_answer,
    check_key,
    check_options,
    evaluate_recipe,
    is_exact,
    parameter_values,
    render_answer,
    rule_text,
)
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsTemplateSpec,
    RecipeNode,
)


def load(data: dict) -> PhysicsTemplateSpec:
    return PhysicsTemplateSpec.model_validate(data)


def load_left(builder) -> PhysicsTemplateSpec:
    data = builder()
    data["axis"]["positive"] = "left"
    return load(data)


def test_render_answer_keeps_magnitudes_unsigned() -> None:
    # A direction form shows the magnitude and names the direction, never both
    # a sign and a direction.
    assert (
        render_answer(
            Fraction(-4),
            unit="m/s^2",
            decimals=2,
            form="magnitude_and_direction",
            axis_positive="right",
        )
        == "4.00 m/s² to the left"
    )


@pytest.mark.parametrize(
    ("builder", "combination", "expected"),
    [
        (
            acceleration_from_forces_spec,
            {"m": "2", "F1": "30", "F2": "10"},
            Fraction(10),
        ),
        (net_force_spec, {"m": "2", "a": "3"}, Fraction(6)),
        (mass_spec, {"F": "20", "a": "4"}, Fraction(5)),
        (
            missing_force_spec,
            {"m": "2", "a": "3", "F1": "20"},
            Fraction(26),
        ),
    ],
)
def test_each_target_has_the_expected_canonical_value(
    builder, combination, expected
) -> None:
    spec = load(builder())
    values = parameter_values(spec, combination)

    assert canonical_answer(spec, values) == expected
    assert check_key(spec, combination) == expected


@pytest.mark.parametrize(
    ("builder", "combination", "expected"),
    [
        (
            acceleration_from_forces_spec,
            {"m": "2", "F1": "30", "F2": "10"},
            Fraction(10),
        ),
        (net_force_spec, {"m": "5", "a": "2"}, Fraction(10)),
        (mass_spec, {"F": "20", "a": "4"}, Fraction(5)),
        (
            missing_force_spec,
            {"m": "2", "a": "3", "F1": "20"},
            Fraction(26),
        ),
    ],
)
def test_mixed_directions_with_left_as_positive(builder, combination, expected) -> None:
    spec = load_left(builder)
    values = parameter_values(spec, combination)

    assert canonical_answer(spec, values) == expected
    assert check_key(spec, combination) == expected


def test_recipe_add_requires_equal_dimensions() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["answer_recipe"] = op(
        "add", op("div", param("F1"), param("m")), param("m")
    )
    spec = load(data)
    values = parameter_values(spec, {"m": "2", "F1": "30", "F2": "10"})

    with pytest.raises(PhysicsCheckError) as error:
        evaluate_recipe(spec.body.answer_recipe, spec, values)

    assert error.value.code == "PHYSICS_DIMENSION_MISMATCH"
    assert "cannot add acceleration" in error.value.message


def test_key_with_mixed_dimensions_fails_with_the_same_code() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["answer_recipe"] = op(
        "add", op("div", param("F1"), param("m")), param("m")
    )
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert error.value.code == "PHYSICS_DIMENSION_MISMATCH"


def test_a_distractor_with_another_dimension_is_recorded_but_passes() -> None:
    spec = load(mass_spec())

    options = check_options(spec, {"F": "20", "a": "4"})

    multiplied = options[0]
    assert multiplied["misconception"] == "other"
    assert multiplied["dimension_consistent"] is False
    assert multiplied["status"] == "passed"
    assert multiplied["code"] is None


def test_zero_division_in_the_key_recipe_is_undefined() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["answer_recipe"] = op("div", param("F1"), {"const": "0"})
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert error.value.code == "PHYSICS_RECIPE_UNDEFINED"
    assert "divides by zero" in error.value.message


def test_zero_division_in_a_distractor_is_undefined() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["distractors"][0]["recipe"] = op("div", param("F1"), {"const": "0"})
    spec = load(data)

    options = check_options(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert options[0]["status"] == "failed"
    assert options[0]["code"] == "DISTRACTOR_UNDEFINED"
    assert "divides by zero" in options[0]["reason"]


def test_mass_target_with_zero_acceleration_is_contradictory() -> None:
    data = mass_spec()
    data["parameters"][1]["values"] = ["0", "2"]
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"F": "20", "a": "0"})

    assert error.value.code == "PHYSICS_CONTRADICTORY_ASSUMPTIONS"
    assert "acceleration is zero" in error.value.message


def test_mass_target_with_opposite_signs_is_contradictory() -> None:
    data = mass_spec()
    data["body"]["acceleration"]["direction"] = "negative"
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"F": "20", "a": "2"})

    assert error.value.code == "PHYSICS_CONTRADICTORY_ASSUMPTIONS"
    assert "opposite directions" in error.value.message


@pytest.mark.parametrize("known_force", ["6", "4"])
def test_missing_force_that_is_not_positive_is_contradictory(
    known_force: str,
) -> None:
    data = missing_force_spec()
    data["parameters"][0]["values"] = ["2"]
    data["parameters"][1]["values"] = ["3"]
    data["parameters"][2]["values"] = [known_force]
    data["body"]["acceleration"]["direction"] = "positive"
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"m": "2", "a": "3", "F1": known_force})

    assert error.value.code == "PHYSICS_CONTRADICTORY_ASSUMPTIONS"
    assert "cannot act in the stated direction" in error.value.message


def test_contradictory_combination_makes_the_options_check_fail() -> None:
    data = mass_spec()
    data["parameters"][1]["values"] = ["0", "2"]
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_options(spec, {"F": "20", "a": "0"})

    assert error.value.code == "PHYSICS_CONTRADICTORY_ASSUMPTIONS"


def test_exactness_at_two_and_three_decimals() -> None:
    assert is_exact(Fraction(5, 1000), 2) is False
    assert is_exact(Fraction(15, 8), 3) is True


def test_a_key_value_of_one_and_three_quarters_passes_at_three_decimals() -> None:
    spec = load(acceleration_from_forces_spec())

    assert check_key(spec, {"m": "8", "F1": "30", "F2": "15"}) == Fraction(15, 8)


def test_a_key_value_needing_more_decimals_is_not_exact() -> None:
    data = net_force_spec()
    data["parameters"][0]["values"] = ["0.1"]
    data["parameters"][1]["values"] = ["0.05"]
    data["body"]["display"]["decimals"] = 2
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"m": "0.1", "a": "0.05"})

    assert error.value.code == "PHYSICS_ANSWER_NOT_EXACT"


@pytest.mark.parametrize(
    ("value", "unit", "decimals", "form", "axis", "expected"),
    [
        (
            Fraction(-4),
            "m/s^2",
            2,
            "signed_component",
            "right",
            "-4.00 m/s²",
        ),
        (
            Fraction(4),
            "m/s^2",
            2,
            "signed_component",
            "right",
            "4.00 m/s²",
        ),
        (
            Fraction(0),
            "m/s^2",
            2,
            "signed_component",
            "right",
            "0.00 m/s²",
        ),
        (
            Fraction(-4),
            "m/s^2",
            2,
            "magnitude_and_direction",
            "right",
            "4.00 m/s² to the left",
        ),
        (
            Fraction(4),
            "m/s^2",
            2,
            "magnitude_and_direction",
            "right",
            "4.00 m/s² to the right",
        ),
        (
            Fraction(4),
            "m/s^2",
            2,
            "magnitude_and_direction",
            "left",
            "4.00 m/s² to the left",
        ),
        (
            Fraction(-4),
            "m/s^2",
            2,
            "magnitude_and_direction",
            "left",
            "4.00 m/s² to the right",
        ),
        (
            Fraction(0),
            "m/s^2",
            2,
            "magnitude_and_direction",
            "left",
            "0.00 m/s²",
        ),
        (Fraction(16), "N", 0, "magnitude", "right", "16 N"),
        (Fraction(0), "kg", 2, "magnitude", "right", "0.00 kg"),
        (
            Fraction(-16),
            "N",
            0,
            "magnitude",
            "right",
            "16 N",
        ),
        (
            Fraction(15, 8),
            "m/s^2",
            3,
            "signed_component",
            "right",
            "1.875 m/s²",
        ),
    ],
)
def test_rendering_all_answer_forms(
    value, unit, decimals, form, axis, expected
) -> None:
    assert (
        render_answer(
            value,
            unit=unit,
            decimals=decimals,
            form=form,
            axis_positive=axis,
        )
        == expected
    )


def test_rendering_refuses_to_round_silently() -> None:
    with pytest.raises(ValueError, match="not exact at 3 decimals"):
        render_answer(
            Fraction(1, 3),
            unit="m/s^2",
            decimals=3,
            form="signed_component",
            axis_positive="right",
        )


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("acceleration", "a = F_net / m"),
        ("net_force", "F_net = m a"),
        ("mass", "m = F_net / a"),
        ("missing_force", "F_u = s_u (m a - sum s_i F_i)"),
    ],
)
def test_rule_text(target: str, expected: str) -> None:
    assert rule_text(target) == expected


def test_parameter_values_are_exact_fractions() -> None:
    spec = load(acceleration_from_forces_spec())

    values = parameter_values(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert values == {
        "m": Fraction(2),
        "F1": Fraction(30),
        "F2": Fraction(10),
    }


def test_parameter_values_reject_undeclared_names_and_missing_names() -> None:
    spec = load(net_force_spec())

    with pytest.raises(ValueError, match="undeclared parameters: x"):
        parameter_values(spec, {"m": "2", "a": "3", "x": "1"})
    with pytest.raises(ValueError, match="missing parameters: a"):
        parameter_values(spec, {"m": "2"})


def test_recipe_propagates_value_and_dimension() -> None:
    spec = load(net_force_spec())
    values = parameter_values(spec, {"m": "2", "a": "3"})
    product = RecipeNode.model_validate(op("mul", param("m"), param("a")))
    quotient = RecipeNode.model_validate(op("div", param("a"), param("m")))

    assert evaluate_recipe(product, spec, values) == (
        Fraction(6),
        (1, 1, -2),
    )
    assert evaluate_recipe(quotient, spec, values) == (
        Fraction(3, 2),
        (-1, 1, -2),
    )


def test_key_mismatch_names_the_combination_and_misconception() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["answer_recipe"] = op("div", param("F1"), param("m"))
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert error.value.code == "PHYSICS_ANSWER_MISMATCH"
    assert error.value.message.startswith("m=2, F1=30, F2=10: ")
    assert "correct value is 10" in error.value.message


def test_key_with_the_wrong_dimension_is_rejected() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["answer_recipe"] = param("F1")
    spec = load(data)

    with pytest.raises(PhysicsCheckError) as error:
        check_key(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert error.value.code == "PHYSICS_DIMENSION_MISMATCH"
    assert "acceleration needs" in error.value.message


def test_options_that_equal_the_key_are_rejected() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["distractors"][0]["recipe"] = op(
        "div", op("add", param("F1"), op("neg", param("F2"))), param("m")
    )
    spec = load(data)

    options = check_options(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert options[0]["status"] == "failed"
    assert options[0]["code"] == "DISTRACTOR_EQUALS_KEY"


def test_duplicate_distractors_are_rejected() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["distractors"][1]["recipe"] = copy.deepcopy(
        data["body"]["distractors"][0]["recipe"]
    )
    spec = load(data)

    options = check_options(spec, {"m": "2", "F1": "20", "F2": "5"})

    assert options[1]["status"] == "failed"
    assert options[1]["code"] == "DISTRACTOR_DUPLICATE"
    assert "repeats an earlier option" in options[1]["reason"]


def test_inexact_distractors_are_rejected() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["distractors"][0]["recipe"] = op("div", param("F1"), {"const": "3"})
    spec = load(data)

    options = check_options(spec, {"m": "2", "F1": "20", "F2": "5"})

    assert options[0]["status"] == "failed"
    assert options[0]["code"] == "DISTRACTOR_NOT_EXACT"
    assert options[0]["dimension_consistent"] is False


def test_negative_magnitude_distractors_are_not_physical() -> None:
    data = mass_spec()
    data["body"]["distractors"][0]["recipe"] = op("neg", param("F"))
    spec = load(data)

    options = check_options(spec, {"F": "20", "a": "2"})

    assert options[0]["status"] == "failed"
    assert options[0]["code"] == "DISTRACTOR_NOT_PHYSICAL"
    assert "not a physical value" in options[0]["reason"]


def test_zero_mass_distractor_is_not_physical() -> None:
    data = mass_spec()
    data["body"]["distractors"][1]["recipe"] = {"const": "0"}
    spec = load(data)

    options = check_options(spec, {"F": "20", "a": "2"})

    assert options[1]["status"] == "failed"
    assert options[1]["code"] == "DISTRACTOR_NOT_PHYSICAL"


def test_passing_options_are_numbered_and_complete() -> None:
    spec = load(acceleration_from_forces_spec())

    options = check_options(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert [entry["index"] for entry in options] == [1, 2, 3, 4]
    assert options[0]["misconception"] == "added_opposing_forces"
    assert options[0]["dimension_consistent"] is True
    assert options[0]["status"] == "passed"
    assert options[0]["code"] is None
    assert options[0]["reason"] is None


def test_schema_keeps_the_guard_on_parameter_units() -> None:
    # The unit is validated in the schema, not silently coerced here.
    data = acceleration_from_forces_spec()
    data["parameters"][0]["unit"] = "g"

    with pytest.raises(ValidationError, match="does not convert units"):
        load(data)


@pytest.mark.parametrize(
    "builder",
    [acceleration_from_forces_spec, net_force_spec, mass_spec, missing_force_spec],
)
def test_every_fixture_combination_passes_every_check(builder: Any) -> None:
    data = builder()
    spec = load(data)

    for combination in all_combinations(data):
        check_key(spec, combination)
        entries = check_options(spec, combination)
        assert all(entry["status"] == "passed" for entry in entries), (
            combination,
            entries,
        )
