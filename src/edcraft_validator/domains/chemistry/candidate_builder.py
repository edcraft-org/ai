"""Build chemistry template candidates from model-authored proposals.

The candidate keeps the item, trims distractors beyond the requested number,
embeds the catalogue snapshot for the declared reactions in declared order and
derives a content identifier. Saved templates therefore never read the live
catalogue again.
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
    FamilySnapshot,
    ReactionSnapshot,
    reaction_ids,
)
from edcraft_validator.domains.domain_support import (
    build_template_id,
    content_sha256,
)


def build_chemistry_candidate(
    request: ChemistryTemplateRequest, proposal: ChemistryTemplateContent
) -> ChemistryTemplateCandidate:
    """Build the canonical chemistry template from the model proposal."""
    item = proposal.item
    if len(item.distractors) > request.num_distractors:
        item = item.model_copy(
            update={"distractors": item.distractors[: request.num_distractors]}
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
