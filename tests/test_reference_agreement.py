"""Agreement statistics used by the reference-set READMEs."""

import pytest

from scripts import reference_agreement as agreement


def _pairs(confusion: list[list[int]]) -> tuple[list[int], list[int]]:
    a: list[int] = []
    b: list[int] = []
    for i, row in enumerate(confusion):
        for j, count in enumerate(row):
            a += [i] * count
            b += [j] * count
    return a, b


def test_matches_the_published_mathematics_figures():
    a, b = _pairs([[7, 12, 0], [4, 17, 0], [3, 15, 2]])
    assert agreement.quadratic_kappa(a, b, 3) == pytest.approx(0.22, abs=0.005)
    assert agreement.krippendorff_interval(a, b) == pytest.approx(0.21, abs=0.005)


def test_perfect_agreement_is_one():
    a, b = _pairs([[3, 0, 0], [0, 4, 0], [0, 0, 2]])
    assert agreement.quadratic_kappa(a, b, 3) == pytest.approx(1.0)
    assert agreement.krippendorff_interval(a, b) == pytest.approx(1.0)
