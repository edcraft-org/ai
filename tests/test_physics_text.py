"""Stem rendering and text-check tests for the physics domain."""

from __future__ import annotations

import pytest
from physics_helpers import (
    acceleration_from_forces_spec,
    mass_spec,
    missing_force_spec,
    net_force_spec,
)

from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from edcraft_validator.domains.physics.text import (
    assumptions,
    placeholders,
    question_sentence,
    render_question,
    render_stem,
    text_findings,
)


def load(data: dict) -> PhysicsTemplateSpec:
    return PhysicsTemplateSpec.model_validate(data)


def load_left(builder) -> PhysicsTemplateSpec:
    data = builder()
    data["axis"]["positive"] = "left"
    return load(data)


def test_placeholders_keep_their_order() -> None:
    assert placeholders("A mass {m} pushed by {F1} against {F2}.") == [
        "m",
        "F1",
        "F2",
    ]


def test_placeholders_ignore_braces_that_are_not_names() -> None:
    assert placeholders("A mass {m} and {2} and {F1 extra}.") == ["m"]


def test_render_stem_shows_units_and_directions() -> None:
    spec = load(acceleration_from_forces_spec())

    rendered = render_stem(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert rendered == (
        "A 2 kg box is pushed with 30 N to the right while friction of "
        "10 N to the left acts on it."
    )


def test_render_stem_follows_a_left_positive_axis() -> None:
    spec = load_left(acceleration_from_forces_spec)

    rendered = render_stem(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert "30 N to the left" in rendered
    assert "10 N to the right" in rendered


def test_render_stem_prints_values_as_authored() -> None:
    spec = load(acceleration_from_forces_spec())

    rendered = render_stem(spec, {"m": "2.0", "F1": "30", "F2": "10"})

    assert "A 2.0 kg box" in rendered


def test_render_stem_renders_a_net_force_role() -> None:
    spec = load(net_force_spec())

    rendered = render_stem(spec, {"m": "2", "a": "3"})

    assert rendered == "A 2 kg crate accelerates at 3 m/s² to the right."


def test_assumptions_for_a_forces_template() -> None:
    spec = load(acceleration_from_forces_spec())

    assert assumptions(spec) == [
        "Take right as the positive direction.",
        "All forces act along one horizontal line.",
        "The forces described are the only horizontal forces acting on the object.",
    ]


def test_assumptions_for_a_left_axis_and_missing_force() -> None:
    spec = load_left(missing_force_spec)

    assert assumptions(spec) == [
        "Take left as the positive direction.",
        "All forces act along one horizontal line.",
        "The drag force acts to the right.",
        "The forces described, including the drag force, are the only horizontal "
        "forces acting on the object.",
    ]


def test_net_force_target_adds_no_force_list_assumption() -> None:
    spec = load(net_force_spec())

    assert assumptions(spec) == [
        "Take right as the positive direction.",
        "All forces act along one horizontal line.",
    ]


@pytest.mark.parametrize("builder", [mass_spec])
def test_assumptions_for_a_given_net_force(builder) -> None:
    spec = load(builder())

    assert spec.body.net_force is not None
    assert assumptions(spec)[2] == (
        "The net force given is the resultant of all horizontal forces on the object."
    )


def test_question_sentence_for_acceleration_forms() -> None:
    data = acceleration_from_forces_spec()
    magnitude = load(data)
    assert question_sentence(magnitude) == (
        "What is the magnitude and direction of the object's acceleration?"
    )

    data["body"]["answer_form"] = "signed_component"
    signed = load(data)
    assert question_sentence(signed) == (
        "What is the object's acceleration along the positive direction? "
        "A negative value means it points the other way."
    )


def test_question_sentence_for_net_force_forms() -> None:
    data = net_force_spec()
    signed = load(data)
    assert question_sentence(signed) == (
        "What is the object's net force along the positive direction? "
        "A negative value means it points the other way."
    )

    data["body"]["answer_form"] = "magnitude_and_direction"
    magnitude = load(data)
    assert question_sentence(magnitude) == (
        "What is the magnitude and direction of the object's net force?"
    )


@pytest.mark.parametrize(
    ("builder", "expected"),
    [
        (mass_spec, "What is the mass of the object?"),
        (
            missing_force_spec,
            "What is the magnitude of the drag force?",
        ),
    ],
)
def test_question_sentence_for_magnitude_targets(builder, expected: str) -> None:
    assert question_sentence(load(builder())) == expected


def test_render_question_joins_stem_assumptions_and_question() -> None:
    spec = load(mass_spec())
    combination = {"F": "20", "a": "4"}

    rendered = render_question(spec, combination)

    assert rendered.startswith(
        "A force of 20 N to the right acts on an object that accelerates at "
        "4 m/s² to the right."
    )
    assert "Take right as the positive direction." in rendered
    assert "The net force given is the resultant" in rendered
    assert rendered.endswith("What is the mass of the object?")


@pytest.mark.parametrize(
    "builder",
    [
        acceleration_from_forces_spec,
        net_force_spec,
        mass_spec,
        missing_force_spec,
    ],
)
def test_each_fixture_stem_passes(builder) -> None:
    assert text_findings(load(builder())) == []


def test_missing_placeholder_is_reported() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] = "A box of mass {m} is pushed by a force."

    findings = text_findings(load(data))

    codes = [code for code, _ in findings]
    assert "PLACEHOLDER_MISSING" in codes
    assert any("F1" in message for _, message in findings)


def test_repeated_placeholder_is_reported() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] = (
        "A box of mass {m} is pushed by {F1} and {F2}. The mass {m} is known."
    )

    codes = [code for code, _ in text_findings(load(data))]

    assert "PLACEHOLDER_REPEATED" in codes


def test_unknown_placeholder_is_reported() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] += " A wind force of {F9} also acts."

    findings = text_findings(load(data))

    assert "PLACEHOLDER_UNKNOWN" in [code for code, _ in findings]
    assert any("{F9}" in message for _, message in findings)


def test_stray_brace_is_reported() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] += " The value } is stray."

    codes = [code for code, _ in text_findings(load(data))]

    assert "PLACEHOLDER_UNKNOWN" in codes


def test_a_digit_in_the_stem_is_reported() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] = (
        "A box of mass {m} is pushed with a force of 30 N while {F2} acts."
    )

    codes = [code for code, _ in text_findings(load(data))]

    assert "LITERAL_NUMBER_IN_TEXT" in codes


def test_a_question_mark_in_the_stem_is_reported() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] += " What is its acceleration?"

    codes = [code for code, _ in text_findings(load(data))]

    assert "QUESTION_IN_STEM" in codes


def test_render_stem_leaves_an_undeclared_placeholder_visible() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] += " A wind force of {F9} acts."
    spec = load(data)

    rendered = render_stem(spec, {"m": "2", "F1": "30", "F2": "10"})

    assert "{F9}" in rendered


def test_render_stem_rejects_a_missing_combination_value() -> None:
    spec = load(acceleration_from_forces_spec())

    with pytest.raises(ValueError, match="missing a value for 'F2'"):
        render_stem(spec, {"m": "2", "F1": "30"})
