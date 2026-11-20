"""Exercise the Biology author wire format and request scope boundaries."""

import json

import pytest
from authoring_helpers import RequestPendingTools
from biology_helpers import conditional_count_pool_template
from pydantic import ValidationError

from edcraft_validator.application.authoring_api import summarize_authoring
from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.biology.biology_domain import BiologyDomain
from edcraft_validator.domains.biology.biology_schemas import BiologyTemplateRequest
from edcraft_validator.domains.biology.biology_types import BIOLOGY_CROSS_TOOL
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server


def request(prompt):
    return BiologyTemplateRequest(prompt=prompt, difficulty="medium", num_distractors=3)


def proposal(item):
    return {
        "proposal": {"item": item},
        "checks": [{"name": BIOLOGY_CROSS_TOOL, "arguments": {}}],
    }


def h2_item(case):
    return {
        "schema_version": "bio-h2/1",
        "cases": [case],
        "distractors": [1, 2, 3, 4, 5, 6],
    }


def test_offer_names_valid_enzymes_and_rejects_invented_ids() -> None:
    generation = BiologyDomain().generation_request(
        request("For H2, assess the effect of pure non-competitive inhibition on Vmax.")
    )
    schema = generation.response_model.model_json_schema()
    encoded = json.dumps(schema)
    assert '"skill.cell.noncompetitive"' in encoded
    assert '"catalogue_sha256"' not in encoded
    generation.response_model.model_validate(
        proposal(h2_item("skill.cell.noncompetitive"))
    )
    with pytest.raises(ValidationError, match="cell.enzyme.noncompetitive"):
        generation.response_model.model_validate(
            proposal(h2_item("cell.enzyme.noncompetitive"))
        )


@pytest.mark.parametrize(
    ("inhibitor", "matching", "other"),
    [
        ("non-competitive", "skill.cell.noncompetitive", "cell.inhibition"),
        ("competitive", "cell.inhibition", "skill.cell.noncompetitive"),
    ],
)
def test_explicit_inhibitor_type_rules_out_the_opposite_case(
    inhibitor, matching, other
) -> None:
    generation = BiologyDomain().generation_request(
        request(f"Assess how {inhibitor} inhibition affects an enzyme's activity.")
    )
    generation.response_model.model_validate(proposal(h2_item(matching)))
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(proposal(h2_item(other)))
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(
            proposal(conditional_count_pool_template())
        )


def test_comparison_does_not_force_a_single_inhibitor_type() -> None:
    generation = BiologyDomain().generation_request(
        request("Contrast how competitive and noncompetitive inhibitors change rate.")
    )
    generation.response_model.model_validate(proposal(h2_item("cell.inhibition")))
    generation.response_model.model_validate(
        proposal(h2_item("skill.cell.noncompetitive"))
    )


def test_visual_offer_distinguishes_tem_from_a_labelled_schematic() -> None:
    generation = BiologyDomain().generation_request(
        request(
            "Make an H2 MCQ with a transmission electron micrograph of mitochondria."
        )
    )
    text = generation.messages[0]["content"]
    assert "transmission electron micrograph" in text
    assert "skill.visual.mito_tem" in text
    generation.response_model.model_validate(proposal(h2_item("skill.visual.mito_tem")))
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(
            proposal(h2_item("skill.visual.organelle_compartments"))
        )
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(
            proposal(conditional_count_pool_template())
        )


@pytest.mark.parametrize(
    "prompt",
    [
        "Set a Genetics assessment where students draw their own annotated pedigree.",
        "Grade a practical by watching learners mount slides and focus a microscope.",
        "Create an essay assessment about biodiversity and grade the student's prose.",
    ],
)
def test_explicit_production_has_a_terminal_response_without_checks(prompt) -> None:
    class Author(RequestPendingTools):
        provider = "test"
        model = "scope"
        requests = 0

        def generate(self, generation):
            self.requests += 1
            return generation.response_model.model_validate(
                proposal(
                    {
                        "schema_version": "bio-unsupported/1",
                        "reason": "This assessment requires original learner work.",
                    }
                )
            )

    domain = BiologyDomain()
    generation = domain.generation_request(request(prompt))
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(proposal(h2_item("dihybrid.self")))

    author = Author()
    app = TemplateApplication(tool_client=FastMcpToolClient(create_validation_server()))
    result = app.author_template(request(prompt), domain=domain, provider=author)
    assert result.status == "needs_review"
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert result.artifact is None
    assert len(result.attempts) == author.requests == 1
    assert result.attempts[0].executions == []
    public_result = summarize_authoring(result)
    assert public_result.error.code == "UNSUPPORTED_REQUEST"
    assert public_result.error.message == result.reason


def test_interpreting_data_and_custom_monohybrid_can_still_be_offered() -> None:
    generation = BiologyDomain().generation_request(
        request("Create a custom one-gene monohybrid cross with reusable parameters.")
    )
    generation.response_model.model_validate(
        proposal(conditional_count_pool_template())
    )

    generation = BiologyDomain().generation_request(
        request("Write an MCQ on planning a practical that measures enzyme activity.")
    )
    schema = json.dumps(generation.response_model.model_json_schema())
    assert '"bio-h2/1"' in schema


def test_explicit_exclusions_do_not_require_those_formats() -> None:
    generation = BiologyDomain().generation_request(
        request(
            "Create a custom monohybrid question without an electron "
            "micrograph or essay."
        )
    )
    generation.response_model.model_validate(
        proposal(conditional_count_pool_template())
    )

    generation = BiologyDomain().generation_request(
        request("No multiple choice. Set an essay on coastal ecosystem change.")
    )
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(proposal(h2_item("climate.mangrove")))


@pytest.mark.parametrize(
    ("prompt", "matching", "nearby"),
    [
        (
            "Create an easy H2 Biology MCQ on what lets mitosis support growth, "
            "tissue repair and asexual reproduction while preserving the chromosome "
            "complement in both daughter cells.",
            "skill.genetic.mitosis_roles",
            "genetics.mitosis",
        ),
        (
            "Assess why mitotic division supports wound healing without changing "
            "chromosome number.",
            "skill.genetic.mitosis_roles",
            "skill.genetic.mitotic_stages",
        ),
        (
            "Ask students to put the events of mitosis in stage order.",
            "skill.genetic.mitotic_stages",
            "skill.genetic.mitosis_roles",
        ),
        (
            "Create a medium H2 Biology MCQ on how warming makes the seasonal "
            "insect peak advance in a food chain while arriving birds keep their "
            "usual arrival date. Ask what happens to insect food availability during "
            "the birds’ breeding season.",
            "skill.climate.food_chains",
            "climate.food",
        ),
        (
            "With an earlier spring, birds arrive on schedule after their insect prey "
            "peaks. Assess the likely consequences for food for their chicks.",
            "skill.climate.food_chains",
            "climate.food",
        ),
        (
            "Ask how warming shifts flowering relative to pollinator emergence "
            "and affects pollination and fruit set.",
            "climate.food",
            "skill.climate.food_chains",
        ),
        (
            "Create a hard H2 Biology MCQ comparing chemiosmosis across the "
            "thylakoid membrane and inner mitochondrial membrane. Ask which "
            "compartment accumulates protons and which compartment receives newly "
            "made ATP in each organelle.",
            "skill.energy.chemiosmosis_compartment_contrasts",
            "skill.energy.chemiosmosis_compare",
        ),
        (
            "In mitochondria, ask what role oxygen plays as the terminal acceptor "
            "in the electron transport chain and ATP production.",
            "energy.chemiosmosis",
            "skill.energy.chemiosmosis_compartment_contrasts",
        ),
    ],
)
def test_structured_task_offer_excludes_nearby_cases(prompt, matching, nearby) -> None:
    domain = BiologyDomain()
    generation = domain.generation_request(request(prompt))
    generation.response_model.model_validate(proposal(h2_item(matching)))
    mixed = h2_item(matching) | {"cases": [matching, nearby]}
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(proposal(mixed))


def test_hard_chi_square_with_supplied_counts_does_not_replace_the_givens() -> None:
    req = request(
        "Set an H2 inheritance data question where students must calculate "
        "chi-squared from expected and observed offspring counts and use a "
        "supplied 5% critical value to choose the statistical decision."
    ).model_copy(update={"difficulty": "hard"})
    generation = BiologyDomain().generation_request(req)
    generation.response_model.model_validate(
        proposal(h2_item("genetics.chi_statistic_below"))
    )
    assert "Difficulty note" in generation.messages[0]["content"]
    assert "derive expected counts" in generation.messages[0]["content"]
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(
            proposal(h2_item("skill.genetic.chi_df"))
        )


def test_chi_square_hard_model_reasoning_and_easier_control_have_separate_offers() -> (
    None
):
    domain = BiologyDomain()
    for difficulty, expected_ids, adjacent in (
        (
            "hard",
            ["genetics.chi_model_petal", "genetics.chi_model_leaf"],
            "genetics.chi_square",
        ),
        (
            "easy",
            ["genetics.chi_interpret_petal", "genetics.chi_interpret_leaf"],
            "genetics.chi_model_petal",
        ),
    ):
        req = request(
            "Create a Biology MCQ using chi-square to test inheritance model fit."
        )
        generation = domain.generation_request(
            req.model_copy(update={"difficulty": difficulty})
        )
        item = h2_item(expected_ids[0]) | {"cases": expected_ids}
        generation.response_model.model_validate(proposal(item))
        with pytest.raises(ValidationError):
            generation.response_model.model_validate(proposal(h2_item(adjacent)))


def test_scoped_offer_requests_clarification_when_constraints_cannot_be_matched() -> (
    None
):
    generation = BiologyDomain().generation_request(
        request(
            "Compare photosynthetic and mitochondrial chemiosmosis from experimental "
            "results after selectively dissipating each proton gradient."
        )
    )
    assert "experimental change" in generation.messages[0]["content"]
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(
            proposal(h2_item("skill.energy.chemiosmosis_compare"))
        )


@pytest.mark.parametrize(
    "prompt",
    [
        "Give observed and expected offspring counts and a critical value. "
        "Ask for the numerical chi-square statistic and the test conclusion.",
        "Set an MCQ with observed and expected offspring frequencies. "
        "Calculate χ² and decide whether to reject using a supplied threshold.",
    ],
)
def test_chi_square_statistic_and_decision_requires_both_outputs(prompt) -> None:
    generation = BiologyDomain().generation_request(request(prompt))
    for case in ("genetics.chi_statistic_below", "genetics.chi_statistic_above"):
        generation.response_model.model_validate(proposal(h2_item(case)))
    for adjacent in (
        "genetics.chi_square",
        "genetics.chi_model_petal",
        "genetics.chi_interpret_petal",
    ):
        with pytest.raises(ValidationError):
            generation.response_model.model_validate(proposal(h2_item(adjacent)))


def test_explicit_statistic_from_observations_with_a_threshold():
    from edcraft_validator.domains.biology.h2_task_scope import (
        CHI_SUPPLIED_COUNTS,
        task_scope,
    )

    scoped = task_scope(
        "For chi-square, ask for both a chi-square statistic from observed counts "
        "and the conclusion at a supplied threshold.",
        "hard",
    )
    assert scoped is not None and scoped.capability == CHI_SUPPLIED_COUNTS


@pytest.mark.parametrize(
    "prompt",
    [
        "Give observed counts of 24 and 16 and expected counts of 20 and 20. "
        "Ask for the chi-square statistic and the decision using a critical value.",
        "Use two phenotype classes. Provide observed and expected counts "
        "and ask students for the χ² statistic and conclusion.",
        "Use observed counts of 24 red and 16 white, with a model predicting "
        "equal counts. Ask for the chi-square statistic and the decision.",
        "Give students the observed and expected counts and ask them to calculate "
        "only the numeric chi-square statistic.",
        "From supplied observed and expected counts, calculate the χ² statistic "
        "without making a test decision.",
    ],
)
def test_chi_square_needs_review_when_givens_or_output_have_no_case(prompt) -> None:
    domain = BiologyDomain()
    request_data = request(prompt)
    generation = domain.generation_request(request_data)
    example = generation.messages[0]["content"].split(
        "Example complete JSON response:\n", 1
    )[1]
    domain_response = generation.response_model.model_validate_json(example)
    assert domain_response.proposal.item.schema_version == "bio-unsupported/1"
    with pytest.raises(ValueError, match="supplied data|two classes|statistic alone"):
        domain.build_candidate(request_data, domain_response.proposal)
    for case in ("genetics.chi_square", "genetics.chi_statistic_below"):
        with pytest.raises(ValidationError):
            generation.response_model.model_validate(proposal(h2_item(case)))


def test_h2_system_examples_use_the_live_response_envelope() -> None:
    req = request(
        "Set a chi-square MCQ with supplied observed and expected counts. "
        "Ask for a chi-square statistic and the test conclusion."
    ).model_copy(update={"num_distractors": 4})
    generation = BiologyDomain().generation_request(req)
    system = generation.messages[0]["content"]
    example = system.split("Example complete JSON response:\n", 1)[1].split("\n", 1)[0]
    encoded = json.loads(example)
    assert encoded.keys() == {"proposal", "checks"}
    parsed = generation.response_model.model_validate(encoded)
    assert parsed.proposal.item.cases == [
        "genetics.chi_statistic_below",
        "genetics.chi_statistic_above",
    ]
    assert parsed.proposal.item.distractors == [1, 2, 3, 4, 5, 6, 1]
    with pytest.raises(ValidationError):
        generation.response_model.model_validate(encoded["proposal"]["item"])
