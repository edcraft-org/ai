"""The visible task should follow the model's typed plan on each concrete seed."""

from fractions import Fraction

import pytest

from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
from edcraft_validator.domains.domain_support import TemplateRequest
from edcraft_validator.domains.math.h2_authoring import bind_h2_math_item
from edcraft_validator.domains.math.ir.instantiate import (
    render_item_segments,
    render_item_text,
    substitute_item,
)
from edcraft_validator.domains.math.ir.schema import MathTemplateSpec

_SLOPE = {"id": "slope", "op": "differentiate", "input": "expr"}


def _curve_template(
    steps: list[dict[str, object]] | None, *, point_axis: list[str] | None = None
) -> MathTemplateSpec:
    parameters = [{"name": "a", "values": ["2", "3"]}]
    if point_axis is not None:
        parameters.append({"name": "p", "values": point_axis})
    goal = {
        "kind": "operation_chain" if steps else "derivative",
        "symbol": "x",
        "expr": {"op": "mul", "args": [{"param": "a"}, {"sym": "x"}, {"sym": "x"}]},
    }
    if steps:
        goal = goal | {"steps": steps, "target": steps[-1]["id"]}
    return MathTemplateSpec.model_validate(
        {
            "topic": "polynomials",
            "parameters": parameters,
            "body": {
                "topic": "polynomials",
                "symbols": [{"name": "x"}],
                "givens": [],
                "goal": goal,
                "text": {"template": "Use {expr}."},
            },
        }
    )


def test_horizontal_tangents_of_the_original_curve_use_one_derivative():
    curvature = {"id": "curvature", "op": "differentiate", "input": "slope"}
    solve = {"id": "zeros", "op": "solve_real_zeros", "input": "curvature"}
    twice = _curve_template([_SLOPE, curvature, solve])
    original = TemplateRequest(
        prompt="Find all horizontal tangents of the curve.", difficulty="medium"
    )
    with pytest.raises(UnsupportedAuthoringRequest, match="first derivative"):
        bind_h2_math_item(original, twice)

    transformed = TemplateRequest(
        prompt="Find all horizontal tangents of the derivative.", difficulty="medium"
    )
    assert (
        bind_h2_math_item(transformed, twice).body.goal.steps == twice.body.goal.steps
    )

    factor = {"id": "factored", "op": "factor", "input": "slope"}
    once = _curve_template([_SLOPE, factor, {**solve, "input": "factored"}])
    assert bind_h2_math_item(original, once).body.goal.steps == once.body.goal.steps


@pytest.mark.parametrize("steps", [None, [_SLOPE]])
def test_fixed_gradient_request_cannot_drop_evaluation(steps):
    request = TemplateRequest(prompt="Find the gradient at x = 2.", difficulty="medium")
    with pytest.raises(UnsupportedAuthoringRequest, match="evaluate.*derivative"):
        bind_h2_math_item(request, _curve_template(steps))


def test_fixed_gradient_request_preserves_the_explicit_point():
    request = TemplateRequest(prompt="Find the gradient at x = 2.", difficulty="medium")
    final = {"id": "result", "op": "evaluate_at", "input": "slope"}
    wrong_point = _curve_template([_SLOPE, final | {"point": {"num": "3"}}])
    with pytest.raises(UnsupportedAuthoringRequest, match="x = 2"):
        bind_h2_math_item(request, wrong_point)

    parameter_steps = [_SLOPE, final | {"point": {"param": "p"}}]
    varies = _curve_template(parameter_steps, point_axis=["2", "3"])
    with pytest.raises(UnsupportedAuthoringRequest, match="x = 2"):
        bind_h2_math_item(request, varies)

    fixed = _curve_template(parameter_steps, point_axis=["2.0"])
    bound = bind_h2_math_item(request, fixed)
    assert "at x = 2" in render_item_text(
        bound.body, {"a": Fraction(3), "p": Fraction(2)}
    )


def test_explicit_higher_derivative_at_fixed_point_remains_supported():
    spec = _curve_template(
        [
            _SLOPE,
            {"id": "curvature", "op": "differentiate", "input": "slope"},
            {
                "id": "result",
                "op": "evaluate_at",
                "input": "curvature",
                "point": {"num": "-3/2"},
            },
        ]
    )
    request = TemplateRequest(
        prompt="Find the second derivative at x = -1.5.", difficulty="medium"
    )
    bound = bind_h2_math_item(request, spec)
    assert "at x = -3/2" in render_item_text(bound.body, {"a": Fraction(3)})


def test_fixed_gradient_can_supply_the_point_for_evaluating_the_original_curve():
    fixed = {
        "id": "gradient_value",
        "op": "evaluate_at",
        "input": "slope",
        "point": {"num": "2"},
    }
    final = {
        "id": "result",
        "op": "evaluate_at",
        "input": "expr",
        "point_input": "gradient_value",
    }
    request = TemplateRequest(
        prompt=(
            "First find the gradient at x = 2, then use it as the point "
            "at which to evaluate f."
        ),
        difficulty="medium",
    )
    spec = _curve_template([_SLOPE, fixed, final])
    bound = bind_h2_math_item(request, spec)
    assert "f(the gradient of f at x = 2)" in render_item_text(
        bound.body, {"a": Fraction(3)}
    )

    expanded = {"id": "expanded", "op": "expand", "input": "expr"}
    equivalent = _curve_template(
        [_SLOPE, fixed, expanded, final | {"input": "expanded"}]
    )
    assert (
        bind_h2_math_item(request, equivalent).body.goal.steps
        == equivalent.body.goal.steps
    )

    wrong = _curve_template([_SLOPE, fixed | {"point": {"num": "3"}}, final])
    with pytest.raises(UnsupportedAuthoringRequest, match="x = 2"):
        bind_h2_math_item(request, wrong)


def test_point_from_another_step_is_visible_without_revealing_its_value():
    spec = MathTemplateSpec.model_validate(
        {
            "topic": "polynomials",
            "parameters": [{"name": "a", "values": ["2", "3"]}],
            "body": {
                "topic": "polynomials",
                "symbols": [{"name": "x"}],
                "givens": [],
                "goal": {
                    "kind": "operation_chain",
                    "symbol": "x",
                    "expr": {"op": "pow", "args": [{"sym": "x"}, {"num": "2"}]},
                    "steps": [
                        {
                            "op": "evaluate_at",
                            "input": "expr",
                            "point": {"param": "a"},
                            "id": "p",
                        },
                        {"op": "differentiate", "input": "expr", "id": "s"},
                        {
                            "op": "evaluate_at",
                            "input": "s",
                            "point_input": "p",
                            "id": "r",
                        },
                    ],
                    "target": "r",
                },
                "answer_recipe": {
                    "kind": "numeric",
                    "items": [
                        {
                            "op": "mul",
                            "args": [{"num": "2"}, {"param": "a"}, {"param": "a"}],
                        }
                    ],
                },
                "distractors": [],
                "text": {"template": "Use {expr}."},
            },
        }
    )
    bound = bind_h2_math_item(
        TemplateRequest(prompt="Find a gradient.", difficulty="medium"), spec
    )
    for a in (2, 3):
        params = {"a": Fraction(a)}
        wording = render_item_text(bound.body, params)
        assert f"f({a})" in wording and "gradient" in wording
        assert "horizontal" not in wording
        assert str(2 * a * a) not in wording
        assert render_item_text(substitute_item(bound.body, params)) == wording
        segments = render_item_segments(bound.body, params)
        assert any(f"f({a})" in value for _, value in segments)
