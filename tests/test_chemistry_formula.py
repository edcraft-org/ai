"""Strict formula parser tests for the chemistry domain."""

import pytest

from edcraft_validator.domains.chemistry.elements import ELEMENT_SYMBOLS
from edcraft_validator.domains.chemistry.formula import (
    FormulaError,
    canonical_formula,
    parse_formula,
)

POSITIVE_CASES = [
    ("H2O", {"H": 2, "O": 1}),
    ("C10H22", {"C": 10, "H": 22}),
    ("Ca(OH)2", {"Ca": 1, "H": 2, "O": 2}),
    ("Al2(SO4)3", {"Al": 2, "O": 12, "S": 3}),
    ("CuSO4·5H2O", {"Cu": 1, "H": 10, "O": 9, "S": 1}),
    ("(((H)2)3)4", {"H": 24}),
    ("H999", {"H": 999}),
    ("OH2", {"H": 2, "O": 1}),
]


@pytest.mark.parametrize(("text", "expected"), POSITIVE_CASES)
def test_parse_formula_returns_sorted_element_counts(
    text: str, expected: dict[str, int]
) -> None:
    counts = parse_formula(text)

    assert counts == expected
    assert list(counts) == sorted(counts)


def test_hydrate_spellings_are_equivalent() -> None:
    dotted = parse_formula("CuSO4·5H2O")

    assert parse_formula("CuSO4.5H2O") == dotted
    assert parse_formula("CuSO4*5H2O") == dotted
    assert canonical_formula("CuSO4.5H2O") == "CuSO4·5H2O"
    assert canonical_formula("CuSO4*5H2O") == "CuSO4·5H2O"
    assert canonical_formula("CuSO4·5H2O") == "CuSO4·5H2O"


def test_maximum_formula_length_is_accepted() -> None:
    formula = "H2O" * 21 + "H"

    assert len(formula) == 64
    assert parse_formula(formula)["O"] == 21


def test_carbon_monoxide_and_cobalt_are_distinct() -> None:
    assert parse_formula("CO") == {"C": 1, "O": 1}
    assert parse_formula("Co") == {"Co": 1}


def test_element_table_holds_every_iupac_symbol() -> None:
    assert len(ELEMENT_SYMBOLS) == 118
    assert {"H", "C", "O", "Og"} <= ELEMENT_SYMBOLS


ERROR_CASES = [
    ("", "CHEM_FORMULA_EMPTY"),
    ("   ", "CHEM_FORMULA_EMPTY"),
    ("H 2O", "CHEM_FORMULA_EMPTY"),
    ("H2O ", "CHEM_FORMULA_EMPTY"),
    ("H2O" * 21 + "HH", "CHEM_FORMULA_TOO_LONG"),
    ("Na+", "CHEM_FORMULA_CHARGE"),
    ("SO4^2-", "CHEM_FORMULA_CHARGE"),
    ("H2O(l)", "CHEM_FORMULA_STATE_SYMBOL"),
    ("H2O(aq)", "CHEM_FORMULA_STATE_SYMBOL"),
    ("e", "CHEM_FORMULA_ELECTRON"),
    ("e-", "CHEM_FORMULA_ELECTRON"),
    ("13C", "CHEM_FORMULA_ISOTOPE"),
    ("[13C]", "CHEM_FORMULA_ISOTOPE"),
    ("D2O", "CHEM_FORMULA_ISOTOPE"),
    ("T2O", "CHEM_FORMULA_ISOTOPE"),
    ("Xx", "CHEM_FORMULA_UNKNOWN_ELEMENT"),
    ("((((H))))", "CHEM_FORMULA_DEPTH"),
    ("H1000", "CHEM_FORMULA_COUNT_LIMIT"),
    ("H0", "CHEM_FORMULA_COUNT_LIMIT"),
    ("H02", "CHEM_FORMULA_COUNT_LIMIT"),
    ("H2O)", "CHEM_FORMULA_SYNTAX"),
    ("(H2O", "CHEM_FORMULA_SYNTAX"),
    ("h2o", "CHEM_FORMULA_SYNTAX"),
    ("()", "CHEM_FORMULA_SYNTAX"),
    ("CuSO4·", "CHEM_FORMULA_SYNTAX"),
    ("H1.5", "CHEM_FORMULA_SYNTAX"),
    (".5H2O", "CHEM_FORMULA_SYNTAX"),
    ("co", "CHEM_FORMULA_SYNTAX"),
    ("H[2]", "CHEM_FORMULA_SYNTAX"),
]


@pytest.mark.parametrize(("text", "code"), ERROR_CASES)
def test_parse_formula_rejects_invalid_text(text: str, code: str) -> None:
    with pytest.raises(FormulaError) as raised:
        parse_formula(text)

    assert raised.value.code == code
    assert raised.value.message
    assert str(raised.value) == raised.value.message


def test_canonical_formula_rejects_invalid_text() -> None:
    with pytest.raises(FormulaError) as raised:
        canonical_formula("CuSO4·")

    assert raised.value.code == "CHEM_FORMULA_SYNTAX"
