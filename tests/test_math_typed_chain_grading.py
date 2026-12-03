"""Exact grading and seeded worker output for typed Maths chain targets."""

from fractions import Fraction

import pytest
from math_helpers import (
    ir_add,
    ir_div,
    ir_mul,
    ir_num,
    ir_param,
    ir_pow,
    ir_sub,
    ir_sym,
)

from edcraft_validator.domains.math.ir.schema import (
    AnswerRecipe,
    Distractor,
    Expr,
    Goal,
    MathItemSpec,
    MathPlanStep,
    MathTemplateSpec,
    ParameterSpec,
    SymbolSpec,
    TextSpec,
)
from edcraft_validator.domains.math.validation.harness import (
    select_distractors,
    validate_item,
)
from edcraft_validator.domains.math.validation.isolation import run_isolated
from edcraft_validator.validation.distractor_pool import DistractorPoolError


def _chain(
    expression: Expr,
    steps: list[MathPlanStep],
    recipe: AnswerRecipe,
    distractors: list[Expr],
    *,
    nonzero: bool = False,
) -> MathItemSpec:
    return MathItemSpec(
        topic="calculus.typed-chain",
        symbols=[SymbolSpec(name="x", nonzero=nonzero)],
        givens=[],
        goal=Goal(
            kind="operation_chain",
            expr=expression,
            symbol="x",
            steps=steps,
            target=steps[-1].id,
        ),
        text=TextSpec(template="Find the requested result for {expr}."),
        answer_recipe=recipe,
        distractors=[
            Distractor(value=value, misconception="Arithmetic error")
            for value in distractors
        ],
    )


def test_expression_option_cannot_erase_a_hole_in_the_declared_domain() -> None:
    x = ir_sym("x")
    derivative = [MathPlanStep(id="slope", op="differentiate", input="expr")]
    quotient = AnswerRecipe(kind="expression", items=[ir_div(x, x)])
    whole_domain = _chain(x, derivative, quotient, [ir_num(2)])
    restricted = _chain(x, derivative, quotient, [ir_num(2)], nonzero=True)

    rejected = validate_item(whole_domain)
    assert not rejected.passed
    assert "undefined on part of the declared domain" in rejected.report.findings[0]
    assert validate_item(restricted).passed

    malformed_option = _chain(
        x,
        derivative,
        AnswerRecipe(kind="expression", items=[ir_num(1)]),
        [ir_div(ir_mul(ir_num(2), x), x)],
    )
    assert not validate_item(malformed_option).passed


@pytest.mark.parametrize("operation", ["factor", "expand"])
def test_final_form_checks_equivalent_keys_and_retained_options(operation: str) -> None:
    x = ir_sym("x")
    cubic = ir_sub(ir_pow(x, ir_num(3)), ir_mul(ir_num(3), x))
    expanded = ir_sub(ir_mul(ir_num(3), ir_pow(x, ir_num(2))), ir_num(3))
    factored = ir_mul(ir_num(3), ir_sub(x, ir_num(1)), ir_add(x, ir_num(1)))
    wrong_expanded = ir_sub(ir_mul(ir_num(3), ir_pow(x, ir_num(2))), ir_num(6))
    wrong_factored = ir_mul(ir_num(3), ir_sub(x, ir_num(2)), ir_add(x, ir_num(1)))
    if operation == "factor":
        key, wrong_form = factored, expanded
        correct_form_option, wrong_form_option = wrong_factored, wrong_expanded
        final = MathPlanStep(id="result", op="factor", input="slope")
    else:
        key, wrong_form = expanded, factored
        correct_form_option, wrong_form_option = wrong_expanded, wrong_factored
        final = MathPlanStep(id="result", op="expand", input="slope")
    steps = [MathPlanStep(id="slope", op="differentiate", input="expr"), final]
    recipe = AnswerRecipe(kind="expression", items=[key])
    item = _chain(cubic, steps, recipe, [correct_form_option])
    assert validate_item(item).passed

    bad_key = item.model_copy(
        update={
            "answer_recipe": AnswerRecipe(kind="expression", items=[wrong_form]),
        }
    )
    report = validate_item(bad_key)
    assert not report.passed
    assert report.report.checks[0].status == "passed"
    assert any(
        check.check == "form" and check.status == "failed"
        for check in report.report.checks
    )

    pool = _chain(
        ir_mul(ir_param("a"), cubic),
        steps,
        recipe,
        [wrong_form_option, correct_form_option, wrong_form_option, wrong_form_option],
    )
    pool_template = MathTemplateSpec(
        topic=pool.topic, parameters=[ParameterSpec(name="a", values=["1"])], body=pool
    )
    assert select_distractors(pool_template, 1) == (1,)
    larger_pool = pool.model_copy(
        update={"distractors": [*pool.distractors, pool.distractors[0]]}
    )
    with pytest.raises(DistractorPoolError):
        select_distractors(pool_template.model_copy(update={"body": larger_pool}), 2)


@pytest.mark.parametrize("operation", ["factor", "expand"])
def test_form_does_not_disappear_during_exact_value_compilation(operation: str) -> None:
    x = ir_sym("x")
    if operation == "expand":
        source = ir_add(ir_pow(x, ir_num(2)), ir_mul(ir_num(2), x))
        key = ir_mul(ir_num(2), ir_add(x, ir_num(1)))
        final = MathPlanStep(id="result", op="expand", input="slope")
    else:
        source = ir_pow(x, ir_num(2))
        key = ir_add(x, x)
        final = MathPlanStep(id="result", op="factor", input="slope")
    item = _chain(
        source,
        [MathPlanStep(id="slope", op="differentiate", input="expr"), final],
        AnswerRecipe(kind="expression", items=[key]),
        [ir_num(1)],
    )
    report = validate_item(item)
    assert report.report.checks[0].status == "passed"
    assert not report.passed
    assert report.report.checks[1].check == "form"


def test_factor_over_rationals_rejects_irrational_factors_and_scale() -> None:
    x = ir_sym("x")
    radical = Expr(op="sqrt", args=[ir_num(2)])
    factor = [MathPlanStep(id="result", op="factor", input="expr")]
    quadratic = ir_sub(ir_pow(x, ir_num(2)), ir_num(2))
    real_factors = ir_mul(ir_sub(x, radical), ir_add(x, radical))
    radical_key = _chain(
        quadratic, factor, AnswerRecipe(kind="expression", items=[real_factors]), [x]
    )
    report = validate_item(radical_key)
    assert report.report.checks[0].status == "passed"
    assert not report.passed
    assert "rational coefficients" in report.report.checks[1].reason

    scaled = ir_mul(radical, ir_add(ir_mul(radical, x), radical))
    scaled_key = _chain(
        ir_mul(ir_num(2), ir_add(x, ir_num(1))),
        factor,
        AnswerRecipe(kind="expression", items=[scaled]),
        [x],
    )
    report = validate_item(scaled_key)
    assert report.report.checks[0].status == "passed"
    assert not report.passed

    irrational_option = _chain(
        quadratic,
        factor,
        AnswerRecipe(kind="expression", items=[quadratic]),
        [ir_mul(radical, ir_add(x, ir_num(1)))],
    )
    report = validate_item(irrational_option)
    assert not report.passed
    assert any(
        option.result.check == "distractor_form" and option.result.status == "failed"
        for option in report.report.options
    )


def test_scalar_seed_matches_teacher_and_student_and_compares_exactly() -> None:
    x = ir_sym("x")
    # f(x) = x²; f'(3/2) = 3. A distractor just above 3 must remain distinct.
    item = _chain(
        ir_pow(x, ir_num(2)),
        [
            MathPlanStep(id="slope", op="differentiate", input="expr"),
            MathPlanStep(
                id="result", op="evaluate_at", input="slope", point=ir_param("point")
            ),
        ],
        AnswerRecipe(kind="numeric", items=[ir_num(3)]),
        [ir_num("3000000000001/1000000000000"), ir_num(2)],
    )
    params = {"point": Fraction(3, 2)}
    report = validate_item(item, params=params)
    assert report.passed, report.report.findings
    template = MathTemplateSpec(
        topic=item.topic,
        parameters=[ParameterSpec(name="point", values=["3/2"])],
        body=item,
    )
    payload = {
        "template": template.model_dump(mode="json"),
        "template_id": "chain.slope",
        "artifact_id": "checked-slope",
        "seed": 3,
    }
    classroom = run_isolated(payload | {"operation": "generate_question"})["question"]
    teacher = run_isolated(payload | {"operation": "preview_question"})["question"]
    calculation = teacher.pop("calculation_review")
    assert teacher == classroom
    assert classroom["answer"] == "3"
    assert "3000000000001/1000000000000" in classroom["choices"]
    assert calculation["steps"] == ["Derivative: 2*x", "Value at point 3/2: 3"]

    wrong_recipe = item.model_copy(
        update={
            "answer_recipe": AnswerRecipe(
                kind="numeric",
                items=[ir_num(str(Fraction(3000000000001, 1000000000000)))],
            ),
        }
    )
    assert not validate_item(wrong_recipe, params=params).passed


def test_worker_preserves_factored_linear_options_in_plain_text_and_latex() -> None:
    x = ir_sym("x")
    source = ir_mul(ir_param("a"), ir_add(ir_pow(x, ir_num(2)), ir_mul(ir_num(2), x)))
    item = _chain(
        source,
        [
            MathPlanStep(id="slope", op="differentiate", input="expr"),
            MathPlanStep(id="result", op="factor", input="slope"),
        ],
        AnswerRecipe(
            kind="expression", items=[ir_mul(ir_num(2), ir_add(x, ir_num(1)))]
        ),
        [ir_mul(ir_num(2), ir_sub(x, ir_num(1)))],
    )
    template = MathTemplateSpec(
        topic=item.topic, parameters=[ParameterSpec(name="a", values=["1"])], body=item
    )
    payload = {
        "template": template.model_dump(mode="json"),
        "template_id": "chain.factor",
        "artifact_id": "checked-factors",
        "seed": 0,
    }
    classroom = run_isolated(payload | {"operation": "generate_question"})["question"]
    teacher = run_isolated(payload | {"operation": "preview_question"})["question"]
    receipt = teacher.pop("calculation_review")

    assert classroom == teacher
    assert classroom["answer"] == "2*(x + 1)"
    assert "2*(x - 1)" in classroom["choices"]
    assert r"\left(x + 1\right)" in classroom["answer_latex"]
    assert receipt["steps"] == ["Derivative: 2*x + 2", "Factored expression: 2*(x + 1)"]
