"""Learner-facing text projection for shared template relevance.

The measurement, threshold and verdict live in the shared classifier. This
module only renders what a learner would actually see, so the same relevance
policy can judge a chemistry template without knowing anything about balancing.
"""

from __future__ import annotations

from edcraft_validator.domains.chemistry.catalogue import load_catalogue
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateCandidate,
)
from edcraft_validator.domains.chemistry.options import format_equation


def template_relevance_text(candidate: ChemistryTemplateCandidate) -> str:
    """Render the reusable task without answers, coefficients or distractors."""
    item = candidate.item
    target = (
        "balanced equation"
        if item.target.kind == "balanced_equation"
        else "single coefficient"
    )
    skeletons = "\n".join(
        "- "
        + format_equation(
            reaction.reactants,
            reaction.products,
            [1] * (len(reaction.reactants) + len(reaction.products)),
        )
        for reaction in candidate.catalogue.reactions
    )
    lead_in = f"Lead-in: {item.lead_in}\n" if item.lead_in else ""

    return (
        "Chemistry multiple-choice question template\n\n"
        f"Family: {_family_title(item.family)}\n"
        f"Target: {target}\n"
        f"{lead_in}"
        f"Reaction skeletons:\n{skeletons}\n"
        "Each generated question uses one reaction from this list.\n"
    )


def _family_title(family_id: str) -> str:
    """Use the catalogue title, falling back to the stable family id."""
    try:
        return load_catalogue().family(family_id).title
    except KeyError:
        return family_id


__all__ = ["template_relevance_text"]
