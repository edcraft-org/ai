"""Typed operation graph and exact concrete evaluation tests."""

from fractions import Fraction

import pytest
import sympy
from pydantic import ValidationError

from edcraft_validator.domains.math.engine.contracts import EngineUnsupported
from edcraft_validator.domains.math.engine.reference import (
    MathReferenceProblem,
    compute,
)
from edcraft_validator.domains.math.ir.schema import (
    Expr,
    Goal,
    MathItemSpec,
    MathTemplateSpec,
    ParameterSpec,
    SymbolSpec,
    TextSpec,
)
from tests.math_helpers import ir_add, ir_div, ir_num, ir_param, ir_pow, ir_sym

X = ir_sym("x")
SQUARE = ir_pow(ir_add(X, ir_num(1)), ir_num(2))


def _goal(steps: list[dict[str, object]], *, target: str | None = None) -> Goal:
    return Goal.model_validate(
        {
            "kind": "operation_chain",
            "symbol": "x",
            "expr": SQUARE,
            "steps": steps,
            "target": target or steps[-1]["id"],
        }
    )


def _item(goal: Goal, *, positive: bool = False) -> MathItemSpec:
    return MathItemSpec(
        topic="polynomials",
        symbols=[SymbolSpec(name="x", positive=positive)],
        givens=[],
        goal=goal,
        text=TextSpec(template="{expr}"),
    )


def test_evaluation_can_join_an_expression_branch_and_a_scalar_branch() -> None:
    goal = _goal(
        [
            {"id": "slope", "op": "differentiate", "input": "expr"},
            {
                "id": "location",
                "op": "evaluate_at",
                "input": "expr",
                "point": ir_param("a"),
            },
            {
                "id": "slope_at_location",
                "op": "evaluate_at",
                "input": "slope",
                "point_input": "location",
            },
        ]
    )
    template = MathTemplateSpec(
        topic="polynomials",
        parameters=[ParameterSpec(name="a", values=["2", "3"])],
        body=_item(goal),
    )
    result = compute(MathReferenceProblem.from_item(template.body), {"a": Fraction(2)})
    assert goal.target_step.id == "slope_at_location"
    assert goal.target_kind == "scalar"
    assert [step.kind for step in result.steps] == ["expression", "scalar", "scalar"]
    assert [step.point for step in result.steps] == [None, 2, 9]
    # f(2) = 9, then f'(9) = 2(9 + 1) = 20.
    assert result.answer == 20


@pytest.mark.parametrize(
    ("operations", "expected", "kind"),
    [
        (["differentiate"], 2 * sympy.Symbol("x", real=True) + 2, "expression"),
        (
            ["expand"],
            sympy.Symbol("x", real=True) ** 2 + 2 * sympy.Symbol("x", real=True) + 1,
            "expression",
        ),
        (["expand", "factor"], (sympy.Symbol("x", real=True) + 1) ** 2, "expression"),
        (["expand", "simplify", "solve_real_zeros"], sympy.FiniteSet(-1), "set"),
        (
            ["expand", "factor", "simplify", "differentiate", "solve_real_zeros"],
            sympy.FiniteSet(-1),
            "set",
        ),
    ],
)
def test_supported_operations_keep_exact_values(
    operations: list[str], expected: sympy.Expr | sympy.Set, kind: str
) -> None:
    steps = [
        {"id": f"s{index}", "op": op, "input": f"s{index - 1}" if index else "expr"}
        for index, op in enumerate(operations)
    ]
    goal = _goal(steps)
    result = compute(MathReferenceProblem.from_item(_item(goal)), {})
    assert goal.target_kind == kind
    assert result.answer == expected


@pytest.mark.parametrize(
    ("steps", "reason"),
    [
        ([{"id": "out", "op": "evaluate_at", "input": "expr"}], "exactly one"),
        (
            [{"id": "out", "op": "evaluate_at", "input": "expr", "point": X}],
            "closed",
        ),
        (
            [{"id": "out", "op": "expand", "input": "expr", "point": ir_num(1)}],
            "only evaluate_at",
        ),
        (
            [
                {"id": "point", "op": "differentiate", "input": "expr"},
                {
                    "id": "out",
                    "op": "evaluate_at",
                    "input": "expr",
                    "point_input": "point",
                },
            ],
            "scalar",
        ),
        (
            [
                {
                    "id": "out",
                    "op": "evaluate_at",
                    "input": "expr",
                    "point_input": "point",
                },
                {
                    "id": "point",
                    "op": "evaluate_at",
                    "input": "expr",
                    "point": ir_num(1),
                },
            ],
            "earlier step",
        ),
        (
            [
                {
                    "id": "point",
                    "op": "evaluate_at",
                    "input": "expr",
                    "point": ir_num(1),
                },
                {"id": "out", "op": "factor", "input": "point"},
            ],
            "expression input",
        ),
        (
            [
                {
                    "id": "point",
                    "op": "evaluate_at",
                    "input": "expr",
                    "point": ir_num(1),
                },
                {
                    "id": "out",
                    "op": "evaluate_at",
                    "input": "expr",
                    "point": ir_num(2),
                    "point_input": "point",
                },
            ],
            "exactly one",
        ),
    ],
)
def test_plan_rejects_invalid_argument_sources(
    steps: list[dict[str, object]], reason: str
) -> None:
    with pytest.raises(ValidationError, match=reason):
        _goal(steps)


def test_plan_caps_execution_at_five_steps() -> None:
    steps = [
        {
            "id": f"s{index}",
            "op": "differentiate",
            "input": f"s{index - 1}" if index else "expr",
        }
        for index in range(6)
    ]
    with pytest.raises(ValidationError, match="at most 5"):
        _goal(steps)


def test_evaluation_rejects_undefined_points_and_checks_the_domain() -> None:
    for point, reason in [
        (ir_div(ir_num(0), ir_num(0)), "evaluation point"),
        (ir_num(0), "outside the declared domain"),
    ]:
        goal = _goal(
            [{"id": "out", "op": "evaluate_at", "input": "expr", "point": point}]
        )
        with pytest.raises(EngineUnsupported, match=reason):
            compute(MathReferenceProblem.from_item(_item(goal, positive=True)), {})


def test_irrational_points_and_results_remain_exact() -> None:
    root = Expr(op="sqrt", args=[ir_num(2)])
    goal = _goal([{"id": "out", "op": "evaluate_at", "input": "expr", "point": root}])
    result = compute(MathReferenceProblem.from_item(_item(goal)), {})
    assert result.steps[0].point == sympy.sqrt(2)
    assert sympy.expand(result.answer) == 3 + 2 * sympy.sqrt(2)


def test_chained_scalar_evaluation_stays_inside_numeric_growth_budget() -> None:
    steps = [{"id": "s0", "op": "evaluate_at", "input": "expr", "point": ir_num(128)}]
    steps.extend(
        {
            "id": f"s{index}",
            "op": "evaluate_at",
            "input": "expr",
            "point_input": f"s{index - 1}",
        }
        for index in range(1, 4)
    )
    goal = _goal(steps).model_copy(update={"expr": ir_pow(X, ir_num(12))})
    with pytest.raises(EngineUnsupported, match="number growth budget"):
        compute(MathReferenceProblem.from_item(_item(goal)), {})


@pytest.mark.parametrize("operation", ["expand", "factor", "solve_real_zeros"])
def test_large_nested_polynomial_is_rejected_before_the_transform(
    operation: str,
) -> None:
    expression = ir_pow(ir_pow(ir_pow(X, ir_num(12)), ir_num(12)), ir_num(12))
    goal = _goal([{"id": "out", "op": operation, "input": "expr"}]).model_copy(
        update={"expr": expression}
    )
    with pytest.raises(EngineUnsupported, match="growth budget"):
        compute(MathReferenceProblem.from_item(_item(goal)), {})


def test_saved_two_step_payload_does_not_gain_point_fields() -> None:
    old_steps = [
        {"id": "slope", "op": "differentiate", "input": "expr"},
        {"id": "out", "op": "solve_real_zeros", "input": "slope"},
    ]
    assert _goal(old_steps).model_dump(mode="json")["steps"] == old_steps
