import operator

import pytest

from edcraft_validator.validation.distractor_pool import (
    DistractorPoolError,
    OptionValue,
    sample_assignments,
    select_fixed_subset,
)


def opt(v):
    return OptionValue(v, str(v))


def test_select_one_fixed_set_across_rows_with_semantic_and_display_collisions():
    # Recipe 1 matches the key on row 1, 2 on row 2. The third and fourth
    # recipes round to the same text despite having different exact values.
    rows = [
        (opt(0), [opt(0), opt(2), OptionValue(3.1, "3"), opt(3), opt(5), opt(6)]),
        (opt(0), [opt(1), OptionValue(0, "0.00"), opt(3), opt(4), opt(5), opt(6)]),
    ]
    assert select_fixed_subset(rows, 3, equivalent=operator.eq) == (2, 4, 5)


def test_no_trio_even_when_each_row_has_some_trio():
    rows = [
        (opt(0), [opt(1), opt(2), opt(3), None, None, None]),
        (opt(0), [None, None, None, opt(4), opt(5), opt(6)]),
    ]
    with pytest.raises(DistractorPoolError, match=r"sample 2 .*rare"):
        select_fixed_subset(
            rows, 3, assignments=[{"case": "ordinary"}, {"case": "rare"}]
        )


@pytest.mark.parametrize("n", [1, 3, 4, 10])
def test_requested_count_can_vary_and_pool_size_is_exact(n):
    pool = [opt(i + 1) for i in range(n + 3)]
    assert len(select_fixed_subset([(opt(0), pool)], n)) == n
    with pytest.raises(DistractorPoolError, match="Expected"):
        select_fixed_subset([(opt(0), pool[:-1])], n)


def test_related_values_and_boundaries_with_bounded_reproducible_big_domain():
    axes = {"a": range(-5000, 5001), "b": range(-5000, 5001), "c": ["blue", "red"]}
    draws = sample_assignments(axes, budget=32, seed=82)
    assert draws == sample_assignments(axes, budget=32, seed=82)
    assert 3 < len(draws) <= 32
    assert any(d["a"] == 0 for d in draws)
    assert any(d["a"] == -d["b"] != 0 for d in draws)
    assert all(all(v in axes[k] for k, v in row.items()) for row in draws)
