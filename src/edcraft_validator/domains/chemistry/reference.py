"""Chemistry execution engine over formulas, reaction skeletons and amounts."""

from collections.abc import Mapping
from dataclasses import dataclass
from fractions import Fraction
from typing import overload

from edcraft_validator.domains.chemistry.balance import BalanceResult, balance_equation
from edcraft_validator.domains.chemistry.elements import ELEMENT_SYMBOLS
from edcraft_validator.domains.chemistry.formula import parse_formula
from edcraft_validator.domains.execution_engine import ComputeResult, Operation
from edcraft_validator.validation.validation_contracts import ValidationFailure


@dataclass(frozen=True)
class ReactionSkeleton:
    reactants: tuple[str, ...]
    products: tuple[str, ...]


@dataclass(frozen=True)
class AtomCountProblem:
    formula: str
    element: str


@dataclass(frozen=True)
class YieldProblem:
    equation: ReactionSkeleton
    displayed_coefficients: tuple[int, ...]
    product_index: int  # one-based, as displayed


@dataclass(frozen=True)
class AtomCountSteps:
    atoms_per_unit: int


@dataclass(frozen=True)
class YieldSteps:
    coefficients: tuple[int, ...]
    reactant_extents: tuple[Fraction, Fraction]
    product_coefficient: int


type BalanceReference = ComputeResult[tuple[int, ...], BalanceResult]
type AtomCountReference = ComputeResult[int, AtomCountSteps]
type YieldReference = ComputeResult[Fraction, YieldSteps]
type ChemistryReference = BalanceReference | AtomCountReference | YieldReference
type Givens = Mapping[str, int | str]


def _formula_unit_count(givens: Givens) -> int:
    value = givens.get("molecule_count")
    try:
        count = int(value) if isinstance(value, str) else value
    except ValueError:
        count = None
    if type(count) is not int or count < 1:
        raise ValidationFailure(
            "Expected a positive whole number of formula units.",
            code="CHEM_AUTHORED_COUNT_DOMAIN",
        )
    return count


def _count_atoms(formula: str, element: str, count: int) -> AtomCountReference:
    if element not in ELEMENT_SYMBOLS:
        raise ValidationFailure(
            f"Unknown element symbol {element!r}.", code="CHEM_FORMULA_UNKNOWN_ELEMENT"
        )
    per_unit = parse_formula(formula).get(element, 0)
    return ComputeResult(answer=per_unit * count, steps=AtomCountSteps(per_unit))


def _product_yield(
    amounts: tuple[Fraction, Fraction],
    coefficients: tuple[int, ...],
    product_index: int,
) -> YieldReference:
    first, second = amounts
    if first <= 0 or second <= 0:
        raise ValidationFailure(
            "Both starting amounts must be positive.",
            code="CHEM_AUTHORED_AMOUNT_DOMAIN",
        )
    extents = (first / coefficients[0], second / coefficients[1])
    product_coefficient = coefficients[1 + product_index]
    return ComputeResult(
        answer=min(extents) * product_coefficient,
        steps=YieldSteps(coefficients, extents, product_coefficient),
    )


BALANCE = Operation(
    inputs=("reactants", "products"), output="coefficients", execute=balance_equation
)
COUNT_ATOMS = Operation(
    inputs=("formula", "element", "molecule_count"),
    output="atom_count",
    execute=_count_atoms,
)
PRODUCT_YIELD = Operation(
    inputs=("reactant_amounts", "coefficients", "product_index"),
    output="theoretical_yield",
    execute=_product_yield,
)


@overload
def compute(problem: ReactionSkeleton, givens: Givens) -> BalanceReference: ...


@overload
def compute(problem: AtomCountProblem, givens: Givens) -> AtomCountReference: ...


@overload
def compute(problem: YieldProblem, givens: Givens) -> YieldReference: ...


def compute(
    problem: ReactionSkeleton | AtomCountProblem | YieldProblem, givens: Givens
) -> ChemistryReference:
    """Derive an exact answer from the displayed problem and concrete givens."""
    if isinstance(problem, AtomCountProblem):
        return COUNT_ATOMS.execute(
            problem.formula, problem.element, _formula_unit_count(givens)
        )
    if isinstance(problem, ReactionSkeleton):
        balance = BALANCE.execute(problem.reactants, problem.products)
        return ComputeResult(answer=balance.coefficients, steps=balance)

    if not isinstance(problem, YieldProblem):
        raise ValidationFailure(
            "Expected a supported Chemistry problem.",
            code="CHEM_AUTHORED_UNSUPPORTED_PROBLEM",
        )
    equation = problem.equation
    if len(equation.reactants) != 2:
        raise ValidationFailure(
            "Theoretical yield requires exactly two reactants.",
            code="CHEM_AUTHORED_REACTANT_COUNT",
        )
    coefficients = BALANCE.execute(equation.reactants, equation.products).coefficients
    if problem.displayed_coefficients != coefficients:
        raise ValidationFailure(
            f"The displayed balanced coefficients must be {coefficients}.",
            code="CHEM_AUTHORED_EQUATION_MISMATCH",
        )
    if not 1 <= problem.product_index <= len(equation.products):
        raise ValidationFailure(
            "The product index is out of bounds.", code="CHEM_AUTHORED_PRODUCT_INDEX"
        )
    try:
        amounts = (Fraction(givens["first_amount"]), Fraction(givens["second_amount"]))
    except (KeyError, TypeError, ValueError, ZeroDivisionError) as exc:
        raise ValidationFailure(
            "Provide numeric values for both starting amounts.",
            code="CHEM_AUTHORED_AMOUNT_DOMAIN",
        ) from exc
    return PRODUCT_YIELD.execute(amounts, coefficients, problem.product_index)
