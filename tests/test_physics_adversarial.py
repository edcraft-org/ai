"""Regression cases from adversarial review of the physics checker.

Each case was a template that passed every check yet produced a wrong or
misleading question. They now fail in the schema or in physics_verify_text.
"""

from __future__ import annotations

import copy
from typing import Any

import pytest
from pydantic import ValidationError

from edcraft_validator.domains.physics.checks import (
    validate_options,
    verify_item,
    verify_text,
)
from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from edcraft_validator.domains.physics.text import assumptions


def _missing_force(text: str, label: str = "drag") -> dict[str, Any]:
    return {
        "topic": "newton",
        "axis": {"orientation": "horizontal", "positive": "right"},
        "parameters": [
            {"name": "m", "quantity": "mass", "unit": "kg", "values": ["1"]},
            {"name": "a", "quantity": "acceleration", "unit": "m/s^2", "values": ["1"]},
            {"name": "F", "quantity": "force", "unit": "N", "values": ["3"]},
        ],
        "body": {
            "target": "missing_force",
            "mass": "m",
            "acceleration": {"param": "a", "direction": "positive"},
            "forces": [{"param": "F", "direction": "positive", "label": "push"}],
            "unknown_force": {"direction": "negative", "label": label},
            "text": text,
            "answer_form": "magnitude",
            "answer_recipe": {
                "op": "sub",
                "args": [
                    {"param": "F"},
                    {"op": "mul", "args": [{"param": "m"}, {"param": "a"}]},
                ],
            },
            "display": {"decimals": 0},
            "distractors": [
                {"recipe": {"const": "1"}, "misconception": "other", "explanation": "x"}
            ],
        },
    }


def _acceleration(text: str, *, positive: str = "right") -> dict[str, Any]:
    return {
        "topic": "newton",
        "axis": {"orientation": "horizontal", "positive": positive},
        "parameters": [
            {"name": "m", "quantity": "mass", "unit": "kg", "values": ["2"]},
            {"name": "F", "quantity": "force", "unit": "N", "values": ["4"]},
        ],
        "body": {
            "target": "acceleration",
            "mass": "m",
            "net_force": {"param": "F", "direction": "positive"},
            "text": text,
            "answer_form": "magnitude_and_direction",
            "answer_recipe": {"op": "div", "args": [{"param": "F"}, {"param": "m"}]},
            "display": {"decimals": 0},
            "distractors": [
                {"recipe": {"const": "0"}, "misconception": "other", "explanation": "x"}
            ],
        },
    }


def _text_codes(data: dict[str, Any]) -> set[str]:
    evidence = verify_text(PhysicsTemplateSpec.model_validate(data))
    return {finding.code for finding in evidence.findings}


def test_missing_force_rejects_a_net_force_role() -> None:
    data = _missing_force(
        "A {m} block accelerates at {a} under a push of {F} and drag."
    )
    data["parameters"].append(
        {"name": "R", "quantity": "force", "unit": "N", "values": ["3"]}
    )
    data["body"]["net_force"] = {"param": "R", "direction": "positive"}

    with pytest.raises(ValidationError, match="do not allow net_force"):
        PhysicsTemplateSpec.model_validate(data)


@pytest.mark.parametrize("label", ["net", "resultant", "total", "combined drag"])
def test_force_labels_cannot_name_a_combination(label: str) -> None:
    data = _missing_force("A {m} block accelerates at {a} under a push of {F}.", label)

    with pytest.raises(ValidationError, match="combination of forces"):
        PhysicsTemplateSpec.model_validate(data)


def test_missing_force_stem_must_name_the_unknown_force() -> None:
    data = _missing_force("A {m} block accelerates at {a} under a push of {F}.")

    assert "UNKNOWN_FORCE_NOT_DESCRIBED" in _text_codes(data)


def test_missing_force_assumptions_state_its_side_and_include_it() -> None:
    data = _missing_force(
        "A {m} block accelerates at {a} under a push of {F} and drag."
    )
    spec = PhysicsTemplateSpec.model_validate(data)

    assert _text_codes(data) == set()
    assert all(
        item.status == "passed" for item in (verify_item(spec), validate_options(spec))
    )
    assert "The drag force acts to the left." in assumptions(spec)
    assert (
        "The forces described, including the drag force, are the only horizontal "
        "forces acting on the object."
    ) in assumptions(spec)


@pytest.mark.parametrize(
    "phrase",
    [
        "maintains constant velocity",
        "is at rest",
        "stays stationary",
        "is in equilibrium",
        "moves at a steady speed",
        "slows down",
    ],
)
def test_motion_state_claims_are_rejected(phrase: str) -> None:
    data = _acceleration(f"A {{m}} block {phrase} under a net force of {{F}}.")

    assert "MOTION_STATE_IN_TEXT" in _text_codes(data)


def test_number_words_are_rejected() -> None:
    data = _acceleration(
        "A {m} block feels a net force of {F}. "
        "The value is two metres per second squared."
    )

    assert "NUMBER_WORD_IN_TEXT" in _text_codes(data)


def test_answer_instructions_are_rejected() -> None:
    data = _acceleration(
        "A {m} block feels a net force of {F}. Report the magnitude only.",
        positive="left",
    )

    assert "ANSWER_INSTRUCTION_IN_TEXT" in _text_codes(data)


def test_free_direction_words_are_rejected() -> None:
    data = _acceleration("A {m} block is pulled to the left by a net force of {F}.")

    assert "DIRECTION_WORD_IN_TEXT" in _text_codes(data)


def test_net_force_target_has_no_force_list_assumption() -> None:
    data = copy.deepcopy(_acceleration("A {m} block accelerates at {F}."))
    data["parameters"][1] = {
        "name": "a",
        "quantity": "acceleration",
        "unit": "m/s^2",
        "values": ["3"],
    }
    data["body"].update(
        target="net_force",
        net_force=None,
        acceleration={"param": "a", "direction": "positive"},
        text="A {m} block accelerates at {a}.",
        answer_form="signed_component",
        answer_recipe={"op": "mul", "args": [{"param": "m"}, {"param": "a"}]},
    )
    spec = PhysicsTemplateSpec.model_validate(data)

    assert not any("forces described" in item for item in assumptions(spec))


def test_a_plain_stem_still_passes() -> None:
    data = _acceleration("A {m} trolley is pulled along a track by a net force of {F}.")

    assert _text_codes(data) == set()


# Round 2 of the adversarial review.


def test_a_sign_cannot_attach_to_a_rendered_value() -> None:
    data = _acceleration("A -{m} block feels a net force of {F}.")

    assert "CHARACTER_NOT_ALLOWED" in _text_codes(data)


def test_unicode_numbers_are_rejected() -> None:
    data = _acceleration("A {m} block feels a net force of {F} and ½ more.")

    assert "CHARACTER_NOT_ALLOWED" in _text_codes(data)


def test_unknown_force_label_cannot_name_a_given_value() -> None:
    data = _missing_force("A {m} block accelerates at {a} under drag of {F}.")

    codes = _text_codes(data)
    assert "UNKNOWN_FORCE_GIVEN_A_VALUE" in codes
    assert "FORCE_LABEL_NOT_BESIDE_VALUE" in codes


@pytest.mark.parametrize(
    "phrase", ["remains motionless", "is immobile", "coasts", "keeps the same speed"]
)
def test_more_motion_state_synonyms_are_rejected(phrase: str) -> None:
    data = _acceleration(f"A {{m}} block {phrase} under a net force of {{F}}.")

    assert "MOTION_STATE_IN_TEXT" in _text_codes(data)


def test_unsigned_value_instructions_are_rejected() -> None:
    data = _acceleration("A {m} block feels a net force of {F}. Use unsigned values.")

    assert "ANSWER_INSTRUCTION_IN_TEXT" in _text_codes(data)


def test_a_hyphenated_label_matches_its_mention() -> None:
    data = _missing_force(
        "A {m} block accelerates at {a} under a push of {F} and air-resistance.",
        label="air-resistance",
    )

    assert _text_codes(data) == set()


def test_round_describes_a_shape_not_an_instruction() -> None:
    data = _acceleration("A {m} round puck feels a net force of {F}.")

    assert _text_codes(data) == set()


def test_labels_cannot_repeat_the_word_force() -> None:
    data = _missing_force(
        "A {m} block accelerates at {a} under a push of {F} and drag.",
        label="drag force",
    )

    with pytest.raises(ValidationError, match="repeats 'force'"):
        PhysicsTemplateSpec.model_validate(data)


def test_known_force_label_may_be_an_inflection() -> None:
    data = _missing_force("A {m} block is pushed with {F} against drag.")
    data["body"]["text"] = (
        "A {m} block accelerates at {a} when pushed with {F} against drag."
    )

    assert _text_codes(data) == set()
