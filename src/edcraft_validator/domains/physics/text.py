"""Stem rendering and stem checks for physics templates.

The application owns the question sentence and the assumptions. This module
renders the authored stem, appends those fixed parts, and reports stem defects
that would show an unchecked number or a second question to the learner.
"""

from __future__ import annotations

import re

from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from edcraft_validator.domains.physics.quantities import DISPLAY_UNITS

PLACEHOLDER_MISSING = "PLACEHOLDER_MISSING"
PLACEHOLDER_REPEATED = "PLACEHOLDER_REPEATED"
PLACEHOLDER_UNKNOWN = "PLACEHOLDER_UNKNOWN"
LITERAL_NUMBER_IN_TEXT = "LITERAL_NUMBER_IN_TEXT"
QUESTION_IN_STEM = "QUESTION_IN_STEM"

_PLACEHOLDER = re.compile(r"\{([A-Za-z][A-Za-z0-9_]{0,15})\}")
_OPPOSITE: dict[str, str] = {"right": "left", "left": "right"}


def placeholders(text: str) -> list[str]:
    """Return every ``{name}`` placeholder in order, including repeats."""
    return [match.group(1) for match in _PLACEHOLDER.finditer(text)]


def render_stem(spec: PhysicsTemplateSpec, combination: dict[str, str]) -> str:
    """Render the authored stem with each parameter's value and direction."""
    rendered = _rendered_parameters(spec, combination)

    def replace(match: re.Match[str]) -> str:
        name = match.group(1)
        return rendered.get(name, match.group(0))

    return _PLACEHOLDER.sub(replace, spec.body.text)


def assumptions(spec: PhysicsTemplateSpec) -> list[str]:
    """The fixed assumptions the application adds to every question."""
    body = spec.body
    items = [
        f"Take {spec.axis.positive} as the positive direction.",
        "All forces act along one horizontal line.",
    ]
    if body.net_force is not None:
        items.append(
            "The net force given is the resultant of all horizontal forces on "
            "the object."
        )
    else:
        items.append(
            "The forces described are the only horizontal forces acting on the object."
        )
    return items


def question_sentence(spec: PhysicsTemplateSpec) -> str:
    """The fixed question the application adds after the stem."""
    body = spec.body
    target = body.target
    if target == "mass":
        return "What is the mass of the object?"
    if target == "missing_force":
        label = body.unknown_force.label if body.unknown_force else "unknown"
        return f"What is the magnitude of the {label} force?"
    noun = "acceleration" if target == "acceleration" else "net force"
    if body.answer_form == "magnitude_and_direction":
        return f"What is the magnitude and direction of the object's {noun}?"
    return (
        f"What is the object's {noun} along the positive direction? A negative "
        "value means it points the other way."
    )


def render_question(spec: PhysicsTemplateSpec, combination: dict[str, str]) -> str:
    """Stem, assumptions and question sentence as one learner-facing string."""
    parts = [render_stem(spec, combination)]
    parts.extend(assumptions(spec))
    parts.append(question_sentence(spec))
    return " ".join(parts)


def text_findings(spec: PhysicsTemplateSpec) -> list[tuple[str, str]]:
    """Report stem defects. An empty list means the stem passes."""
    text = spec.body.text
    declared = [parameter.name for parameter in spec.parameters]
    found = placeholders(text)
    bare = _PLACEHOLDER.sub("", text)
    findings: list[tuple[str, str]] = []

    for name in declared:
        count = found.count(name)
        if count == 0:
            findings.append(
                (
                    PLACEHOLDER_MISSING,
                    f"the stem never shows the parameter {{{name}}}",
                )
            )
        elif count > 1:
            findings.append(
                (
                    PLACEHOLDER_REPEATED,
                    f"the stem shows the parameter {{{name}}} {count} times",
                )
            )

    for name in dict.fromkeys(found):
        if name not in declared:
            findings.append(
                (
                    PLACEHOLDER_UNKNOWN,
                    f"the stem uses {{{name}}}, which is not a declared parameter",
                )
            )

    if "{" in bare or "}" in bare:
        findings.append(
            (
                PLACEHOLDER_UNKNOWN,
                "the stem contains a brace that is not a whole {name} placeholder",
            )
        )

    if any(character.isdigit() for character in bare):
        findings.append(
            (
                LITERAL_NUMBER_IN_TEXT,
                "the stem shows a number outside a placeholder; every number must "
                "come from a declared parameter",
            )
        )

    if "?" in bare:
        findings.append(
            (
                QUESTION_IN_STEM,
                "the stem contains a question mark; the application adds the "
                "question sentence",
            )
        )
    return findings


def _rendered_parameters(
    spec: PhysicsTemplateSpec, combination: dict[str, str]
) -> dict[str, str]:
    body = spec.body
    rendered: dict[str, str] = {}
    if body.mass is not None:
        rendered[body.mass] = f"{_value(combination, body.mass)} kg"
    if body.net_force is not None:
        rendered[body.net_force.param] = _force_text(
            combination,
            body.net_force.param,
            body.net_force.direction,
            spec.axis.positive,
        )
    for force in body.forces or []:
        rendered[force.param] = _force_text(
            combination, force.param, force.direction, spec.axis.positive
        )
    if body.acceleration is not None:
        rendered[body.acceleration.param] = (
            f"{_value(combination, body.acceleration.param)} "
            f"{DISPLAY_UNITS['m/s^2']} to the "
            f"{_direction(body.acceleration.direction, spec.axis.positive)}"
        )
    return rendered


def _force_text(
    combination: dict[str, str],
    name: str,
    direction: str,
    axis_positive: str,
) -> str:
    return (
        f"{_value(combination, name)} {DISPLAY_UNITS['N']} to the "
        f"{_direction(direction, axis_positive)}"
    )


def _direction(direction: str, axis_positive: str) -> str:
    if direction == "positive":
        return axis_positive
    return _OPPOSITE[axis_positive]


def _value(combination: dict[str, str], name: str) -> str:
    if name not in combination:
        raise ValueError(f"combination is missing a value for {name!r}")
    return combination[name]
