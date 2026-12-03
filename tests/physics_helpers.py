"""Valid physics-domain fixtures shared by schema, correctness and text tests.

Each builder returns a plain spec dict that validates into
:class:`PhysicsTemplateSpec`. The acceleration family uses display decimals 3
because (F1 - F2) / m reaches 1.875 at m = 8, which is exact at 3 decimals and
not at 2.
"""

from __future__ import annotations

from itertools import product
from typing import Any

from edcraft_validator.domains.physics.fidelity import (
    PhysicsFidelitySubject,
    identity_reconstruction,
    representative_variants,
)
from edcraft_validator.domains.physics.text import render_question

SpecDict = dict[str, Any]


def _parameter(name: str, quantity: str, unit: str, values: list[str]) -> dict:
    return {"name": name, "quantity": quantity, "unit": unit, "values": values}


def _leaf(name: str) -> dict:
    return {"param": name}


def _const(value: str) -> dict:
    return {"const": value}


def _op(op: str, *args: dict) -> dict:
    return {"op": op, "args": list(args)}


def _distractor(recipe: dict, misconception: str, explanation: str) -> dict:
    return {
        "recipe": recipe,
        "misconception": misconception,
        "explanation": explanation,
    }


# Public recipe builders keep the tests readable without reaching into private
# names.
param = _leaf
const = _const
op = _op
distractor = _distractor


def _spec(
    *,
    target: str,
    parameters: list[dict],
    body: dict,
) -> SpecDict:
    return {
        "schema_version": "physics-1d/0.1",
        "topic": "school.newton_second_law",
        "axis": {"orientation": "horizontal", "positive": "right"},
        "parameters": parameters,
        "body": {"target": target, **body},
    }


def acceleration_from_forces_spec() -> SpecDict:
    """A push and a friction force give the acceleration."""
    return _spec(
        target="acceleration",
        parameters=[
            _parameter("m", "mass", "kg", ["2", "4", "5", "8"]),
            _parameter("F1", "force", "N", ["20", "30", "40"]),
            _parameter("F2", "force", "N", ["5", "10", "15"]),
        ],
        body={
            "mass": "m",
            "forces": [
                {"param": "F1", "direction": "positive", "label": "push"},
                {"param": "F2", "direction": "negative", "label": "friction"},
            ],
            "text": "A {m} box is pushed with {F1} while friction of {F2} acts on it.",
            "answer_form": "magnitude_and_direction",
            "display": {"decimals": 3},
            "answer_recipe": _op(
                "div", _op("sub", _leaf("F1"), _leaf("F2")), _leaf("m")
            ),
            "distractors": [
                _distractor(
                    _op(
                        "div",
                        _op("add", _leaf("F1"), _leaf("F2")),
                        _leaf("m"),
                    ),
                    "added_opposing_forces",
                    "Adds the friction force instead of subtracting it.",
                ),
                _distractor(
                    _op("div", _leaf("F1"), _leaf("m")),
                    "ignored_opposing_force",
                    "Ignores the friction force.",
                ),
                _distractor(
                    _op("mul", _leaf("m"), _leaf("F1")),
                    "multiplied_instead_of_divided",
                    "Multiplies by the mass instead of dividing by it.",
                ),
                _distractor(
                    _op(
                        "neg",
                        _op(
                            "div",
                            _op("sub", _leaf("F1"), _leaf("F2")),
                            _leaf("m"),
                        ),
                    ),
                    "direction_sign_error",
                    "Points the acceleration the wrong way.",
                ),
            ],
        },
    )


def net_force_spec() -> SpecDict:
    """Mass and acceleration give the net force as a signed component."""
    return _spec(
        target="net_force",
        parameters=[
            _parameter("m", "mass", "kg", ["2", "5", "10"]),
            _parameter("a", "acceleration", "m/s^2", ["1.5", "2", "3"]),
        ],
        body={
            "mass": "m",
            "acceleration": {"param": "a", "direction": "positive"},
            "text": "A {m} crate accelerates at {a}.",
            "answer_form": "signed_component",
            "display": {"decimals": 2},
            "answer_recipe": _op("mul", _leaf("m"), _leaf("a")),
            "distractors": [
                _distractor(
                    _op("neg", _op("mul", _leaf("m"), _leaf("a"))),
                    "direction_sign_error",
                    "Gives the net force the wrong sign.",
                ),
                _distractor(
                    _op(
                        "add",
                        _op("mul", _leaf("m"), _leaf("a")),
                        _op("mul", _leaf("m"), _leaf("a")),
                    ),
                    "other",
                    "Doubles the product of mass and acceleration.",
                ),
                _distractor(
                    _op(
                        "div",
                        _op("mul", _leaf("m"), _leaf("a")),
                        _const("2"),
                    ),
                    "other",
                    "Halves the product of mass and acceleration.",
                ),
            ],
        },
    )


def mass_spec() -> SpecDict:
    """A net force and an acceleration give the mass."""
    return _spec(
        target="mass",
        parameters=[
            _parameter("F", "force", "N", ["10", "20"]),
            _parameter("a", "acceleration", "m/s^2", ["2", "4", "5"]),
        ],
        body={
            "net_force": {"param": "F", "direction": "positive"},
            "acceleration": {"param": "a", "direction": "positive"},
            "text": "A force of {F} acts on an object that accelerates at {a}.",
            "answer_form": "magnitude",
            "display": {"decimals": 2},
            "answer_recipe": _op("div", _leaf("F"), _leaf("a")),
            "distractors": [
                _distractor(
                    _op("mul", _leaf("F"), _leaf("a")),
                    "other",
                    "Multiplies the force by the acceleration.",
                ),
                _distractor(
                    _op("div", _leaf("a"), _const("2")),
                    "other",
                    "Halves the acceleration and reports it as the mass.",
                ),
                _distractor(
                    _op("div", _leaf("a"), _leaf("F")),
                    "inverted_ratio",
                    "Divides the acceleration by the force.",
                ),
            ],
        },
    )


def missing_force_spec() -> SpecDict:
    """Mass, acceleration and one known force give the unknown drag force."""
    return _spec(
        target="missing_force",
        parameters=[
            _parameter("m", "mass", "kg", ["1", "2", "3"]),
            _parameter("a", "acceleration", "m/s^2", ["2", "3"]),
            _parameter("F1", "force", "N", ["10", "20"]),
        ],
        body={
            "mass": "m",
            "forces": [
                {"param": "F1", "direction": "positive", "label": "push"},
            ],
            "acceleration": {"param": "a", "direction": "negative"},
            "unknown_force": {"direction": "negative", "label": "drag"},
            "text": (
                "A {m} block accelerates at {a} while a push of {F1} "
                "and a drag force act on it."
            ),
            "answer_form": "magnitude",
            "display": {"decimals": 0},
            "answer_recipe": _op(
                "add", _op("mul", _leaf("m"), _leaf("a")), _leaf("F1")
            ),
            "distractors": [
                _distractor(
                    _op("mul", _leaf("m"), _leaf("a")),
                    "reported_net_force",
                    "Reports the net force instead of the missing force.",
                ),
                _distractor(
                    _op("sub", _leaf("F1"), _op("mul", _leaf("m"), _leaf("a"))),
                    "direction_sign_error",
                    "Ignores the direction of the acceleration.",
                ),
                _distractor(
                    _op("mul", _const("2"), _leaf("F1")),
                    "other",
                    "Doubles the known force.",
                ),
            ],
        },
    )


SPEC_BUILDERS = (
    acceleration_from_forces_spec,
    net_force_spec,
    mass_spec,
    missing_force_spec,
)


def all_combinations(spec: SpecDict) -> list[dict[str, str]]:
    """Every authored parameter combination, in declared order."""
    names = [parameter["name"] for parameter in spec["parameters"]]
    value_lists = [parameter["values"] for parameter in spec["parameters"]]
    return [dict(zip(names, values, strict=True)) for values in product(*value_lists)]


class TextKeyedBlindParser:
    """A scripted blind parser that reads each representative variant correctly.

    Parse-back reads several rendered questions, so the scripted answer is looked
    up by the rendered text the request carries. Unknown text raises, so the gate
    refuses a variant it has no reading for instead of approving it.
    """

    provider, model = "scripted", "blind-parser"

    def __init__(
        self,
        item: Any,
        overrides: dict[str, object] | None = None,
    ) -> None:
        self.readings = {
            render_question(item, values): identity_reconstruction(
                PhysicsFidelitySubject(template=item, parameters=values)
            ).model_copy(update=overrides or {})
            for values in representative_variants(item)
        }
        self.calls = 0

    def generation_settings(self) -> dict[str, object]:
        return {"mode": "scripted"}

    def generate(self, request: Any) -> Any:
        from edcraft_validator.llm.usage import TokenUsage

        self.calls += 1
        self.last_usage = TokenUsage(input_tokens=11, output_tokens=3)
        text = request.messages[-1]["content"]
        reading = self.readings[text]
        return request.response_model.model_validate(reading.model_dump())
