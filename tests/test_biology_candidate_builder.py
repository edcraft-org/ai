"""Fixed-subset selection through the real biology recipe evaluator."""

from __future__ import annotations

import pytest
from biology_helpers import conditional_count_pool_template, ratio_template

from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateContent,
    BiologyTemplateRequest,
)
from edcraft_validator.domains.biology.candidate_builder import build_biology_candidate
from edcraft_validator.domains.biology.prompt_builder import (
    build_biology_generation_request,
)

REQUEST = BiologyTemplateRequest(
    prompt="A classroom inheritance question.", difficulty="easy"
)


def test_prompt_requests_six_recipes_for_three_final_distractors() -> None:
    generation = build_biology_generation_request(REQUEST)

    assert (
        "Candidate distractor recipes to supply: 6"
        in generation.messages[-1]["content"]
    )


def test_selection_replaces_a_key_collision_and_keeps_a_fixed_trio() -> None:
    proposal = BiologyTemplateContent(item=conditional_count_pool_template())

    candidate = build_biology_candidate(REQUEST, proposal)

    assert [item.rule for item in candidate.item.distractors] == [
        "uniform_genotype_classes",
        "complement",
        "reverse_condition",
    ]
    assert len(proposal.item.distractors) == 6


@pytest.mark.parametrize("offered", [5, 7])
def test_rejects_the_wrong_number_of_recipes(offered: int) -> None:
    payload = conditional_count_pool_template()
    pool = payload["distractors"]
    payload["distractors"] = (pool + pool)[:offered]
    proposal = BiologyTemplateContent(item=payload)

    with pytest.raises(ValueError, match="exactly 6.*" + str(offered)):
        build_biology_candidate(REQUEST, proposal)


def test_rejects_a_malformed_literal_even_when_it_could_be_discarded() -> None:
    payload = conditional_count_pool_template()
    payload["distractors"][0]["value"] = "half"
    proposal = BiologyTemplateContent(item=payload)

    with pytest.raises(ValueError, match="MALFORMED_ANSWER"):
        build_biology_candidate(REQUEST, proposal)


def test_rejects_an_inapplicable_rule_even_when_it_could_be_discarded() -> None:
    payload = conditional_count_pool_template()
    payload["distractors"][0] = {
        "rule": "phenotype_ratio_for_genotype",
        "misconception": "reports the phenotype ratio",
    }
    proposal = BiologyTemplateContent(item=payload)

    with pytest.raises(ValueError, match="INAPPLICABLE_DISTRACTOR_RULE"):
        build_biology_candidate(REQUEST, proposal)


def test_no_compatible_trio_reports_a_sampled_witness() -> None:
    payload = conditional_count_pool_template()
    payload["distractors"] = [payload["distractors"][0]] * 6
    proposal = BiologyTemplateContent(item=payload)

    with pytest.raises(ValueError, match="(?s)fixed.*key=.*60"):
        build_biology_candidate(REQUEST, proposal)


def test_ratio_selection_excludes_scaled_keys_and_duplicate_options() -> None:
    payload = ratio_template()
    values = ["4 Pp : 2 pp : 2 PP", "1 PP : 1 Pp : 2 pp", "2 PP : 2 Pp : 4 pp"]
    payload["distractors"] = [
        *(
            {"rule": "fixed_value", "value": value, "misconception": "wrong weighting"}
            for value in values
        ),
        payload["distractors"][0],
        {
            "rule": "fixed_value",
            "value": "2 PP : 1 Pp : 1 pp",
            "misconception": "reverses homozygotes",
        },
        {
            "rule": "fixed_value",
            "value": "1 PP : 1 Pp : 1 pp",
            "misconception": "equiprobable classes",
        },
    ]
    proposal = BiologyTemplateContent(item=payload)

    candidate = build_biology_candidate(REQUEST, proposal)

    assert candidate.item.distractors == [
        proposal.item.distractors[i] for i in (1, 3, 4)
    ]


def test_maximum_request_accepts_thirteen_recipes_and_freezes_ten() -> None:
    payload = ratio_template()
    payload["distractors"] = [
        {
            "rule": "fixed_value",
            "value": f"1 PP : {count} Pp : 1 pp",
            "misconception": "weights the middle class by the wrong count",
        }
        for count in range(3, 16)
    ]
    request = REQUEST.model_copy(update={"num_distractors": 10})
    generation = build_biology_generation_request(request)
    proposal = BiologyTemplateContent(item=payload)

    assert (
        "Candidate distractor recipes to supply: 13"
        in generation.messages[-1]["content"]
    )
    assert len(build_biology_candidate(request, proposal).item.distractors) == 10
