"""Build the frozen physics difficulty reference set.

The script constructs each template in code, runs the three production physics
checks, renders the seed-0 instance with the production generator and writes the
dataset plus a human review sheet. It never overwrites owner ratings that are
already filled in.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from edcraft_validator.domains.physics.checks import (
    validate_options,
    verify_item,
    verify_text,
)
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsTemplateCandidate,
    PhysicsTemplateSpec,
    PhysicsValidationSummary,
    ValidatedPhysicsTemplate,
)
from edcraft_validator.domains.physics.physics_types import PHYSICS_ITEM_TOOL
from edcraft_validator.domains.physics.question_generator import (
    generate_physics_question,
)
from edcraft_validator.validation.property_summary import property_details
from edcraft_validator.validation.validation_contracts import ValidationEvidence

ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "reference_sets" / "physics_templates"
DATASET_PATH = DATASET_DIR / "dataset.json"
REVIEW_PATH = DATASET_DIR / "review-sheet.md"
SECOND_RATER_PATH = DATASET_DIR / "astra-ratings.json"
RUBRIC_VERSION = "physics-1d-v0.1"
ASSESSMENT_CONDITIONS = (
    "Use a scientific calculator, with no time limit, and assume Newton's second "
    "law has been taught. Difficulty is assessed on the typical concrete expansion "
    "of the declared parameter family under these conditions."
)

DIMENSION_NAMES = (
    "model_setup",
    "relation_use",
    "direction_reasoning",
    "answer_discrimination",
)


def parameter(name: str, quantity: str, unit: str, values: list[str]) -> dict:
    return {"name": name, "quantity": quantity, "unit": unit, "values": values}


def leaf(name: str) -> dict:
    return {"param": name}


def const(value: str) -> dict:
    return {"const": value}


def op(name: str, *args: dict) -> dict:
    return {"op": name, "args": list(args)}


def add(*args: dict) -> dict:
    return op("add", *args)


def sub(left: dict, right: dict) -> dict:
    return op("sub", left, right)


def mul(*args: dict) -> dict:
    return op("mul", *args)


def div(left: dict, right: dict) -> dict:
    return op("div", left, right)


def neg(value: dict) -> dict:
    return op("neg", value)


def distractor(recipe: dict, misconception: str, explanation: str) -> dict:
    return {
        "recipe": recipe,
        "misconception": misconception,
        "explanation": explanation,
    }


def template(
    *,
    target: str,
    topic: str,
    positive: str,
    parameters: list[dict],
    body: dict,
) -> PhysicsTemplateSpec:
    return PhysicsTemplateSpec.model_validate(
        {
            "schema_version": "physics-1d/0.1",
            "topic": topic,
            "axis": {"orientation": "horizontal", "positive": positive},
            "parameters": parameters,
            "body": {"target": target, **body},
        }
    )


@dataclass(frozen=True)
class Item:
    family: str
    number: int
    target: str
    answer_form: str
    split: str
    level: str
    dimensions: dict[str, str]
    reason: str
    template: PhysicsTemplateSpec

    @property
    def question_id(self) -> str:
        return f"{self.family}-{self.number:02d}"


def item(
    *,
    family: str,
    number: int,
    target: str,
    answer_form: str,
    split: str,
    level: str,
    dimensions: dict[str, str],
    reason: str,
    template: PhysicsTemplateSpec,
) -> Item:
    return Item(
        family=family,
        number=number,
        target=target,
        answer_form=answer_form,
        split=split,
        level=level,
        dimensions=dimensions,
        reason=reason,
        template=template,
    )


def dims(
    model_setup: str,
    relation_use: str,
    direction_reasoning: str,
    answer_discrimination: str,
) -> dict[str, str]:
    return {
        "model_setup": model_setup,
        "relation_use": relation_use,
        "direction_reasoning": direction_reasoning,
        "answer_discrimination": answer_discrimination,
    }


def acceleration_single_force_items() -> list[Item]:
    family = "acceleration-single-force"
    split = "development"
    dimensions = dims("low", "low", "low", "low")

    positive = template(
        target="acceleration",
        topic="school.newton_second_law.acceleration",
        positive="right",
        parameters=[
            parameter("m", "mass", "kg", ["2", "4", "5"]),
            parameter("F", "force", "N", ["12", "20", "30"]),
        ],
        body={
            "mass": "m",
            "net_force": {"param": "F", "direction": "positive"},
            "text": "A {m} box has a net force of {F} acting on it.",
            "answer_form": "signed_component",
            "display": {"decimals": 2},
            "answer_recipe": div(leaf("F"), leaf("m")),
            "distractors": [
                distractor(
                    mul(leaf("m"), leaf("F")),
                    "multiplied_instead_of_divided",
                    "Multiplies the mass by the net force.",
                ),
                distractor(
                    div(mul(const("2"), leaf("F")), leaf("m")),
                    "other",
                    "Doubles the quotient of the net force and the mass.",
                ),
                distractor(
                    div(leaf("F"), mul(const("2"), leaf("m"))),
                    "other",
                    "Halves the quotient of the net force and the mass.",
                ),
            ],
        },
    )
    negative = template(
        target="acceleration",
        topic="school.newton_second_law.acceleration",
        positive="right",
        parameters=[
            parameter("m", "mass", "kg", ["2", "4", "5"]),
            parameter("F", "force", "N", ["12", "20", "30"]),
        ],
        body={
            "mass": "m",
            "net_force": {"param": "F", "direction": "negative"},
            "text": "A {m} box has a net force of {F} acting on it.",
            "answer_form": "signed_component",
            "display": {"decimals": 2},
            "answer_recipe": div(neg(leaf("F")), leaf("m")),
            "distractors": [
                distractor(
                    mul(leaf("m"), leaf("F")),
                    "multiplied_instead_of_divided",
                    "Multiplies the mass by the net force and drops the sign.",
                ),
                distractor(
                    div(mul(const("2"), neg(leaf("F"))), leaf("m")),
                    "other",
                    "Doubles the quotient and keeps the wrong sign.",
                ),
                distractor(
                    div(neg(leaf("F")), mul(const("2"), leaf("m"))),
                    "other",
                    "Halves the quotient and keeps the wrong sign.",
                ),
            ],
        },
    )
    fractional = template(
        target="acceleration",
        topic="school.newton_second_law.acceleration",
        positive="right",
        parameters=[
            parameter("m", "mass", "kg", ["2", "4", "5"]),
            parameter("F", "force", "N", ["5", "10", "15"]),
        ],
        body={
            "mass": "m",
            "net_force": {"param": "F", "direction": "positive"},
            "text": "A {m} trolley has a net force of {F} acting on it.",
            "answer_form": "signed_component",
            "display": {"decimals": 3},
            "answer_recipe": div(leaf("F"), leaf("m")),
            "distractors": [
                distractor(
                    mul(leaf("m"), leaf("F")),
                    "multiplied_instead_of_divided",
                    "Multiplies the mass by the net force.",
                ),
                distractor(
                    div(mul(const("2"), leaf("F")), leaf("m")),
                    "other",
                    "Doubles the quotient of the net force and the mass.",
                ),
                distractor(
                    div(leaf("F"), mul(const("2"), leaf("m"))),
                    "other",
                    "Halves the quotient of the net force and the mass.",
                ),
            ],
        },
    )

    return [
        item(
            family=family,
            number=1,
            target="acceleration",
            answer_form="signed_component",
            split=split,
            level="easy",
            dimensions=dimensions,
            reason=(
                "Nearest anchor is the easy net-force case. The net force is given "
                "directly, every answer is positive and whole or terminating, and "
                "the options fall to a magnitude check."
            ),
            template=positive,
        ),
        item(
            family=family,
            number=2,
            target="acceleration",
            answer_form="signed_component",
            split=split,
            level="easy",
            dimensions=dims("low", "low", "moderate", "low"),
            reason=(
                "Nearest anchor is the easy net-force case with one moderate "
                "direction step. The stem states that the net force points against "
                "the positive axis, so the learner keeps a negative sign through one "
                "substitution, while the options still fall to a magnitude check."
            ),
            template=negative,
        ),
        item(
            family=family,
            number=3,
            target="acceleration",
            answer_form="signed_component",
            split=split,
            level="easy",
            dimensions=dimensions,
            reason=(
                "Nearest anchor is the easy net-force case with awkward magnitudes. "
                "The relation is supplied, the values stay exact at three decimals, "
                "and the three options differ from the key in magnitude."
            ),
            template=fractional,
        ),
    ]


def acceleration_opposing_items() -> list[Item]:
    family = "acceleration-opposing-forces"
    split = "development"
    base_dimensions = dims("moderate", "low", "moderate", "moderate")

    whole = template(
        target="acceleration",
        topic="school.newton_second_law.acceleration",
        positive="right",
        parameters=[
            parameter("m", "mass", "kg", ["2", "4", "5"]),
            parameter("F1", "force", "N", ["20", "30", "40"]),
            parameter("F2", "force", "N", ["5", "10", "15"]),
        ],
        body={
            "mass": "m",
            "forces": [
                {"param": "F1", "direction": "positive", "label": "push"},
                {"param": "F2", "direction": "negative", "label": "drag"},
            ],
            "text": "A {m} cart has a push of {F1} and a drag of {F2} acting on it.",
            "answer_form": "magnitude_and_direction",
            "display": {"decimals": 2},
            "answer_recipe": div(sub(leaf("F1"), leaf("F2")), leaf("m")),
            "distractors": [
                distractor(
                    div(add(leaf("F1"), leaf("F2")), leaf("m")),
                    "added_opposing_forces",
                    "Adds the drag to the push instead of subtracting it.",
                ),
                distractor(
                    div(leaf("F1"), leaf("m")),
                    "ignored_opposing_force",
                    "Ignores the drag force.",
                ),
                distractor(
                    neg(div(sub(leaf("F1"), leaf("F2")), leaf("m"))),
                    "direction_sign_error",
                    "Keeps the magnitude and points the acceleration the wrong way.",
                ),
            ],
        },
    )
    decimal = template(
        target="acceleration",
        topic="school.newton_second_law.acceleration",
        positive="right",
        parameters=[
            parameter("m", "mass", "kg", ["4", "8"]),
            parameter("F1", "force", "N", ["20", "30"]),
            parameter("F2", "force", "N", ["5", "10"]),
        ],
        body={
            "mass": "m",
            "forces": [
                {"param": "F1", "direction": "positive", "label": "push"},
                {"param": "F2", "direction": "negative", "label": "drag"},
            ],
            "text": "A {m} crate has a push of {F1} and a drag of {F2} acting on it.",
            "answer_form": "magnitude_and_direction",
            "display": {"decimals": 3},
            "answer_recipe": div(sub(leaf("F1"), leaf("F2")), leaf("m")),
            "distractors": [
                distractor(
                    div(add(leaf("F1"), leaf("F2")), leaf("m")),
                    "added_opposing_forces",
                    "Adds the drag to the push instead of subtracting it.",
                ),
                distractor(
                    div(leaf("F1"), leaf("m")),
                    "ignored_opposing_force",
                    "Ignores the drag force.",
                ),
                distractor(
                    neg(div(sub(leaf("F1"), leaf("F2")), leaf("m"))),
                    "direction_sign_error",
                    "Keeps the magnitude and points the acceleration the wrong way.",
                ),
            ],
        },
    )
    varying = template(
        target="acceleration",
        topic="school.newton_second_law.acceleration",
        positive="right",
        parameters=[
            parameter("m", "mass", "kg", ["2", "4"]),
            parameter("F1", "force", "N", ["10", "30"]),
            parameter("F2", "force", "N", ["20", "5"]),
        ],
        body={
            "mass": "m",
            "forces": [
                {"param": "F1", "direction": "positive", "label": "push"},
                {"param": "F2", "direction": "negative", "label": "drag"},
            ],
            "text": "A {m} block has a push of {F1} and a drag of {F2} acting on it.",
            "answer_form": "magnitude_and_direction",
            "display": {"decimals": 2},
            "answer_recipe": div(sub(leaf("F1"), leaf("F2")), leaf("m")),
            "distractors": [
                distractor(
                    div(add(leaf("F1"), leaf("F2")), leaf("m")),
                    "added_opposing_forces",
                    "Adds the drag to the push instead of subtracting it.",
                ),
                distractor(
                    div(add(leaf("F1"), mul(const("2"), leaf("F2"))), leaf("m")),
                    "other",
                    "Adds twice the drag before dividing by the mass.",
                ),
                distractor(
                    neg(div(sub(leaf("F1"), leaf("F2")), leaf("m"))),
                    "direction_sign_error",
                    "Keeps the magnitude and reverses the direction.",
                ),
            ],
        },
    )

    reasons = (
        (
            "Nearest anchor is the medium two-force case. Two collinear forces must "
            "be combined, the stem states the drag direction, and the equal-magnitude "
            "sign-error option makes the learner check the direction."
        ),
        (
            "Nearest anchor is the medium two-force case with awkward magnitudes. "
            "Two collinear forces must be combined, the drag direction is stated, and "
            "the options separate only after the subtraction and the sign are kept."
        ),
        (
            "Nearest anchor is the medium two-force case with a direction that "
            "changes across the family. The learner must combine the forces, notice "
            "that the net force changes side, and use the sign-aware solution to "
            "discard the reversed option."
        ),
    )
    return [
        item(
            family=family,
            number=1,
            target="acceleration",
            answer_form="magnitude_and_direction",
            split=split,
            level="medium",
            dimensions=base_dimensions,
            reason=reasons[0],
            template=whole,
        ),
        item(
            family=family,
            number=2,
            target="acceleration",
            answer_form="magnitude_and_direction",
            split=split,
            level="medium",
            dimensions=base_dimensions,
            reason=reasons[1],
            template=decimal,
        ),
        item(
            family=family,
            number=3,
            target="acceleration",
            answer_form="magnitude_and_direction",
            split=split,
            level="medium",
            dimensions=dims("moderate", "low", "high", "high"),
            reason=reasons[2],
            template=varying,
        ),
    ]


def acceleration_three_forces_items() -> list[Item]:
    family = "acceleration-three-forces"
    split = "development"

    def build(
        number: int,
        positive: str,
        m_values: list[str],
        f1_values: list[str],
        f2_values: list[str],
        f3_values: list[str],
        level: str,
        dimensions: dict[str, str],
        reason: str,
    ) -> Item:
        spec = template(
            target="acceleration",
            topic="school.newton_second_law.acceleration",
            positive=positive,
            parameters=[
                parameter("m", "mass", "kg", m_values),
                parameter("F1", "force", "N", f1_values),
                parameter("F2", "force", "N", f2_values),
                parameter("F3", "force", "N", f3_values),
            ],
            body={
                "mass": "m",
                "forces": [
                    {"param": "F1", "direction": "positive", "label": "push"},
                    {"param": "F2", "direction": "positive", "label": "pull"},
                    {"param": "F3", "direction": "negative", "label": "drag"},
                ],
                "text": (
                    "A {m} crate has a push of {F1}, a pull of {F2} and a drag of "
                    "{F3} acting on it."
                ),
                "answer_form": "signed_component",
                "display": {"decimals": 2},
                "answer_recipe": div(
                    sub(add(leaf("F1"), leaf("F2")), leaf("F3")), leaf("m")
                ),
                "distractors": [
                    distractor(
                        div(add(add(leaf("F1"), leaf("F2")), leaf("F3")), leaf("m")),
                        "added_opposing_forces",
                        "Adds the drag to the other two forces.",
                    ),
                    distractor(
                        div(add(leaf("F1"), leaf("F2")), leaf("m")),
                        "ignored_opposing_force",
                        "Ignores the drag force.",
                    ),
                    distractor(
                        neg(
                            div(
                                sub(add(leaf("F1"), leaf("F2")), leaf("F3")),
                                leaf("m"),
                            )
                        ),
                        "direction_sign_error",
                        "Keeps the magnitude and reverses the direction.",
                    ),
                ],
            },
        )
        return item(
            family=family,
            number=number,
            target="acceleration",
            answer_form="signed_component",
            split=split,
            level=level,
            dimensions=dimensions,
            reason=reason,
            template=spec,
        )

    return [
        build(
            1,
            "right",
            ["2", "4", "5"],
            ["20", "30"],
            ["10", "15"],
            ["5", "10"],
            "hard",
            dims("high", "low", "moderate", "moderate"),
            (
                "Nearest anchor is the hard three-force case. Three forces must be "
                "combined, the drag direction is stated, and the three options use "
                "different force combinations before the division by the mass."
            ),
        ),
        build(
            2,
            "right",
            ["2", "4", "5"],
            ["10", "15"],
            ["5", "10"],
            ["45", "55"],
            "hard",
            dims("high", "low", "high", "moderate"),
            (
                "Nearest anchor is the hard three-force case with a net force that "
                "always points against the positive axis. The learner combines three "
                "forces and keeps a negative sign through the division."
            ),
        ),
        build(
            3,
            "right",
            ["2", "4", "5"],
            ["20", "30"],
            ["10", "15"],
            ["5", "50"],
            "hard",
            dims("high", "low", "high", "high"),
            (
                "Nearest anchor is the hard three-force case with a net force that "
                "changes side across the family. The full sign-aware solution is "
                "needed because the reversed option repeats the correct magnitude."
            ),
        ),
    ]


def acceleration_from_net_force_items() -> list[Item]:
    family = "acceleration-from-net-force"
    split = "development"

    def build(
        number: int,
        positive: str,
        m_values: list[str],
        f_values: list[str],
        decimals: int,
    ) -> PhysicsTemplateSpec:
        return template(
            target="acceleration",
            topic="school.newton_second_law.acceleration",
            positive=positive,
            parameters=[
                parameter("m", "mass", "kg", m_values),
                parameter("F", "force", "N", f_values),
            ],
            body={
                "mass": "m",
                "net_force": {"param": "F", "direction": "positive"},
                "text": "A {m} trolley has a net force of {F} acting on it.",
                "answer_form": "magnitude_and_direction",
                "display": {"decimals": decimals},
                "answer_recipe": div(leaf("F"), leaf("m")),
                "distractors": [
                    distractor(
                        mul(leaf("m"), leaf("F")),
                        "multiplied_instead_of_divided",
                        "Multiplies the mass by the net force.",
                    ),
                    distractor(
                        div(mul(const("2"), leaf("F")), leaf("m")),
                        "other",
                        "Doubles the quotient of the net force and the mass.",
                    ),
                    distractor(
                        div(leaf("F"), mul(const("2"), leaf("m"))),
                        "other",
                        "Halves the quotient of the net force and the mass.",
                    ),
                ],
            },
        )

    reason = (
        "Nearest anchor is the easy net-force case. The net force is supplied, the "
        "answer is positive and the options differ in magnitude, so the learner "
        "needs one substitution and one magnitude check."
    )
    return [
        item(
            family=family,
            number=1,
            target="acceleration",
            answer_form="magnitude_and_direction",
            split=split,
            level="easy",
            dimensions=dims("low", "low", "low", "low"),
            reason=reason,
            template=build(1, "right", ["2", "5", "10"], ["10", "20", "30"], 2),
        ),
        item(
            family=family,
            number=2,
            target="acceleration",
            answer_form="magnitude_and_direction",
            split=split,
            level="easy",
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy net-force case with the positive axis "
                "pointing left. Every answer is positive along that axis, so the "
                "direction wording adds no extra reasoning."
            ),
            template=build(2, "left", ["2", "4"], ["12", "20"], 2),
        ),
        item(
            family=family,
            number=3,
            target="acceleration",
            answer_form="magnitude_and_direction",
            split=split,
            level="easy",
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy net-force case with terminating "
                "fractions. The net force is supplied and the magnitude check still "
                "separates every option."
            ),
            template=build(3, "right", ["3", "6"], ["15", "30"], 3),
        ),
    ]


def net_force_single_items() -> list[Item]:
    family = "net-force-single"
    split = "held_out"

    def build(
        number: int,
        direction: str,
        m_values: list[str],
        a_values: list[str],
        decimals: int,
    ) -> PhysicsTemplateSpec:
        answer = mul(leaf("m"), leaf("a"))
        directed = answer if direction == "positive" else neg(answer)
        return template(
            target="net_force",
            topic="school.newton_second_law.net_force",
            positive="right",
            parameters=[
                parameter("m", "mass", "kg", m_values),
                parameter("a", "acceleration", "m/s^2", a_values),
            ],
            body={
                "mass": "m",
                "acceleration": {"param": "a", "direction": direction},
                "text": "A {m} trolley accelerates at {a}.",
                "answer_form": "magnitude_and_direction",
                "display": {"decimals": decimals},
                "answer_recipe": directed,
                "distractors": [
                    distractor(
                        neg(directed),
                        "direction_sign_error",
                        "Keeps the magnitude and reverses the direction.",
                    ),
                    distractor(
                        mul(const("2"), directed),
                        "other",
                        "Doubles the product of mass and acceleration.",
                    ),
                    distractor(
                        div(directed, const("2")),
                        "other",
                        "Halves the product of mass and acceleration.",
                    ),
                ],
            },
        )

    return [
        item(
            family=family,
            number=1,
            target="net_force",
            answer_form="magnitude_and_direction",
            split=split,
            level="easy",
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy net-force case. The mass and the "
                "acceleration are supplied, the product is a whole number and the "
                "options fall to a magnitude check."
            ),
            template=build(1, "positive", ["2", "5", "10"], ["1", "2", "3"], 2),
        ),
        item(
            family=family,
            number=2,
            target="net_force",
            answer_form="magnitude_and_direction",
            split=split,
            level="medium",
            dimensions=dims("low", "low", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium one-rule case. The acceleration points "
                "against the positive axis and the reversed option repeats the "
                "correct magnitude, so the direction rule is needed to eliminate it."
            ),
            template=build(2, "negative", ["2", "5", "10"], ["1", "2", "3"], 2),
        ),
        item(
            family=family,
            number=3,
            target="net_force",
            answer_form="magnitude_and_direction",
            split=split,
            level="easy",
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy net-force case with terminating "
                "magnitudes. The relation is supplied and the options differ in "
                "magnitude."
            ),
            template=build(3, "positive", ["2", "4"], ["1.5", "2.5"], 2),
        ),
    ]


def net_force_leftward_items() -> list[Item]:
    family = "net-force-leftward"
    split = "development"

    def build(
        number: int,
        positive: str,
        direction: str,
        m_values: list[str],
        a_values: list[str],
        decimals: int,
    ) -> PhysicsTemplateSpec:
        answer = mul(leaf("m"), leaf("a"))
        directed = answer if direction == "positive" else neg(answer)
        return template(
            target="net_force",
            topic="school.newton_second_law.net_force",
            positive=positive,
            parameters=[
                parameter("m", "mass", "kg", m_values),
                parameter("a", "acceleration", "m/s^2", a_values),
            ],
            body={
                "mass": "m",
                "acceleration": {"param": "a", "direction": direction},
                "text": "A {m} cart accelerates at {a}.",
                "answer_form": "signed_component",
                "display": {"decimals": decimals},
                "answer_recipe": directed,
                "distractors": [
                    distractor(
                        neg(directed),
                        "direction_sign_error",
                        "Reverses the sign of the net force.",
                    ),
                    distractor(
                        mul(const("2"), directed),
                        "other",
                        "Doubles the product of mass and acceleration.",
                    ),
                    distractor(
                        div(directed, const("2")),
                        "other",
                        "Halves the product of mass and acceleration.",
                    ),
                ],
            },
        )

    return [
        item(
            family=family,
            number=1,
            target="net_force",
            answer_form="signed_component",
            split=split,
            level="easy",
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy net-force case with the positive axis "
                "pointing left. The acceleration is along that axis, so the signed "
                "component is positive and one product settles the answer."
            ),
            template=build(1, "left", "positive", ["2", "5"], ["2", "3"], 2),
        ),
        item(
            family=family,
            number=2,
            target="net_force",
            answer_form="signed_component",
            split=split,
            level="medium",
            dimensions=dims("low", "low", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium one-rule case. The acceleration points "
                "left while the positive axis points right, and the reversed option "
                "keeps the same magnitude, so the signed component and the sign rule "
                "are both needed."
            ),
            template=build(2, "right", "negative", ["2", "4"], ["1.5", "2.5"], 2),
        ),
        item(
            family=family,
            number=3,
            target="net_force",
            answer_form="signed_component",
            split=split,
            level="medium",
            dimensions=dims("low", "low", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium one-rule case. The acceleration points "
                "right while the positive axis points left, so the signed component "
                "is negative and the reversed option needs the same sign rule."
            ),
            template=build(3, "left", "negative", ["2", "5"], ["2", "4"], 2),
        ),
    ]


def mass_single_items() -> list[Item]:
    family = "mass-single"
    split = "held_out"

    def build(
        number: int,
        f_values: list[str],
        a_values: list[str],
        decimals: int,
    ) -> PhysicsTemplateSpec:
        answer = div(leaf("F"), leaf("a"))
        return template(
            target="mass",
            topic="school.newton_second_law.mass",
            positive="right",
            parameters=[
                parameter("F", "force", "N", f_values),
                parameter("a", "acceleration", "m/s^2", a_values),
            ],
            body={
                "net_force": {"param": "F", "direction": "positive"},
                "acceleration": {"param": "a", "direction": "positive"},
                "text": "A net force of {F} acts on an object that accelerates at {a}.",
                "answer_form": "magnitude",
                "display": {"decimals": decimals},
                "answer_recipe": answer,
                "distractors": [
                    distractor(
                        mul(leaf("F"), leaf("a")),
                        "multiplied_instead_of_divided",
                        "Multiplies the force by the acceleration.",
                    ),
                    distractor(
                        div(leaf("a"), leaf("F")),
                        "inverted_ratio",
                        "Divides the acceleration by the force.",
                    ),
                    distractor(
                        div(leaf("F"), mul(const("2"), leaf("a"))),
                        "other",
                        "Halves the quotient of the force and the acceleration.",
                    ),
                ],
            },
        )

    return [
        item(
            family=family,
            number=1,
            target="mass",
            answer_form="magnitude",
            split=split,
            level="medium",
            dimensions=dims("low", "moderate", "low", "moderate"),
            reason=(
                "Nearest anchor is the medium one-rearrangement case. The learner "
                "rearranges F = m a for the mass, and the inverted ratio is the "
                "single rule that removes one option."
            ),
            template=build(1, ["10", "20", "40"], ["2", "4", "5"], 3),
        ),
        item(
            family=family,
            number=2,
            target="mass",
            answer_form="magnitude",
            split=split,
            level="medium",
            dimensions=dims("low", "moderate", "low", "moderate"),
            reason=(
                "Nearest anchor is the medium one-rearrangement case with larger "
                "multiples. The learner rearranges for the mass and uses the "
                "inverted-ratio option to test whether the division is the right "
                "way round."
            ),
            template=build(2, ["12", "24"], ["3", "6"], 3),
        ),
        item(
            family=family,
            number=3,
            target="mass",
            answer_form="magnitude",
            split=split,
            level="medium",
            dimensions=dims("low", "moderate", "low", "moderate"),
            reason=(
                "Nearest anchor is the medium one-rearrangement case with a wider "
                "pair of values. The relation is rearranged once and the options are "
                "separated by the direction of the division."
            ),
            template=build(3, ["20", "40"], ["4", "5", "8"], 3),
        ),
    ]


def mass_two_forces_items() -> list[Item]:
    family = "mass-two-forces"
    split = "development"

    def build(
        number: int,
        positive: str,
        direction: str,
        f1_values: list[str],
        f2_values: list[str],
        a_values: list[str],
        decimals: int,
    ) -> PhysicsTemplateSpec:
        acceleration = leaf("a") if direction == "positive" else neg(leaf("a"))
        third = (
            div(add(leaf("F1"), leaf("F2")), const("2"))
            if direction == "positive"
            else div(leaf("F2"), leaf("a"))
        )
        return template(
            target="mass",
            topic="school.newton_second_law.mass",
            positive=positive,
            parameters=[
                parameter("F1", "force", "N", f1_values),
                parameter("F2", "force", "N", f2_values),
                parameter("a", "acceleration", "m/s^2", a_values),
            ],
            body={
                "forces": [
                    {"param": "F1", "direction": "positive", "label": "push"},
                    {"param": "F2", "direction": "negative", "label": "drag"},
                ],
                "acceleration": {"param": "a", "direction": direction},
                "text": (
                    "A push of {F1} and a drag of {F2} act on an object that "
                    "accelerates at {a}."
                ),
                "answer_form": "magnitude",
                "display": {"decimals": decimals},
                "answer_recipe": div(sub(leaf("F1"), leaf("F2")), acceleration),
                "distractors": [
                    distractor(
                        div(add(leaf("F1"), leaf("F2")), leaf("a")),
                        "added_opposing_forces",
                        "Adds the two forces before dividing by the acceleration.",
                    ),
                    distractor(
                        div(leaf("F1"), leaf("a")),
                        "ignored_opposing_force",
                        "Ignores the drag force.",
                    ),
                    distractor(
                        third,
                        "other",
                        "Uses a different combination of the two forces.",
                    ),
                ],
            },
        )

    return [
        item(
            family=family,
            number=1,
            target="mass",
            answer_form="magnitude",
            split=split,
            level="medium",
            dimensions=dims("moderate", "high", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium two-force case with a rearrangement. "
                "The learner removes the drag from the push and then rearranges "
                "F = m a for the mass."
            ),
            template=build(
                1, "right", "positive", ["20", "30"], ["5", "10"], ["4", "5"], 2
            ),
        ),
        item(
            family=family,
            number=2,
            target="mass",
            answer_form="magnitude",
            split=split,
            level="medium",
            dimensions=dims("moderate", "high", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium two-force case with awkward "
                "magnitudes. The net force is formed first, then the mass follows "
                "from one rearrangement."
            ),
            template=build(
                2, "right", "positive", ["20", "40"], ["5", "15"], ["4", "8"], 3
            ),
        ),
        item(
            family=family,
            number=3,
            target="mass",
            answer_form="magnitude",
            split=split,
            level="hard",
            dimensions=dims("moderate", "high", "high", "high"),
            reason=(
                "Nearest anchor is the hard sign-aware case. The drag is larger than "
                "the push and the acceleration points left, so the learner must keep "
                "both negatives, remove the known forces and then rearrange for the "
                "mass."
            ),
            template=build(
                3, "right", "negative", ["5", "10"], ["25", "35"], ["2", "4"], 2
            ),
        ),
    ]


def missing_force_single_items() -> list[Item]:
    family = "missing-force-single"
    split = "development"

    def build(
        number: int,
        m_values: list[str],
        a_values: list[str],
        f_values: list[str],
    ) -> PhysicsTemplateSpec:
        answer = add(leaf("F"), mul(leaf("m"), leaf("a")))
        return template(
            target="missing_force",
            topic="school.newton_second_law.missing_force",
            positive="right",
            parameters=[
                parameter("m", "mass", "kg", m_values),
                parameter("a", "acceleration", "m/s^2", a_values),
                parameter("F", "force", "N", f_values),
            ],
            body={
                "mass": "m",
                "forces": [
                    {"param": "F", "direction": "positive", "label": "push"},
                ],
                "acceleration": {"param": "a", "direction": "negative"},
                "unknown_force": {"direction": "negative", "label": "drag"},
                "text": (
                    "A {m} block accelerates at {a}. A push of {F} acts on it and an "
                    "unknown drag acts on it."
                ),
                "answer_form": "magnitude",
                "display": {"decimals": 2},
                "answer_recipe": answer,
                "distractors": [
                    distractor(
                        mul(leaf("m"), leaf("a")),
                        "reported_net_force",
                        "Reports the net force instead of the unknown force.",
                    ),
                    distractor(
                        sub(leaf("F"), mul(leaf("m"), leaf("a"))),
                        "other",
                        "Subtracts the net force from the known force.",
                    ),
                    distractor(
                        add(leaf("F"), mul(const("2"), mul(leaf("m"), leaf("a")))),
                        "other",
                        "Adds twice the net force to the known force.",
                    ),
                ],
            },
        )

    return [
        item(
            family=family,
            number=1,
            target="missing_force",
            answer_form="magnitude",
            split=split,
            level="hard",
            dimensions=dims("high", "high", "moderate", "high"),
            reason=(
                "Nearest anchor is the hard missing-force case. The unknown drag must "
                "balance the known push and also supply the net force, while the "
                "acceleration points away from the positive axis."
            ),
            template=build(1, ["2", "3"], ["2", "3"], ["10", "20"]),
        ),
        item(
            family=family,
            number=2,
            target="missing_force",
            answer_form="magnitude",
            split=split,
            level="hard",
            dimensions=dims("high", "high", "moderate", "high"),
            reason=(
                "Nearest anchor is the hard missing-force case with larger known "
                "forces. The learner adds the net force to the known push before "
                "isolating the unknown force."
            ),
            template=build(2, ["2", "4"], ["2", "3"], ["15", "25"]),
        ),
        item(
            family=family,
            number=3,
            target="missing_force",
            answer_form="magnitude",
            split=split,
            level="hard",
            dimensions=dims("high", "high", "moderate", "high"),
            reason=(
                "Nearest anchor is the hard missing-force case with a wider mass "
                "range. The unknown is isolated from one known force, and the net "
                "force is added with the correct sign."
            ),
            template=build(3, ["3", "4"], ["2", "3"], ["20", "30"]),
        ),
    ]


def missing_force_two_known_items() -> list[Item]:
    family = "missing-force-two-known"
    split = "held_out"

    def build(
        number: int,
        m_values: list[str],
        a_values: list[str],
        f1_values: list[str],
        f2_values: list[str],
    ) -> PhysicsTemplateSpec:
        answer = add(sub(leaf("F1"), leaf("F2")), mul(leaf("m"), leaf("a")))
        return template(
            target="missing_force",
            topic="school.newton_second_law.missing_force",
            positive="right",
            parameters=[
                parameter("m", "mass", "kg", m_values),
                parameter("a", "acceleration", "m/s^2", a_values),
                parameter("F1", "force", "N", f1_values),
                parameter("F2", "force", "N", f2_values),
            ],
            body={
                "mass": "m",
                "forces": [
                    {"param": "F1", "direction": "positive", "label": "push"},
                    {"param": "F2", "direction": "negative", "label": "pull"},
                ],
                "acceleration": {"param": "a", "direction": "negative"},
                "unknown_force": {"direction": "negative", "label": "drag"},
                "text": (
                    "A {m} block accelerates at {a}. A push of {F1} and a pull of "
                    "{F2} act on it and an unknown drag acts on it."
                ),
                "answer_form": "magnitude",
                "display": {"decimals": 2},
                "answer_recipe": answer,
                "distractors": [
                    distractor(
                        add(leaf("F1"), mul(leaf("m"), leaf("a"))),
                        "ignored_opposing_force",
                        "Ignores the opposing pull.",
                    ),
                    distractor(
                        mul(leaf("m"), leaf("a")),
                        "reported_net_force",
                        "Reports the net force instead of the unknown force.",
                    ),
                    distractor(
                        sub(sub(leaf("F1"), leaf("F2")), mul(leaf("m"), leaf("a"))),
                        "other",
                        "Subtracts the net force from the two known forces.",
                    ),
                ],
            },
        )

    return [
        item(
            family=family,
            number=1,
            target="missing_force",
            answer_form="magnitude",
            split=split,
            level="hard",
            dimensions=dims("high", "high", "moderate", "high"),
            reason=(
                "Nearest anchor is the hard missing-force case with two known forces. "
                "The learner combines the push and the pull, adds the net force and "
                "then isolates the unknown drag."
            ),
            template=build(1, ["2", "3"], ["2", "3"], ["20", "30"], ["5", "10"]),
        ),
        item(
            family=family,
            number=2,
            target="missing_force",
            answer_form="magnitude",
            split=split,
            level="hard",
            dimensions=dims("high", "high", "moderate", "high"),
            reason=(
                "Nearest anchor is the hard missing-force case with larger known "
                "forces. Two known forces must be combined before the net force is "
                "added and the unknown isolated."
            ),
            template=build(2, ["2", "4"], ["2", "3"], ["30", "40"], ["10", "15"]),
        ),
        item(
            family=family,
            number=3,
            target="missing_force",
            answer_form="magnitude",
            split=split,
            level="hard",
            dimensions=dims("high", "high", "moderate", "high"),
            reason=(
                "Nearest anchor is the hard missing-force case with terminating "
                "decimals. The learner combines two known forces, adds the net force "
                "and isolates the unknown drag."
            ),
            template=build(3, ["2", "5"], ["1.5", "2"], ["35", "45"], ["5", "10"]),
        ),
    ]


def all_items() -> list[Item]:
    builders = (
        acceleration_single_force_items,
        acceleration_opposing_items,
        acceleration_three_forces_items,
        acceleration_from_net_force_items,
        net_force_single_items,
        net_force_leftward_items,
        mass_single_items,
        mass_two_forces_items,
        missing_force_single_items,
        missing_force_two_known_items,
    )
    items: list[Item] = []
    for builder in builders:
        items.extend(builder())
    return items


def candidate_for(entry: Item) -> PhysicsTemplateCandidate:
    return PhysicsTemplateCandidate(
        template_id=f"physics.reference.{entry.question_id}",
        difficulty=entry.level,
        item=entry.template,
    )


def check_template(entry: Item) -> list[str]:
    failures: list[str] = []
    for name, evidence in (
        ("item", verify_item(entry.template)),
        ("options", validate_options(entry.template)),
        ("text", verify_text(entry.template)),
    ):
        if evidence.status != "passed":
            findings = "; ".join(
                f"{finding.code}: {finding.message}" for finding in evidence.findings
            )
            failures.append(f"{name}: {findings}")
    return failures


def validated_item(entry: Item) -> ValidatedPhysicsTemplate:
    evidence = verify_item(entry.template)
    if evidence.status != "passed":
        raise ValueError(
            f"{entry.question_id} failed the item check: "
            + "; ".join(finding.message for finding in evidence.findings)
        )
    payload = property_details(evidence.details) | {
        "evidence": [ValidationEvidence(check=PHYSICS_ITEM_TOOL, status="passed")]
    }
    return ValidatedPhysicsTemplate(
        artifact_id=f"physics-reference-{entry.question_id}",
        template=candidate_for(entry),
        validation=PhysicsValidationSummary.model_validate(payload),
    )


def seed_zero_instance(entry: Item) -> dict[str, Any]:
    instance = generate_physics_question(validated_item(entry), 0)
    return {
        "question": instance.question,
        "options": [
            {"id": letter, "value": choice}
            for letter, choice in zip("ABCD", instance.choices, strict=True)
        ],
        "correct_option": "ABCD"[instance.correct_index],
        "answer": instance.answer,
        "parameters": instance.parameters,
    }


def load_owner_fields() -> dict[str, dict[str, Any]]:
    if not DATASET_PATH.exists():
        return {}
    previous = json.loads(DATASET_PATH.read_text())
    return {
        entry["question_id"]: {
            "owner_difficulty": entry.get("owner_difficulty"),
            "owner_dimensions": entry.get("owner_dimensions"),
            "owner_notes": entry.get("owner_notes"),
        }
        for entry in previous.get("questions", [])
    }


def build_dataset(items: list[Item]) -> dict[str, Any]:
    owners = load_owner_fields()
    questions = []
    for entry in items:
        owner = owners.get(entry.question_id, {})
        questions.append(
            {
                "question_id": entry.question_id,
                "family": entry.family,
                "target": entry.target,
                "answer_form": entry.answer_form,
                "split": entry.split,
                "template": entry.template.model_dump(mode="json"),
                "instance": seed_zero_instance(entry),
                "proposed_difficulty": entry.level,
                "proposed_dimensions": entry.dimensions,
                "proposed_reason": entry.reason,
                "owner_difficulty": owner.get("owner_difficulty"),
                "owner_dimensions": owner.get("owner_dimensions"),
                "owner_notes": owner.get("owner_notes"),
            }
        )
    return {
        "dataset_id": "physics-template-difficulty-2026-11-17-physics-1d-v0.1",
        "rubric_version": RUBRIC_VERSION,
        "assessment_conditions": ASSESSMENT_CONDITIONS,
        "review_metadata": {
            "status": "proposed, awaiting owner review",
            "reviewer_count": 1,
            "reviewer": "project owner",
            "independent_second_rater": False,
            "note": (
                "Proposed ratings are AI drafted. They become reference labels only "
                "after the project owner reviews and fills the owner fields."
            ),
        },
        "questions": questions,
    }


def _second_ratings() -> dict[str, dict[str, Any]]:
    """Blind ratings from the second AI rater, when they have been recorded."""
    if not SECOND_RATER_PATH.exists():
        return {}
    recorded = json.loads(SECOND_RATER_PATH.read_text())
    return {rating["question_id"]: rating for rating in recorded["ratings"]}


def render_review_sheet(dataset: dict[str, Any]) -> str:
    second = _second_ratings()
    lines = [
        "# Physics difficulty review sheet",
        "",
        "Rubric version: `physics-1d-v0.1`.",
        "",
        "Proposed ratings are AI drafted and become reference labels only after",
        "owner review. For each item, read the question and options first, then",
        "compare your own rating with the ratings below it. Rater A drafted the",
        "proposal. Rater B rated blind, without seeing rater A.",
        "",
    ]
    for entry in dataset["questions"]:
        lines.extend(
            [
                f"## {entry['question_id']}",
                "",
                f"Family: `{entry['family']}`  ",
                f"Target: `{entry['target']}`  ",
                f"Answer form: `{entry['answer_form']}`  ",
                f"Split: `{entry['split']}`",
                "",
                f"**Question.** {entry['instance']['question']}",
                "",
            ]
        )
        for option in entry["instance"]["options"]:
            marker = (
                " (correct)"
                if option["id"] == entry["instance"]["correct_option"]
                else ""
            )
            lines.append(f"- {option['id']}. {option['value']}{marker}")
        lines.extend(
            [
                "",
                f"Correct option: **{entry['instance']['correct_option']}**",
                "",
                f"Proposed level: **{entry['proposed_difficulty']}**  ",
                "Proposed dimensions: "
                + ", ".join(
                    f"{name}={value}"
                    for name, value in entry["proposed_dimensions"].items()
                ),
                "",
                f"Proposed reason: {entry['proposed_reason']}",
                "",
            ]
        )
        rating = second.get(entry["question_id"])
        if rating is not None:
            lines.extend(
                [
                    f"Rater B level: **{rating['difficulty']}**"
                    f" (confidence {rating['confidence']:.2f})  ",
                    "Rater B dimensions: "
                    + ", ".join(
                        f"{name}={value}"
                        for name, value in rating["dimensions"].items()
                    ),
                    "",
                    f"Rater B reason: {rating['reason']}",
                    "",
                ]
            )
        lines.extend(
            [
                "Your level:",
                "",
                "Your dimensions:",
                "",
                "Notes:",
                "",
                "---",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    items = all_items()
    failures: list[str] = []
    for entry in items:
        problems = check_template(entry)
        if problems:
            failures.append(f"{entry.question_id}: " + " | ".join(problems))
    if failures:
        raise SystemExit("template checks failed:\n" + "\n".join(failures))

    dataset = build_dataset(items)
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    DATASET_PATH.write_text(json.dumps(dataset, indent=2) + "\n")
    REVIEW_PATH.write_text(render_review_sheet(dataset))
    print(f"wrote {len(dataset['questions'])} questions to {DATASET_PATH}")
    print(f"wrote review sheet to {REVIEW_PATH}")


if __name__ == "__main__":
    main()
