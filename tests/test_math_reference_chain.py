"""Independent oracle and failure cases for an authored operation chain."""

from fractions import Fraction

import pytest
import sympy
from hypothesis import example, given
from hypothesis import strategies as st
from pydantic import ValidationError

from edcraft_validator.domains.math.engine.contracts import EngineUnsupported
from edcraft_validator.domains.math.engine.reference import (
    DegenerateMathReference,
    MathReferenceProblem,
    compute,
)
from edcraft_validator.domains.math.ir.schema import (
    AnswerRecipe,
    Distractor,
    Expr,
    Goal,
    MathItemSpec,
    MathTemplateSpec,
    ParameterSpec,
    SymbolSpec,
    TextSpec,
)
from edcraft_validator.domains.math.validation.harness import (
    select_distractors,
    validate_item,
    validate_template,
)
from edcraft_validator.mcp.math_tools import MathSpecRequest, verify_item_spec
from edcraft_validator.validation.distractor_pool import DistractorPoolError
from tests.math_helpers import (
    ir_add,
    ir_div,
    ir_mul,
    ir_num,
    ir_param,
    ir_pow,
    ir_sub,
    ir_sym,
)

STEPS = [
    {"id": "slope", "op": "differentiate", "input": "expr"},
    {"id": "roots", "op": "solve_real_zeros", "input": "slope"},
]


def _item() -> MathItemSpec:
    x = ir_sym("x")
    a = ir_param("a")
    return MathItemSpec(
        topic="horizontal_tangents",
        symbols=[SymbolSpec(name="x")],
        givens=[],
        goal=Goal.model_validate(
            {
                "kind": "operation_chain",
                "symbol": "x",
                "expr": ir_sub(
                    ir_pow(x, ir_num(3)), ir_mul(ir_num(3), a, ir_pow(x, ir_num(2)))
                ),
                "steps": STEPS,
                "target": "roots",
            }
        ),
        answer_recipe=AnswerRecipe(kind="set", items=[ir_num(0), ir_mul(ir_num(2), a)]),
        distractors=[
            Distractor(items=[ir_num(0)], misconception="drop nonzero root"),
            Distractor(items=[a], misconception="miss factor of two"),
            Distractor(items=[ir_mul(ir_num(-2), a)], misconception="flip sign"),
        ],
        text=TextSpec(
            template="Find all real x where f(x) = {expr} has a horizontal tangent."
        ),
    )


def _template(item: MathItemSpec) -> MathTemplateSpec:
    return MathTemplateSpec(
        topic=item.topic,
        body=item,
        parameters=[ParameterSpec(name="a", values=["1", "2", "12"])],
    )


@given(a=st.integers(min_value=1, max_value=100))
@example(a=1)
@example(a=2)
@example(a=100)
def test_reference_matches_independent_cubic_oracle(a: int) -> None:
    problem = MathReferenceProblem.from_item(_item())
    result = compute(problem, {"a": Fraction(a)})
    x = sympy.Symbol("x", real=True)
    assert sympy.expand(result.steps[0].value - 3 * x * (x - 2 * a)) == 0
    assert result.steps[1].value == result.answer == sympy.FiniteSet(0, 2 * a)


def test_missing_key_root_and_permuted_complete_distractor_are_rejected() -> None:
    item = _item()
    givens = {"a": Fraction(2)}
    incomplete = item.model_copy(
        update={"answer_recipe": AnswerRecipe(kind="set", items=[ir_num(0)])}
    )
    assert compute(MathReferenceProblem.from_item(incomplete), givens) == compute(
        MathReferenceProblem.from_item(item), givens
    )
    assert not validate_item(incomplete, params=givens).passed

    complete = Distractor(
        items=[ir_mul(ir_num(2), ir_param("a")), ir_num(0)], misconception="same key"
    )
    with_complete = item.model_copy(update={"distractors": [complete]})
    report = validate_item(with_complete, params=givens)
    assert not report.passed
    assert report.report.options[0].result.reason == (
        "distractor answers the problem correctly"
    )
    assert validate_template(_template(item), max_variants=3, seed=19).passed


def test_distractor_search_uses_the_complete_reference_set() -> None:
    item = _item()
    complete = Distractor(
        items=[ir_mul(ir_num(2), ir_param("a")), ir_num(0)], misconception="same key"
    )
    item = item.model_copy(
        update={"distractors": [complete, *item.distractors, complete, complete]}
    )
    assert select_distractors(_template(item), 3) == (1, 2, 3)
    corrupt = item.model_copy(
        update={"answer_recipe": AnswerRecipe(kind="set", items=[ir_num(0)])}
    )
    with pytest.raises(DistractorPoolError, match="answer set is incomplete"):
        select_distractors(_template(corrupt), 3)


def test_mcp_authoring_checks_the_chain_in_the_bounded_worker() -> None:
    item = _item()
    checked = verify_item_spec(MathSpecRequest(template=_template(item)))
    assert checked.status == "passed"
    assert checked.details["examples_checked"] == 3
    assert checked.details["whole_domain"] is True

    wrong_key = item.model_copy(
        update={"answer_recipe": AnswerRecipe(kind="set", items=[ir_num(0)])}
    )
    rejected = verify_item_spec(MathSpecRequest(template=_template(wrong_key)))
    assert rejected.status == "failed"
    assert any(
        "answer set is incomplete" in finding.message for finding in rejected.findings
    )


def test_legacy_goal_dump_keeps_its_original_fields() -> None:
    assert Goal(kind="derivative", expr=ir_sym("x"), symbol="x").model_dump(
        mode="json"
    ) == {
        "kind": "derivative",
        "symbol": "x",
        "symbols": [],
        "expr": {"num": None, "sym": "x", "param": None, "op": None, "args": []},
        "point": None,
        "order": 1,
        "domain": "real",
        "matrix": None,
    }


@pytest.mark.parametrize(
    ("steps", "target", "reason"),
    [
        ([{**STEPS[0], "input": "roots"}, STEPS[1]], "roots", "earlier"),
        (
            [
                {"id": "slope", "op": "solve_real_zeros", "input": "expr"},
                {"id": "roots", "op": "differentiate", "input": "slope"},
            ],
            "roots",
            "expression input",
        ),
        ([STEPS[0], {**STEPS[1], "input": "expr"}], "roots", "contribute"),
        (STEPS, "slope", "final"),
    ],
)
def test_invalid_plan_stops_at_schema(
    steps: list[dict[str, str]], target: str, reason: str
) -> None:
    payload = _item().goal.model_dump(mode="json")
    with pytest.raises(ValidationError, match=reason):
        Goal.model_validate(payload | {"steps": steps, "target": target})


def test_explicit_domain_restriction_removes_a_root() -> None:
    item = _item().model_copy(update={"symbols": [SymbolSpec(name="x", nonzero=True)]})
    result = compute(MathReferenceProblem.from_item(item), {"a": Fraction(2)})
    assert result.answer == sympy.FiniteSet(4)


def test_cancelled_variable_denominator_is_outside_polynomial_scope() -> None:
    item = _item()
    x = ir_sym("x")
    expression = ir_div(ir_pow(x, ir_num(3)), x)
    restricted = item.model_copy(
        update={"goal": item.goal.model_copy(update={"expr": expression})}
    )
    with pytest.raises(EngineUnsupported, match="polynomial"):
        compute(MathReferenceProblem.from_item(restricted), {})


def _hidden_zero() -> Expr:
    one = ir_num(1)
    sin = Expr(op="sin", args=[one])
    cos = Expr(op="cos", args=[one])
    return ir_sub(ir_add(ir_pow(sin, ir_num(2)), ir_pow(cos, ir_num(2))), one)


@pytest.mark.parametrize("numerator", [0, 1])
def test_undefined_coefficient_cannot_disappear_from_the_derivative(
    numerator: int,
) -> None:
    item = _item()
    assert item.goal.expr is not None
    expression = ir_add(item.goal.expr, ir_div(ir_num(numerator), _hidden_zero()))
    item = item.model_copy(
        update={"goal": item.goal.model_copy(update={"expr": expression})}
    )
    assert not validate_item(item, params={"a": Fraction(2)}).passed


def test_undefined_answer_operand_cannot_disappear_from_the_key_or_option() -> None:
    item = _item()
    undefined = ir_div(ir_num(0), _hidden_zero())
    corrupt_key = item.model_copy(
        update={"answer_recipe": AnswerRecipe(kind="set", items=[undefined, ir_num(4)])}
    )
    corrupt_option = item.model_copy(
        update={
            "distractors": [Distractor(items=[undefined], misconception="undefined")]
        }
    )
    assert not validate_item(corrupt_key, params={"a": Fraction(2)}).passed
    assert not validate_item(corrupt_option, params={"a": Fraction(2)}).passed


def test_exact_irrational_root_recipes_remain_supported() -> None:
    item = _item()
    x = ir_sym("x")
    expr = ir_sub(ir_div(ir_pow(x, ir_num(3)), ir_num(3)), ir_mul(ir_num(2), x))
    root = Expr(op="sqrt", args=[ir_num(2)])
    item = item.model_copy(
        update={
            "goal": item.goal.model_copy(update={"expr": expr}),
            "answer_recipe": AnswerRecipe(
                kind="set", items=[root, ir_mul(ir_num(-1), root)]
            ),
        }
    )
    assert validate_item(item, params={"a": Fraction(2)}).passed


def test_constant_nonzero_slope_has_an_empty_root_set() -> None:
    item = _item()
    linear = item.model_copy(
        update={
            "goal": item.goal.model_copy(
                update={"expr": ir_mul(ir_num(4), ir_sym("x"))}
            ),
            "answer_recipe": AnswerRecipe(kind="set", items=[]),
        }
    )
    result = compute(MathReferenceProblem.from_item(linear), {})
    assert result.answer is sympy.EmptySet
    assert validate_item(linear, params={"a": Fraction(2)}).passed
    empty = Distractor(items=[], misconception="miss every real root")
    assert validate_item(
        item.model_copy(update={"distractors": [empty]}), params={"a": Fraction(2)}
    ).passed


def test_constant_curve_has_no_finite_root_set() -> None:
    item = _item()
    constant = item.model_copy(
        update={"goal": item.goal.model_copy(update={"expr": ir_num(4)})}
    )
    with pytest.raises(DegenerateMathReference, match="infinitely many"):
        compute(MathReferenceProblem.from_item(constant), {})


def test_implicit_algebraic_roots_fail_closed() -> None:
    item = _item()
    x = ir_sym("x")
    expression = ir_sub(
        ir_sub(
            ir_div(ir_pow(x, ir_num(6)), ir_num(6)),
            ir_div(ir_pow(x, ir_num(2)), ir_num(2)),
        ),
        x,
    )
    quintic = item.model_copy(
        update={"goal": item.goal.model_copy(update={"expr": expression})}
    )
    with pytest.raises(EngineUnsupported, match="not representable"):
        compute(MathReferenceProblem.from_item(quintic), {})
    report = validate_item(quintic, params={"a": Fraction(1)})
    assert not report.passed
    assert any("not representable" in finding for finding in report.report.findings)


def test_chain_supports_selected_solution_set_form_check():
    item = _item()
    assert validate_item(item, params={"a": Fraction(2)}, aspect="form").passed


def test_empty_root_set_choice_has_no_extra_braces():
    from edcraft_validator.domains.math.question_generator import (
        _render_choices,
        _render_choices_latex,
    )

    pair = sympy.FiniteSet(0, 2)
    for key, other in ((pair, sympy.EmptySet), (sympy.EmptySet, pair)):
        answer, choices = _render_choices(key, [other])
        latex, latex_choices = _render_choices_latex(key, [other])
        assert {answer, *choices} == {"{0, 2}", "∅"}
        assert {latex, *latex_choices} == {
            sympy.latex(pair),
            sympy.latex(sympy.EmptySet),
        }


@pytest.mark.parametrize(
    "extra",
    [
        "Give both x and y coordinates.",
        "Classify each stationary point as a maximum or minimum.",
    ],
)
def test_chain_refuses_additional_outputs_it_cannot_check(extra):
    from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
    from edcraft_validator.domains.domain_support import TemplateRequest
    from edcraft_validator.domains.math.h2_authoring import bind_h2_math_item

    request = TemplateRequest(
        prompt=f"Locate all horizontal tangents. {extra}", difficulty="medium"
    )
    with pytest.raises(UnsupportedAuthoringRequest, match="only the input values"):
        bind_h2_math_item(request, _template(_item()))
