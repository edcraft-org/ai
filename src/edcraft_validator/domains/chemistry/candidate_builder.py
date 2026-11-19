"""Build chemistry template candidates from model-authored proposals.

The builder embeds a catalogue snapshot and selects one fixed set of wrong
choices from the authored pool before the required template checks run.
"""

from __future__ import annotations

from edcraft_validator.domains.chemistry.catalogue import (
    ReactionEntry,
    catalogue_sha256,
    load_catalogue,
)
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    CatalogueSnapshot,
    ChemistryTemplateCandidate,
    ChemistryTemplateContent,
    ChemistryTemplateRequest,
    ChemistryTemplateSpec,
    FamilySnapshot,
    ReactionSnapshot,
    reaction_ids,
)
from edcraft_validator.domains.chemistry.validation.isolation import run_isolated
from edcraft_validator.domains.domain_support import (
    build_template_id,
    content_sha256,
)
from edcraft_validator.validation.distractor_pool import (
    SURPLUS_RECIPES,
    DistractorPoolError,
)


def build_chemistry_candidate(
    request: ChemistryTemplateRequest, proposal: ChemistryTemplateContent
) -> ChemistryTemplateCandidate:
    """Build the canonical chemistry template from the model proposal."""
    item = proposal.item
    required = request.num_distractors
    expected = required + SURPLUS_RECIPES
    if len(item.distractors) != expected:
        raise DistractorPoolError(
            f"Expected exactly {expected} candidate recipes for "
            f"{required} distractors. Received {len(item.distractors)}."
        )

    catalogue = load_catalogue()
    family = catalogue.family(item.family)
    reactions = [catalogue.reaction(reaction_id) for reaction_id in reaction_ids(item)]
    snapshot = CatalogueSnapshot(
        catalogue_version=catalogue.catalogue_version,
        catalogue_sha256=catalogue_sha256(),
        family=FamilySnapshot(
            id=family.id,
            title=family.title,
            description=family.description,
        ),
        reactions=[_snapshot(reaction) for reaction in reactions],
    )
    selection = run_isolated(
        {
            "operation": "select_distractors",
            "template": ChemistryTemplateSpec(item=item, catalogue=snapshot).model_dump(
                mode="json"
            ),
            "required": required,
        }
    )
    failure = selection.get("selection_error")
    if isinstance(failure, str):
        raise DistractorPoolError(failure)
    indices = selection.get("indices")
    if (
        not isinstance(indices, list)
        or len(indices) != required
        or any(type(index) is not int or not 0 <= index < expected for index in indices)
        or indices != sorted(set(indices))
    ):
        raise ValueError("Chemistry worker returned an invalid distractor selection")
    item = item.model_copy(
        update={"distractors": [item.distractors[index] for index in indices]}
    )

    return ChemistryTemplateCandidate(
        template_id=build_template_id("chemistry", request, proposal),
        difficulty=request.difficulty,
        item=item,
        question_type="mcq",
        catalogue=snapshot,
    )


def template_sha256(candidate: ChemistryTemplateCandidate) -> str:
    """Identify the exact reusable content independently of any assessment."""
    return content_sha256(candidate)


def _snapshot(reaction: ReactionEntry) -> ReactionSnapshot:
    """Copy one catalogue reaction into the model-free snapshot shape."""
    return ReactionSnapshot.model_validate(reaction.model_dump())


__all__ = [
    "build_chemistry_candidate",
    "template_sha256",
]
