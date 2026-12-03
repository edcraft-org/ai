"""Exact equation-balancing tests for the chemistry domain."""

import pytest

from edcraft_validator.domains.chemistry.balance import (
    BalanceError,
    balance_equation,
    element_totals,
    first_unbalanced_element,
)


@pytest.mark.parametrize(
    ("reactants", "products", "expected"),
    [
        (["C3H8", "O2"], ["CO2", "H2O"], (1, 5, 3, 4)),
        (["Fe", "O2"], ["Fe2O3"], (4, 3, 2)),
        (["CuSO4·5H2O"], ["CuSO4", "H2O"], (1, 1, 5)),
    ],
)
def test_known_balances(
    reactants: list[str], products: list[str], expected: tuple[int, ...]
) -> None:
    result = balance_equation(reactants, products)

    assert result.coefficients == expected
    assert result.nullity == 1


def test_result_carries_the_conservation_matrix() -> None:
    result = balance_equation(["CH4", "O2"], ["CO2", "H2O"])

    assert result.elements == ("C", "H", "O")
    assert result.matrix == (
        (1, 0, -1, 0),
        (4, 0, 0, -2),
        (0, 2, -2, -1),
    )


def test_two_independent_balances_are_ambiguous() -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(["H2", "O2"], ["H2O", "H2O2"])

    assert raised.value.code == "CHEM_AMBIGUOUS_BALANCE"


def test_reaction_without_a_balance_is_rejected() -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(["H2"], ["O2"])

    assert raised.value.code == "CHEM_NO_BALANCE"


@pytest.mark.parametrize(
    ("reactants", "products"),
    [
        (["H2", "O2"], ["H2O", "N2"]),
        (["H2"], ["O2", "H2O"]),
    ],
)
def test_zero_or_mixed_sign_null_vector_is_rejected(
    reactants: list[str], products: list[str]
) -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(reactants, products)

    assert raised.value.code == "CHEM_NO_POSITIVE_BALANCE"


def test_species_limit_rejects_nine_species() -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(
            ["H2", "O2", "N2", "Cl2", "Na"],
            ["HCl", "H2O", "NO2", "NaCl"],
        )

    assert raised.value.code == "CHEM_SPECIES_LIMIT"


def test_element_limit_rejects_eleven_elements() -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(
            ["NaKMgCaAlLiRbCsFrBaSr", "O2"],
            ["H2O", "NaCl"],
        )

    assert raised.value.code == "CHEM_ELEMENT_LIMIT"


def test_coefficient_above_ninety_nine_is_rejected() -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(["C66H134", "O2"], ["CO2", "H2O"])

    assert raised.value.code == "CHEM_COEFFICIENT_LIMIT"


def test_duplicate_species_are_rejected_including_hydrate_spellings() -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(["CuSO4·5H2O"], ["CuSO4.5H2O"])

    assert raised.value.code == "CHEM_DUPLICATE_SPECIES"

    with pytest.raises(BalanceError) as raised:
        balance_equation(["H2", "H2"], ["H2O"])

    assert raised.value.code == "CHEM_DUPLICATE_SPECIES"


@pytest.mark.parametrize(
    ("reactants", "products"),
    [([], ["H2O"]), (["H2O"], [])],
)
def test_empty_side_is_rejected(reactants: list[str], products: list[str]) -> None:
    with pytest.raises(BalanceError) as raised:
        balance_equation(reactants, products)

    assert raised.value.code == "CHEM_EMPTY_SIDE"


def test_element_totals_counts_atoms_on_one_side() -> None:
    assert element_totals(["CH4", "O2"], [1, 2]) == {"C": 1, "H": 4, "O": 4}


def test_first_unbalanced_element_reports_the_first_perturbation() -> None:
    reactants = ["CH4", "O2"]
    products = ["CO2", "H2O"]
    balanced = balance_equation(reactants, products).coefficients

    assert first_unbalanced_element(reactants, products, balanced) is None
    assert first_unbalanced_element(reactants, products, (1, 1, 1, 2)) == (
        "O",
        2,
        4,
    )
    assert first_unbalanced_element(reactants, products, (1, 2, 2, 2)) == (
        "C",
        1,
        2,
    )
