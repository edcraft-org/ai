"""Learner-facing text projection for shared template relevance.

The measurement, threshold and verdict live in the shared classifier. This
module only renders what a learner would actually see, so the same relevance
policy can judge a physics template without knowing anything about forces.
"""

from __future__ import annotations

from edcraft_validator.domains.physics import text as physics_text
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsTemplateCandidate,
)
from edcraft_validator.domains.physics.quantities import QUANTITY_UNITS


def template_relevance_text(candidate: PhysicsTemplateCandidate) -> str:
    """Render the reusable task without answers, hints or distractor recipes."""
    template = candidate.item
    parameters = "; ".join(
        f"{parameter.name} ({parameter.quantity}, {QUANTITY_UNITS[parameter.quantity]})"
        f" in [{', '.join(parameter.values)}]"
        for parameter in template.parameters
    )
    assumptions = " ".join(physics_text.assumptions(template))

    return (
        "Physics multiple-choice question template\n\n"
        f"Topic: {template.topic}\n"
        f"Stem: {template.body.text}\n"
        f"Assumptions: {assumptions}\n"
        f"Question: {physics_text.question_sentence(template)}\n"
        f"Parameter values: {parameters}\n"
        "Each generated question substitutes one allowed value for every "
        "parameter.\n"
    )
