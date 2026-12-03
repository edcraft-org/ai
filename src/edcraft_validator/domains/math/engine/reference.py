"""Maths execution engine for a plan of polynomial operations."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction

import sympy

from edcraft_validator.domains.execution_engine import ComputeResult
from edcraft_validator.domains.math.engine.conditions import (
    conditions_from_ast,
    require_closed_domain,
    symbol_domain,
)
from edcraft_validator.domains.math.engine.context import compile_real_expression
from edcraft_validator.domains.math.engine.contracts import (
    EngineUnknown,
    EngineUnsupported,
)
from edcraft_validator.domains.math.engine.validation import (
    bounded_number,
    validate_expression,
)
from edcraft_validator.domains.math.ir.instantiate import substitute_expr
from edcraft_validator.domains.math.ir.operations import (
    MATH_OPERATIONS,
    MathOperands,
    MathPlanOperation,
    MathValueKind,
)
from edcraft_validator.domains.math.ir.schema import (
    Expr,
    MathItemSpec,
    MathPlanStep,
    SymbolSpec,
)


class DegenerateMathReference(EngineUnsupported):
    """The concrete assignment cannot produce an admissible variant."""


@dataclass(frozen=True)
class MathReferenceProblem:
    expression: Expr
    variable: SymbolSpec
    steps: tuple[MathPlanStep, ...]
    target: str

    @classmethod
    def from_item(cls, item: MathItemSpec) -> MathReferenceProblem:
        goal = item.goal
        if (
            goal.kind != "operation_chain"
            or goal.expr is None
            or goal.steps is None
            or goal.target is None
            or len(item.symbols) != 1
        ):
            raise EngineUnsupported("a validated Maths operation chain is required")
        return cls(goal.expr, item.symbols[0], tuple(goal.steps), goal.target)


@dataclass(frozen=True)
class MathReferenceStep:
    id: str
    op: MathPlanOperation
    kind: MathValueKind
    value: sympy.Expr | sympy.Set
    point: sympy.Expr | None = None


type MathReferenceResult = ComputeResult[
    sympy.Expr | sympy.Set, tuple[MathReferenceStep, ...]
]


def compute(
    problem: MathReferenceProblem, givens: Mapping[str, Fraction]
) -> MathReferenceResult:
    """Execute the typed plan using the exact parameters for one question."""
    variable = sympy.Symbol(problem.variable.name, real=True)
    expression = _compile_polynomial(problem.expression, variable, givens)
    domain = symbol_domain(problem.variable)
    values: dict[str, sympy.Expr | sympy.Set] = {"expr": expression}
    steps: list[MathReferenceStep] = []
    for step in problem.steps:
        operation = MATH_OPERATIONS[step.op]
        expression = values[step.input]
        assert isinstance(expression, sympy.Expr)  # enforced by the plan validator
        point = None
        if step.point_input is not None:
            point = values[step.point_input]
            assert isinstance(point, sympy.Expr)  # enforced by the plan validator
        elif step.point is not None:
            try:
                point = compile_closed_real(step.point, givens)
            except EngineUnknown as exc:
                raise EngineUnknown(
                    f"could not verify the evaluation point: {exc}"
                ) from exc
            except ValueError as exc:
                raise EngineUnsupported(f"invalid evaluation point: {exc}") from exc
        value = operation.execute(MathOperands(expression, variable, domain, point))
        values[step.id] = value
        steps.append(
            MathReferenceStep(step.id, step.op, operation.output, value, point)
        )
    return ComputeResult(answer=values[problem.target], steps=tuple(steps))


def compile_closed_real(expr: Expr, givens: Mapping[str, Fraction]) -> sympy.Expr:
    """Compile an exact scalar and prove definedness before it can simplify away."""
    bound = substitute_expr(expr, givens)
    validate_expression(bound, set())
    require_closed_domain(
        conditions_from_ast(bound, lambda node: compile_real_expression(node, {}))
    )
    value = compile_real_expression(bound, {})
    if value.is_real is not True or value.is_finite is not True:
        raise EngineUnknown("the expression does not establish a finite real value")
    return value


def _compile_polynomial(
    expression: Expr, variable: sympy.Symbol, givens: Mapping[str, Fraction]
) -> sympy.Expr:
    try:
        bound = substitute_expr(expression, givens)
        validate_expression(bound, {variable.name})
        _validate_polynomial_tree(bound)
        compiled = compile_real_expression(bound, {variable.name: variable})
    except ValueError as exc:
        if isinstance(exc, EngineUnsupported):
            raise
        raise EngineUnsupported(f"the curve could not be compiled: {exc}") from exc
    if compiled.is_polynomial(variable) is not True:
        raise EngineUnsupported("the curve must be a real univariate polynomial")
    return compiled


def _validate_polynomial_tree(expression: Expr) -> bool:
    """Allow polynomial arithmetic over exact rational coefficients."""
    children = [_validate_polynomial_tree(child) for child in expression.args]
    depends_on_variable = expression.sym is not None or any(children)
    if expression.op in {None, "add", "sub", "mul"}:
        return depends_on_variable
    if expression.op == "div" and not children[1]:
        return depends_on_variable
    if expression.op == "pow":
        exponent = expression.args[1].num
        assert exponent is not None  # enforced by the expression budget
        power = bounded_number(exponent)
        if power.denominator == 1 and (power >= 0 or not depends_on_variable):
            return depends_on_variable
    raise EngineUnsupported(
        "the curve must be a polynomial with rational coefficients "
        "and no variable denominators"
    )
