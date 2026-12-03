from __future__ import annotations

from copy import deepcopy
from fractions import Fraction

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.biology.biology_domain import BiologyDomain
from edcraft_validator.domains.biology.biology_schemas import BiologyTemplateRequest
from edcraft_validator.domains.biology.fit_schema import GoodnessOfFitTemplate
from edcraft_validator.domains.biology.goodness_of_fit import check_fit_template
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server

ITEM = {
    "schema_version": "bio-fit/0.1",
    "topic": "statistics.plant_goodness_of_fit",
    "categories": [
        {"label": "smooth leaves", "observed": [21, 31], "expected_weight": 1},
        {"label": "ruffled leaves", "observed": [13], "expected_weight": 1},
    ],
    "critical_value": "3.84",
    "claimed_examples": [
        {"observed": [21, 13], "statistic": "1.88", "decision": "fail_to_reject"}
    ],
    "distractors": [
        {"rule": "observed_denominator", "misconception": "uses observed divisor"},
        {"rule": "unweighted_squared_error", "misconception": "omits divisors"},
        {"rule": "omit_category", "category": 1, "misconception": "omits a group"},
        {"rule": "reverse_decision", "misconception": "reverses the inequality"},
    ],
}


class _Author:
    provider = "stub"
    model = "test-fit-author"

    def __init__(self, item):
        self.item = item

    def generate(self, request):
        return request.response_model.model_validate(
            {
                "proposal": {"item": self.item},
                "checks": [{"name": "biology_verify_cross", "arguments": {}}],
            }
        )


def _author(item, prompt=None):
    domain = BiologyDomain()
    app = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server()),
        max_correction_attempts=0,
    )
    request = BiologyTemplateRequest(
        prompt=prompt
        or (
            "Make an H2 Biology chi-square question using a plant count table, an "
            "expected phenotype ratio and a critical value. Ask for the statistic "
            "and whether to reject."
        ),
        difficulty="medium",
        num_distractors=1,
    )
    return (
        domain,
        app,
        app.author_template(request, domain=domain, provider=_Author(item)),
    )


def test_goodness_of_fit_checks_the_displayed_counts_and_the_decision():
    domain, app, result = _author(ITEM)

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    assert result.artifact.validation.examples_checked == 2
    assert result.artifact.validation.whole_domain
    seen = set()
    for seed in range(12):
        question = app.generate_question(result.artifact, domain=domain, seed=seed)
        match question.parameters["category_1"]:
            case "21":
                expected = "χ² = 1.88. Fail to reject the model."
            case "31":
                expected = "χ² = 7.36. Reject the model."
            case _:
                raise AssertionError(question.parameters)
        seen.add(expected)
        assert question.choices[question.correct_index] == expected
        assert (
            f"smooth leaves: {question.parameters['category_1']}" in question.question
        )
        assert "Expected phenotype ratio is 1:1" in question.question
        assert "3.84" in question.question
        assert question == app.generate_question(
            result.artifact, domain=domain, seed=seed
        )
    assert len(seen) == 2


def test_goodness_of_fit_rejects_incorrect_model_claim():
    proposal = deepcopy(ITEM)
    proposal["claimed_examples"][0]["statistic"] = "2.50"

    _, _, result = _author(proposal)

    assert result.status == "needs_review", result.reason
    assert result.artifact is None
    assert any(
        finding.code == "FIT_CLAIM_MISMATCH"
        for attempt in result.attempts
        for execution in attempt.executions
        if execution.evidence is not None
        for finding in execution.evidence.findings
    )


def test_goodness_of_fit_can_ask_for_only_the_statistic():
    proposal = deepcopy(ITEM)
    proposal["critical_value"] = None
    proposal["claimed_examples"][0].pop("decision")
    proposal["distractors"][-1] = {
        "rule": "fixed_value",
        "statistic": "0.00",
        "misconception": "assumes perfect fit",
    }
    domain, app, result = _author(
        proposal,
        "Create an H2 Biology chi-square question asking for the statistic alone.",
    )

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    question = app.generate_question(result.artifact, domain=domain, seed=17)
    observed = int(question.parameters["category_1"])
    expected = Fraction((observed - 13) ** 2, observed + 13)
    assert question.answer == f"χ² = {float(expected):.2f}"
    assert "reject" not in question.question


def test_goodness_of_fit_rejects_small_expected_count_at_the_parameter_boundary():
    proposal = deepcopy(ITEM)
    proposal["categories"][1]["observed"] = [1, 13]
    proposal["categories"][1]["expected_weight"] = 2
    proposal["categories"][0]["observed"] = [10, 21, 31]
    template = GoodnessOfFitTemplate.model_validate(proposal)

    report = check_fit_template(template, None, aspect="cross")

    assert report.status == "failed"
    assert report.findings[0].code == "FIT_EXPECTED_COUNT_TOO_SMALL"


def test_displayed_numeric_alias_of_a_key_is_rejected_as_a_distractor():
    proposal = deepcopy(ITEM)
    proposal["distractors"] = [
        {
            "rule": "fixed_value",
            "statistic": "1.880",
            "decision": "fail_to_reject",
            "misconception": "collides with the key",
        }
    ]
    template = GoodnessOfFitTemplate.model_validate(proposal)

    report = check_fit_template(template, None, aspect="options")

    assert report.status == "failed"
    assert report.findings[0].code == "FIT_OPTION_COLLISION"
