from fractions import Fraction

import pytest

from edcraft_validator.domains.h2.checks import identity, option_row, verify
from edcraft_validator.domains.h2.families import question
from edcraft_validator.domains.h2.schemas import Candidate
from edcraft_validator.validation.distractor_pool import select_fixed_subset


@pytest.mark.parametrize(
    "left,right",
    [
        ("2√3", "√12"),
        ("−2 √3", "-sqrt(12)"),
        ("(2/3)√3", "2 × √(3)/3"),
        ("√12/2", "√3"),
        ("√9/6", "1/2"),
        ("0√3", "0"),
        ("0.5", "1/2"),
        ("12.5%", "1/8"),
        (".125", "12.5 %"),
        ("1.2e-3", "0.0012"),
        ("1.2 × 10^−3", "1.2 × 10⁻³"),
        ("1.2*10^3", "1200"),
    ],
)
def test_exact_numeric_forms_compare_by_value(left, right):
    assert identity(left, "value") == identity(right, "value")


@pytest.mark.parametrize(
    "left,right",
    [
        ("−2√3", "√12"),
        ("2√3", "√6"),
        ("√2", "1.414213562373"),
        ("32.5%", "0.32"),
        ("1.2e-3", "1.2e-2"),
        ("1 cm", "0.01 m"),
        ("1 + 2", "3"),
        ("1 2", "12"),
        ("√(2+10)", "√12"),
        ("2/3√3", "(2/3)√3"),
    ],
)
def test_differing_values_and_out_of_grammar_labels_remain_distinct(left, right):
    assert identity(left, "value") != identity(right, "value")


@pytest.mark.parametrize(
    "label",
    ["1e999999999999", "1e101", "√999999999999999999999", "9/0", "sqrt(x)", "1%%"],
)
def test_unsupported_literals_are_kept_as_text(label):
    assert identity(label, "value") == label


def test_exact_text_preserves_numeric_spelling_and_whitespace():
    assert identity(" 05 ", "exact_text") == " 05 "
    assert identity("0.050", "exact_text") != identity("5%", "exact_text")
    assert identity("2√3", "exact_text") != identity("√12", "exact_text")
    assert identity("0.050", "value") == Fraction(1, 20)


def test_option_qualification_excludes_a_semantically_correct_radical():
    item = question("Find the exact value.", "2√3", ("√12", "3", "4", "5"))
    assert select_fixed_subset([option_row(item, 6, "value")], 3) == (1, 2, 3)


def test_worked_answer_claim_accepts_an_exact_equivalent_percentage():
    candidate = Candidate(
        family="6.2",
        example_answer="31.25%",
        subject="math",
        template_id="fraction-claim",
        difficulty="easy",
        required=3,
    )
    assert verify(candidate).status == "passed"
