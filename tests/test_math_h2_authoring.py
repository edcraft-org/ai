from __future__ import annotations

from copy import deepcopy
from fractions import Fraction

import pytest
from math_helpers import derivative_ir_template, ir_mul, ir_num, quadratic_ir_template

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.authoring_materials import (
    AuthoringMaterials,
    SourcePassage,
)
from edcraft_validator.domains.domain_modes import load_artifact
from edcraft_validator.domains.math.ir.instantiate import (
    render_item_text,
    substitute_item,
)
from edcraft_validator.domains.math.ir.schema import Expr, MathTemplateSpec
from edcraft_validator.domains.math.math_domain import MathDomain
from edcraft_validator.domains.math.math_schemas import MathTemplateRequest
from edcraft_validator.domains.math.validation.harness import validate_template
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server


def _variance(sum_squares: list[str] | None = None) -> MathTemplateSpec:
    return MathTemplateSpec.model_validate(
        {
            "topic": "h2.math.unbiased_variance",
            "parameters": [{"name": "q", "values": sum_squares or ["10", "18", "26"]}],
            "body": {
                "topic": "h2.math.unbiased_variance",
                "symbols": [],
                "givens": [],
                "goal": {
                    "kind": "sample_variance",
                    "sample_summary": {
                        "size": {"num": "2"},
                        "total": {"num": "4"},
                        "squared_total": {"param": "q"},
                    },
                },
                "answer_recipe": {
                    "kind": "numeric",
                    "items": [{"op": "sub", "args": [{"param": "q"}, {"num": "8"}]}],
                },
                "distractors": [{"value": {"num": "1"}, "misconception": "n divisor"}],
                "text": {
                    "template": "Find the unbiased variance estimate. {sample_summary}"
                },
            },
        }
    )


def test_variance_checks_visible_totals_at_each_parameter_boundary():
    template = _variance()

    report = validate_template(template)

    assert report.passed, report.report.findings
    assert report.whole_domain
    assert report.examples_checked == 3
    assert all(
        check.evidence["method"] == "statistics.unbiased_sample_variance"
        for check in report.report.checks
    )
    assert render_item_text(template.body, {"q": Fraction(18)}) == (
        "Find the unbiased variance estimate. n = 2, Σx = 4, Σx² = 18"
    )


def test_variance_rejects_model_key_and_distractor_that_fail_the_independent_check():
    template = _variance()
    assert template.body.answer_recipe is not None
    correct = template.body.answer_recipe.items[0]
    template.body.answer_recipe.items = [ir_num(1)]
    template.body.distractors[0].value = correct

    report = validate_template(template)

    assert not report.passed
    findings = " ".join(report.report.findings)
    assert "incorrect" in findings
    assert "distractor answers the problem correctly" in findings


def test_math_selects_a_checked_reserve_when_a_canonical_option_equals_the_key():
    proposal = _variance().model_dump(mode="json")
    body = proposal["body"]
    body["text"]["template"] = "Use a sample size of 5."
    correct = body["answer_recipe"]["items"][0]
    body["distractors"] = [
        {"value": correct, "misconception": "collides with the key"},
        {"value": {"num": "1"}, "misconception": "usable reserve"},
        {"value": {"num": "1.0"}, "misconception": "equivalent reserve"},
        {"value": {"num": "0"}, "misconception": "assumes no spread"},
    ]

    result, _, app = _author(
        "Use summary totals to estimate the unbiased sample variance.",
        {"item": proposal},
    )

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    assert [
        option.misconception
        for option in result.artifact.template.item.body.distractors
    ] == ["usable reserve"]
    question = app.generate_question(result.artifact, domain=MathDomain(), seed=1)
    assert "n = 2" in question.question and "size of 5" not in question.question


def test_variance_rejects_impossible_sample_totals_at_the_boundary():
    report = validate_template(_variance(["7", "10", "18"]))

    assert not report.passed
    assert "inconsistent" in " ".join(report.report.findings)


def test_coded_totals_are_rendered_and_variance_is_rescaled_exactly():
    template = _variance()
    summary = template.body.goal.sample_summary
    recipe = template.body.answer_recipe
    assert summary is not None and recipe is not None
    summary.origin = ir_num(30)
    summary.scale = ir_num(-2)
    recipe.items = [ir_mul(ir_num(4), recipe.items[0])]

    report = validate_template(template)

    assert report.passed, report.report.findings
    first = report.report.checks[0].evidence["details"]
    assert first["expected_variance"] == "8"
    assert render_item_text(template.body, {"q": Fraction(10)}).endswith(
        "y = (x - 30)/(-2). n = 2, Σy = 4, Σy² = 10"
    )


class _MathAuthor:
    provider = "scripted"
    model = "test-math-author"

    def __init__(self, proposal):
        self.proposal = deepcopy(proposal)
        if self.proposal and self.proposal.get("item"):
            body = self.proposal["item"]["body"]
            body["distractors"] = (body["distractors"] * 4)[:4]
        self.prompt = None

    def generate(self, request):
        self.prompt = request.messages
        if request.schema_name == "template_revision":
            return request.response_model.model_validate(self.proposal)
        return request.response_model.model_validate(
            {
                "proposal": self.proposal,
                "checks": [{"name": "math_verify_item_spec", "arguments": {}}],
            }
        )


def _author(prompt, proposal, *, materials=None):
    domain = MathDomain()
    provider = _MathAuthor(proposal)
    app = TemplateApplication(tool_client=FastMcpToolClient(create_validation_server()))
    result = app.author_template(
        MathTemplateRequest(
            prompt=prompt, difficulty="hard", num_distractors=1, materials=materials
        ),
        domain=domain,
        provider=provider,
    )
    return result, provider, app


def test_h2_math_authors_checked_variance_and_renders_only_declared_totals():
    template = _variance()
    # A second, unchecked sample description from the author would change the
    # problem. The operation's renderer uses only the declared sample totals.
    template.body.text.template = "Use n = 5 and a squared total of 100."
    prompt = "H2 Mathematics. Use summary totals to estimate variance without bias."
    result, provider, app = _author(prompt, {"item": template.model_dump(mode="json")})

    assert result.status == "checked", result.reason
    assert prompt in provider.prompt[1]["content"]
    assert "sample_variance" in provider.prompt[0]["content"]
    assert set(result.fixed_plan) == {"math_verify_item_spec", "math_validate_options"}
    artifact = result.artifact
    domain = MathDomain()
    assert artifact is not None
    reloaded = load_artifact(domain, artifact.model_dump_json())
    assert reloaded == artifact
    for seed in (0, 11, 42):
        question = app.generate_question(reloaded, domain=domain, seed=seed)
        assert question == app.generate_question(reloaded, domain=domain, seed=seed)
        q = int(question.parameters["q"])
        assert question.answer == str(q - 8)
        assert f"n = 2, Σx = 4, Σx² = {q}" in question.question
        assert "n = 5" not in question.question


def test_h2_math_does_not_accept_an_easier_substitute_for_sample_variance():
    prompt = "H2 Mathematics. Ask for the unbiased estimate of population variance."
    proposal = {"item": quadratic_ir_template().model_dump(mode="json")}

    result, _, _ = _author(prompt, proposal)

    assert result.status == "needs_review", result.reason
    assert result.artifact is None
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert "summary" in result.reason


def test_h2_math_reports_the_missing_typed_operation():
    result, _, _ = _author(
        "H2 Mathematics. Select a vector equation for the intersection of planes.",
        {"limitation": "The math checker cannot express the line of intersection."},
    )

    assert result.status == "needs_review", result.reason
    assert result.artifact is None
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert "line of intersection" in result.reason


def test_math_reports_an_unsupported_operation_without_an_h2_qualifier():
    result, _, _ = _author(
        "Use eigenvalues to assess diagonalizability of a matrix.",
        {"limitation": "The current math checker has no eigenvalue operation."},
    )
    assert result.status == "needs_review"
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert "eigenvalue" in result.reason


def test_sourced_university_math_uses_the_checked_symbolic_stem():
    template = derivative_ir_template()
    template.body.text.template = "Apply a formula to find the limits."
    result, _, app = _author(
        "Use my university lecture to test differentiation.",
        {"item": template.model_dump(mode="json")},
        materials=AuthoringMaterials(
            lecture=[
                SourcePassage(document="Calculus", pages=[2], text="The power rule.")
            ]
        ),
    )

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    assert "math_verify_text_fidelity" not in result.fixed_plan
    question = app.generate_question(result.artifact, domain=MathDomain(), seed=3)
    assert "Find the derivative of" in question.question


@pytest.mark.parametrize(
    "prompt",
    (
        "Write a question based on the uploaded lecture.",
        "Create a multiple-choice question on sample variance. "
        "Use the reviewed lecture material.",
    ),
)
def test_sourced_math_rejects_a_variance_item_for_differentiation_material(prompt):
    result, _, _ = _author(
        prompt,
        {"item": _variance().model_dump(mode="json")},
        materials=AuthoringMaterials(
            lecture=[
                SourcePassage(
                    document="Calculus.pdf",
                    pages=[2],
                    text="This lecture covers differentiation of polynomials.",
                )
            ],
        ),
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    assert "lecture" in result.reason
    assert "differentiation" in result.reason


def test_math_returns_a_limitation_before_soliciting_a_written_proof_item():
    result, provider, _ = _author(
        "Mark a student's original written proof by induction, awarding individual "
        "method marks. A multiple-choice version is unsuitable.",
        None,
    )

    assert result.status == "needs_review"
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert "method marks" in result.reason
    assert provider.prompt is None


def test_h2_math_authors_a_polynomial_derivative():
    prompt = (
        "Create an H2 Mathematics multiple-choice question on differentiating a "
        "polynomial with at least two terms. Ask for the derivative, using exact "
        "coefficients."
    )
    proposal = derivative_ir_template().model_dump(mode="json")
    proposal["body"]["givens"] = []
    result, _, app = _author(prompt, {"item": proposal})

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    question = app.generate_question(result.artifact, domain=MathDomain(), seed=2)
    assert "Find the derivative of" in question.question
    assert "x^3" in question.question and "x^2" in question.question


def test_math_requires_variation_in_rendered_givens():
    template = derivative_ir_template()
    template.body = substitute_item(
        template.body,
        {axis.name: Fraction(axis.values[0]) for axis in template.parameters},
    )
    template.body.goal.matrix = [
        [Expr(param=axis.name) for axis in template.parameters]
    ]

    result, _, _ = _author(
        "H2 Mathematics. Ask for the exact derivative of a polynomial.",
        {"item": template.model_dump(mode="json")},
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    assert "visible input" in result.reason


def _parts_template(slopes):
    return MathTemplateSpec.model_validate(
        {
            "topic": "h2.math.product_antiderivative",
            "parameters": [{"name": "a", "values": slopes}],
            "body": {
                "topic": "h2.math.product_antiderivative",
                "symbols": [{"name": "x"}],
                "givens": [
                    {"id": "domain", "kind": "domain", "symbol": "x", "domain": "real"}
                ],
                "goal": {
                    "kind": "integral",
                    "integration_method": "parts",
                    "symbol": "x",
                    "expr": _exponential_product(intercept=0),
                },
                "answer_recipe": {
                    "kind": "expression",
                    "items": [_exponential_product(intercept=-1)],
                },
                "distractors": [
                    {
                        "value": _exponential_product(intercept=1),
                        "misconception": "wrong sign",
                    }
                ],
                "text": {"template": "Find an antiderivative of {expr}."},
            },
        }
    )


def _exponential_product(*, intercept):
    x = {"sym": "x"}
    return {
        "op": "mul",
        "args": [
            {"param": "a"},
            {"op": "add", "args": [x, {"num": str(intercept)}]},
            {"op": "exp", "args": [x]},
        ],
    }


def test_h2_math_keeps_the_requested_product_for_integration_by_parts():
    template = _parts_template(["-2", "1", "3"])
    result, _, app = _author(
        "H2 Ask students to select an antiderivative for a product using "
        "integration by parts.",
        {"item": template.model_dump(mode="json")},
    )

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    question = app.generate_question(result.artifact, domain=MathDomain(), seed=2)
    assert "Using integration by parts" in question.question
    assert "exp(x)" in question.question
    assert question.choices[question.correct_index] == question.answer


def test_integration_by_parts_rejects_a_degenerate_product_boundary():
    report = validate_template(_parts_template(["0", "1"]))

    assert not report.passed
    assert "nonconstant product" in " ".join(report.report.findings)
