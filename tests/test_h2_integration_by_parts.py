import re

from hypothesis import example, given, settings
from hypothesis import strategies as st

from edcraft_validator.domains.h2.catalogue import family_for
from edcraft_validator.domains.h2.selection import offered_families


def coefficients(expression: str) -> tuple[int, int]:
    match = re.fullmatch(r"\((-?\d+)x ([+−]) (\d+)\)e\^x", expression)
    assert match, expression
    slope, sign, intercept = match.groups()
    return int(slope), int(intercept) * (1 if sign == "+" else -1)


@given(st.integers(min_value=0, max_value=1023))
@example(0)
@example(1023)
@settings(max_examples=32, derandomize=True)
def test_only_one_displayed_function_differentiates_to_the_given_product(index):
    item = family_for("math", "5.3.parts-antiderivative").render(index)
    integrand = item.stem.split("antiderivative of ")[1].removesuffix("?")
    target = coefficients(integrand)
    options = (item.answer, *item.distractors)
    derivatives = [(a, a + b) for a, b in map(coefficients, options)]
    assert derivatives[0] == target
    assert len(set(derivatives)) == len(options) == 7
    assert target not in derivatives[1:]


def test_integration_by_parts_request_offers_the_antiderivative_family():
    prompt = (
        "H2 Ask students to select an antiderivative for a product "
        "using integration by parts."
    )
    assert "5.3.parts-antiderivative" in offered_families("math", prompt)
