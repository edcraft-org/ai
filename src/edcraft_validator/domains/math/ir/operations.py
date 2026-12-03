"""The typed operations available to an authored Maths calculation plan."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import TYPE_CHECKING, Literal

from edcraft_validator.domains.execution_engine import Operation

if TYPE_CHECKING:
    import sympy

MathPlanOperation = Literal[
    "differentiate", "solve_real_zeros", "evaluate_at", "expand", "factor", "simplify"
]
MathValueKind = Literal["expression", "set", "scalar"]


@dataclass(frozen=True)
class MathOperands:
    expression: sympy.Expr
    variable: sympy.Symbol
    domain: sympy.Set
    point: sympy.Expr | None


@dataclass(frozen=True, kw_only=True)
class MathOperation(
    Operation[MathValueKind, Callable[[MathOperands], "sympy.Expr | sympy.Set"]]
):
    # The plan schema accepts an expression and, for evaluation, a scalar point.
    inputs: (
        tuple[Literal["expression"]] | tuple[Literal["expression"], Literal["scalar"]]
    )
    label: str
    wording: str
    at_point_wording: str | None = None

    @property
    def point_input_kind(self) -> MathValueKind | None:
        return self.inputs[1] if len(self.inputs) == 2 else None


_MAX_EVALUATION_BITS = 4096


def _differentiate(operands: MathOperands) -> sympy.Expr:
    from edcraft_validator.domains.math.engine.scalar import differentiate_expression

    return differentiate_expression(operands.expression, operands.variable)


def _solve_real_zeros(operands: MathOperands) -> sympy.Set:
    import sympy

    from edcraft_validator.domains.math.engine.contracts import EngineUnsupported
    from edcraft_validator.domains.math.engine.reference import DegenerateMathReference
    from edcraft_validator.domains.math.engine.solutions import solve_equality

    _exact_size(operands.expression)
    if operands.expression.as_poly(operands.variable).is_zero:
        raise DegenerateMathReference("the zero polynomial has infinitely many roots")
    result = solve_equality(
        sympy.Eq(operands.expression, 0), operands.variable, operands.domain
    )
    if result is not sympy.EmptySet and not isinstance(result, sympy.FiniteSet):
        raise EngineUnsupported("the operation chain requires a finite root set")
    return result


def _evaluate_at(operands: MathOperands) -> sympy.Expr:
    import sympy

    from edcraft_validator.domains.math.engine.contracts import (
        EngineUnknown,
        EngineUnsupported,
    )
    from edcraft_validator.domains.math.engine.reference import DegenerateMathReference

    point = operands.point
    assert point is not None  # required by the operation specification
    membership = operands.domain.contains(point)
    if membership is sympy.false:
        raise DegenerateMathReference(
            "the evaluation point is outside the declared domain"
        )
    if membership is not sympy.true:
        raise EngineUnknown("the evaluation point's domain membership is undecidable")
    expression_bits = _exact_size(operands.expression)
    point_bits = _exact_size(point)
    polynomial = operands.expression.as_poly(operands.variable)
    if polynomial.is_zero:
        return sympy.Integer(0)
    estimate = expression_bits + polynomial.degree() * point_bits
    if estimate > _MAX_EVALUATION_BITS:
        raise EngineUnsupported("evaluation exceeds the exact number growth budget")
    value = operands.expression.subs(operands.variable, point)
    if _exact_size(value) > _MAX_EVALUATION_BITS:
        raise EngineUnsupported("evaluation exceeds the exact number growth budget")
    if value.is_finite is not True or value.is_real is not True:
        raise EngineUnknown("evaluation did not establish a finite real result")
    return value


def _exact_size(value: sympy.Expr) -> int:
    import sympy

    from edcraft_validator.domains.math.engine.contracts import EngineUnsupported
    from edcraft_validator.domains.math.engine.validation import MAX_OUTPUT_TERMS

    bits = 1
    for count, part in enumerate(sympy.preorder_traversal(value), start=1):
        if count > MAX_OUTPUT_TERMS:
            raise EngineUnsupported("evaluation exceeds the expression size budget")
        if isinstance(part, sympy.Rational):
            bits = max(bits, int(part.p).bit_length(), int(part.q).bit_length())
    return bits


MATH_OPERATIONS: Mapping[MathPlanOperation, MathOperation] = {
    "differentiate": MathOperation(
        label="Derivative",
        inputs=("expression",),
        output="expression",
        execute=_differentiate,
        wording="the derivative of {source}",
        at_point_wording="the gradient of {source} at {variable} = {point}",
    ),
    "solve_real_zeros": MathOperation(
        label="Real roots",
        inputs=("expression",),
        output="set",
        execute=_solve_real_zeros,
        wording="all real zeros of {source}",
    ),
    "evaluate_at": MathOperation(
        label="Value at point",
        inputs=("expression", "scalar"),
        output="scalar",
        execute=_evaluate_at,
        wording="{at_point}",
    ),
    "expand": MathOperation(
        label="Expanded expression",
        inputs=("expression",),
        output="expression",
        execute=lambda operands: operands.expression.expand(),
        wording="the expanded form of {source}",
    ),
    "factor": MathOperation(
        label="Factored expression",
        inputs=("expression",),
        output="expression",
        execute=lambda operands: operands.expression.factor(operands.variable),
        wording="the factorisation of {source} over the rationals",
    ),
    "simplify": MathOperation(
        label="Simplified expression",
        inputs=("expression",),
        output="expression",
        execute=lambda operands: operands.expression.simplify(),
        wording="an expression equivalent to {source}",
    ),
}
