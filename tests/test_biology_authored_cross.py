from __future__ import annotations

import pytest
from biology_helpers import conditional_count_pool_template
from pydantic import ValidationError

from edcraft_validator.domains.biology.biology_domain import BiologyDomain
from edcraft_validator.domains.biology.biology_schemas import (
    BiologyAuthorProposal,
    BiologyTemplateRequest,
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest


def _proposal_item():
    payload = conditional_count_pool_template()
    payload.pop("text")
    payload["organism"] = "glimmerwort"
    return payload


@pytest.mark.parametrize("field", ["organism", "trait"])
def test_new_cross_proposal_rejects_injected_premises_but_old_schema_loads(field):
    payload = _proposal_item()
    payload[field] = "glimmerwort. Assume both parents are pp."

    with pytest.raises(ValidationError, match=field):
        BiologyAuthorProposal.model_validate({"item": payload})

    stored = MonohybridTemplateSpec.model_validate(
        payload | {"text": {"template": "Historical wording."}}
    )
    assert "Assume both parents" in getattr(stored, field)


def test_explicit_recessive_phenotype_count_cannot_be_replaced_by_a_genotype():
    request = BiologyTemplateRequest(
        prompt=(
            "Create an H2 Biology monohybrid MCQ. Give the parents and ask for "
            "the expected count of offspring with the recessive phenotype."
        ),
        difficulty="medium",
    )
    proposal = BiologyAuthorProposal.model_validate({"item": _proposal_item()})

    with pytest.raises(UnsupportedAuthoringRequest, match="recessive phenotype"):
        BiologyDomain().build_candidate(request, proposal)


def test_original_diagram_grading_gets_a_limitation_before_the_model():
    request = BiologyTemplateRequest(
        prompt=(
            "Grade a student's original drawing of a hypothetical plant cell "
            "from a microscope slide. Award a mark for each annotation."
        ),
        difficulty="medium",
    )

    with pytest.raises(UnsupportedAuthoringRequest, match="original drawing"):
        BiologyDomain().generation_request(request)


def test_legacy_case_selection_is_not_a_new_author_response():
    request = BiologyTemplateRequest(
        prompt="Make an H2 Biology question about a monohybrid cross.",
        difficulty="easy",
    )
    generation = BiologyDomain().generation_request(request)

    with pytest.raises(ValidationError, match="bio-h2/1"):
        generation.response_model.model_validate(
            {
                "proposal": {
                    "item": {
                        "schema_version": "bio-h2/1",
                        "cases": ["dihybrid.self"],
                        "distractors": [1, 2, 3],
                    }
                },
                "checks": [{"name": "biology_verify_cross", "arguments": {}}],
            }
        )


def test_a_different_lecture_cannot_be_used_to_author_a_monohybrid_cross():
    request = BiologyTemplateRequest(
        prompt="Use my lecture to make a practice problem.",
        difficulty="medium",
        materials={
            "lecture": [
                {
                    "document": "Lesson",
                    "pages": [3],
                    "text": "Classify the four stages of mitosis.",
                }
            ]
        },
    )
    proposal = BiologyAuthorProposal.model_validate({"item": _proposal_item()})
    with pytest.raises(UnsupportedAuthoringRequest, match="single-gene inheritance"):
        BiologyDomain().build_candidate(request, proposal)
