"""Build biology template candidates from model-authored proposals.

The candidate keeps the monohybrid item, trims distractors beyond the requested
number and derives a content identifier. Every saved distractor then appears in
each generated question.
"""

from __future__ import annotations

from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateCandidate,
    BiologyTemplateContent,
    BiologyTemplateRequest,
)
from edcraft_validator.domains.domain_support import (
    build_template_id,
    content_sha256,
)


def build_biology_candidate(
    request: BiologyTemplateRequest, proposal: BiologyTemplateContent
) -> BiologyTemplateCandidate:
    """Build the canonical biology template from a model proposal.

    Every saved distractor appears in every generated question, so extra
    distractors beyond the requested number are dropped here. Too few is left
    for the application to report.
    """
    item = proposal.item
    if len(item.distractors) > request.num_distractors:
        item = item.model_copy(
            update={"distractors": item.distractors[: request.num_distractors]}
        )

    return BiologyTemplateCandidate(
        template_id=build_template_id("biology", request, proposal),
        difficulty=request.difficulty,
        item=item,
        question_type="mcq",
    )


def template_sha256(candidate: BiologyTemplateCandidate) -> str:
    """Identify the exact reusable content independently of any assessment."""
    return content_sha256(candidate)
