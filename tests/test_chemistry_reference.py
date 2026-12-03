from fractions import Fraction
from typing import cast

import pytest

from edcraft_validator.domains.chemistry import reference as chemistry
from edcraft_validator.domains.chemistry.reference import (
    AtomCountProblem,
    Givens,
    ReactionSkeleton,
    YieldProblem,
    YieldSteps,
    compute,
)
from edcraft_validator.domains.execution_engine import ExecutionEngine
from edcraft_validator.validation.validation_contracts import ValidationFailure


def test_execution_engine_balances_a_concrete_reaction_skeleton() -> None:
    problem = ReactionSkeleton(("KClO3",), ("KCl", "O2"))

    result = compute(problem, {})

    assert result.answer == (2, 2, 3)
    assert result.steps.elements == ("Cl", "K", "O")


def test_execution_engine_counts_atoms_from_the_displayed_formula() -> None:
    result = compute(AtomCountProblem("Ca(OH)2", "O"), {"molecule_count": 3})

    assert result.answer == 6
    assert result.steps.atoms_per_unit == 2


def test_execution_engine_counts_zero_when_a_valid_element_is_absent() -> None:
    result = compute(AtomCountProblem("NaCl", "O"), {"molecule_count": 3})

    assert result.answer == 0
    assert result.steps.atoms_per_unit == 0


def test_execution_engine_rejects_an_unknown_element() -> None:
    with pytest.raises(ValidationFailure) as error:
        compute(AtomCountProblem("NaCl", "Xx"), {"molecule_count": 3})

    assert error.value.code == "CHEM_FORMULA_UNKNOWN_ELEMENT"


@pytest.mark.parametrize(
    "givens", [{}, {"molecule_count": "1/2"}, {"molecule_count": 0}]
)
def test_execution_engine_requires_a_positive_whole_formula_unit_count(
    givens: Givens,
) -> None:
    with pytest.raises(ValidationFailure) as error:
        compute(AtomCountProblem("NaCl", "Na"), givens)

    assert error.value.code == "CHEM_AUTHORED_COUNT_DOMAIN"


def test_execution_engine_produces_exact_yield_and_both_reactant_extents() -> None:
    engine: ExecutionEngine[YieldProblem, Givens, Fraction, YieldSteps] = chemistry
    problem = YieldProblem(ReactionSkeleton(("Al", "Cl2"), ("AlCl3",)), (2, 3, 2), 1)

    result = engine.compute(problem, {"first_amount": "3", "second_amount": "2"})

    assert result.answer == Fraction(4, 3)
    assert result.steps.reactant_extents == (Fraction(3, 2), Fraction(2, 3))
    assert result.steps.product_coefficient == 2


@pytest.mark.parametrize(
    ("equation", "coefficients"),
    [
        (ReactionSkeleton(("KClO3",), ("KCl", "O2")), (2, 2, 3)),
        (
            ReactionSkeleton(("Al", "NaOH", "H2O"), ("H2", "NaAlO2")),
            (2, 2, 2, 3, 2),
        ),
    ],
)
def test_execution_engine_yield_requires_two_reactants(
    equation: ReactionSkeleton, coefficients: tuple[int, ...]
) -> None:
    problem = YieldProblem(equation, coefficients, 1)

    with pytest.raises(ValidationFailure) as error:
        compute(problem, {"first_amount": "3", "second_amount": "2"})

    assert error.value.code == "CHEM_AUTHORED_REACTANT_COUNT"


def test_execution_engine_checks_the_equation_displayed_in_a_yield_problem() -> None:
    problem = YieldProblem(ReactionSkeleton(("Al", "Cl2"), ("AlCl3",)), (4, 6, 4), 1)

    with pytest.raises(ValidationFailure) as error:
        compute(problem, {"first_amount": "3", "second_amount": "2"})

    assert error.value.code == "CHEM_AUTHORED_EQUATION_MISMATCH"


@pytest.mark.parametrize(
    ("product_index", "first_amount", "error_code"),
    [
        (2, "3", "CHEM_AUTHORED_PRODUCT_INDEX"),
        (1, "0", "CHEM_AUTHORED_AMOUNT_DOMAIN"),
    ],
)
def test_execution_engine_rejects_out_of_domain_yield_inputs(
    product_index: int, first_amount: str, error_code: str
) -> None:
    problem = YieldProblem(
        ReactionSkeleton(("Al", "Cl2"), ("AlCl3",)), (2, 3, 2), product_index
    )

    with pytest.raises(ValidationFailure) as error:
        compute(problem, {"first_amount": first_amount, "second_amount": "2"})

    assert error.value.code == error_code


@pytest.mark.parametrize(
    "givens",
    [
        {"first_amount": "3"},
        {"first_amount": "3", "second_amount": "litres"},
        {"first_amount": "3", "second_amount": "1/0"},
    ],
)
def test_execution_engine_requires_two_numeric_starting_amounts(givens: Givens) -> None:
    problem = YieldProblem(ReactionSkeleton(("Al", "Cl2"), ("AlCl3",)), (2, 3, 2), 1)

    with pytest.raises(ValidationFailure) as error:
        compute(problem, givens)

    assert error.value.code == "CHEM_AUTHORED_AMOUNT_DOMAIN"


def test_execution_engine_reports_an_unsupported_problem() -> None:
    with pytest.raises(ValidationFailure) as error:
        compute(cast(YieldProblem, object()), {})

    assert error.value.code == "CHEM_AUTHORED_UNSUPPORTED_PROBLEM"
