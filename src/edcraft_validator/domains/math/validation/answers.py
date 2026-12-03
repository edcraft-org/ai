"""Compile structured answer recipes into the SymPy objects graders compare.

Recipes are typed expression trees, never text: there is no parser and no
``parse_expr`` on model output anywhere in this module. The deterministic engine
grades the compiled value; the form registry inspects its shape.
"""

from __future__ import annotations

from collections.abc import Mapping
from fractions import Fraction

import sympy

from edcraft_validator.domains.math.engine.conditions import conditions_from_ast
from edcraft_validator.domains.math.engine.context import compile_real_expression
from edcraft_validator.domains.math.engine.contracts import EngineUnsupported
from edcraft_validator.domains.math.engine.reference import compile_closed_real
from edcraft_validator.domains.math.engine.scalar import (
    require_reference_expression_domain,
)
from edcraft_validator.domains.math.engine.validation import validate_expression
from edcraft_validator.domains.math.ir.compile import (
    MathCompileError,
    build_symbols,
    compile_expr,
)
from edcraft_validator.domains.math.ir.instantiate import (
    fold_numeric_subtrees,
    render_authored_expr,
    render_authored_expr_latex,
    substitute_expr,
)
from edcraft_validator.domains.math.ir.schema import (
    AnswerRecipe,
    Distractor,
    Expr,
    MathItemSpec,
    RecipeInterval,
    SymbolSpec,
)


def compile_reference_option(
    item: MathItemSpec,
    option: AnswerRecipe | Distractor,
    params: Mapping[str, Fraction] | None,
) -> sympy.Expr | sympy.Set:
    """Compile the model's option in the final step's declared answer lane."""
    target = item.goal.target_kind
    if target == "set":
        return compile_solution_option(option, params)
    if target not in {"expression", "scalar"}:
        raise EngineUnsupported("the chain has no supported final answer type")
    if isinstance(option, AnswerRecipe):
        kind = "numeric" if target == "scalar" else "expression"
        if option.kind != kind or len(option.items) != 1:
            raise EngineUnsupported(f"the {target} key must use a {kind} recipe")
        expression = option.items[0]
    else:
        if option.value is None:
            raise EngineUnsupported(f"a {target} distractor must use one value")
        expression = option.value
    if target == "scalar":
        return compile_closed_real(expression, params or {})

    variable = item.symbols[0]  # operation-chain schema requires one real variable
    symbols = {variable.name: sympy.Symbol(variable.name, real=True)}
    bound = substitute_expr(expression, params or {})
    validate_expression(bound, {variable.name})

    def compile_operand(node: Expr) -> sympy.Expr:
        return compile_real_expression(node, symbols)

    conditions = conditions_from_ast(bound, compile_operand)
    value = compile_operand(bound)
    require_reference_expression_domain(value, conditions, variable)
    return value


def render_reference_form_option(
    item: MathItemSpec,
    option: AnswerRecipe | Distractor,
    params: Mapping[str, Fraction] | None,
) -> tuple[str, str]:
    """Render an already checked option without changing its required form."""
    expression = option.items[0] if isinstance(option, AnswerRecipe) else option.value
    assert expression is not None  # checked expression options have one value
    symbols = build_symbols(item.symbols)
    folded = fold_numeric_subtrees(expression, symbols, params)
    return (
        render_authored_expr(folded, symbols, params),
        render_authored_expr_latex(folded, symbols, params),
    )


def compile_solution_option(
    option: AnswerRecipe | Distractor, params: Mapping[str, Fraction] | None
) -> sympy.Set:
    """Compile a closed finite root-set recipe, checking even erased subterms."""
    if isinstance(option, AnswerRecipe):
        if option.kind != "set":
            raise EngineUnsupported("the solution key must use a set recipe")
        items = option.items
    elif option.value is not None:
        items = [option.value]
    elif not option.components:
        items = option.items
    else:
        raise EngineUnsupported("a solution distractor must use items or one value")
    if len(items) > 64:
        raise EngineUnsupported("the solution option exceeds the finite-set budget")

    return sympy.FiniteSet(*(compile_closed_real(item, params or {}) for item in items))


def compile_answer_recipe(
    recipe: AnswerRecipe,
    symbol_specs: list[SymbolSpec],
    params: Mapping[str, Fraction] | None = None,
) -> object:
    """Compile a structured answer recipe into the SymPy object graders compare."""
    symbols = build_symbols(symbol_specs)

    try:
        return _compile_recipe(recipe, symbols, params or {})
    except MathCompileError as exc:
        raise MathCompileError(f"invalid {recipe.kind} answer recipe: {exc}") from exc
    except (TypeError, ValueError, ZeroDivisionError) as exc:
        # SymPy's constructors refuse malformed values; report that as an
        # uncompilable recipe rather than letting it escape the harness.
        raise MathCompileError(f"invalid {recipe.kind} answer recipe: {exc}") from exc


def _compile_recipe(
    recipe: AnswerRecipe,
    symbols: dict[str, sympy.Symbol],
    params: Mapping[str, Fraction],
) -> object:
    def compile_item(expr: Expr) -> sympy.Expr:
        return compile_expr(expr, symbols, params)

    if recipe.kind in {"numeric", "expression"}:
        if len(recipe.items) != 1:
            raise MathCompileError(
                f"{recipe.kind} answer recipes need exactly one item"
            )
        return compile_item(recipe.items[0])
    if recipe.kind == "set":
        return sympy.FiniteSet(*[compile_item(item) for item in recipe.items])
    if recipe.kind == "tuple":
        return sympy.Tuple(*[compile_item(item) for item in recipe.items])
    if recipe.kind == "matrix":
        if recipe.matrix is None:
            raise MathCompileError("matrix answer recipes need a matrix value")
        return sympy.Matrix(
            [[compile_item(cell) for cell in row] for row in recipe.matrix]
        )
    if recipe.kind == "interval":
        if recipe.interval is None:
            raise MathCompileError("interval answer recipes need an interval value")
        return _compile_recipe_interval(recipe.interval, symbols, params)
    if recipe.kind == "boolean":
        if recipe.boolean is None:
            raise MathCompileError("boolean answer recipes need a boolean value")
        return sympy.true if recipe.boolean else sympy.false
    raise MathCompileError(f"unsupported answer recipe kind {recipe.kind!r}")


def _compile_recipe_interval(
    interval: RecipeInterval,
    symbols: dict[str, sympy.Symbol],
    params: Mapping[str, Fraction],
) -> sympy.Interval:
    lower = (
        sympy.S.NegativeInfinity
        if interval.lower is None
        else compile_expr(interval.lower, symbols, params)
    )
    upper = (
        sympy.S.Infinity
        if interval.upper is None
        else compile_expr(interval.upper, symbols, params)
    )

    return sympy.Interval(
        lower,
        upper,
        left_open=interval.lower_open,
        right_open=interval.upper_open,
    )
