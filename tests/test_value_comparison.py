from edcraft_validator.value_comparison import equivalent


def test_numeric_equivalence_uses_tolerance() -> None:
    # Binary floating-point arithmetic does not represent 0.1 or 0.2 exactly.
    assert equivalent(0.1 + 0.2, 0.3)


def test_bool_is_not_equivalent_to_integer() -> None:
    # Python considers True == 1, but they represent different answer types.
    assert not equivalent(True, 1)


def test_nested_values_are_compared() -> None:
    # Numeric tolerance should apply recursively inside structured answers.
    assert equivalent({"values": [1, 2.0]}, {"values": [1.0, 2]})


def test_different_nested_values_are_not_equivalent() -> None:
    # Nested values with a different element must fail equivalence.
    assert not equivalent({"values": [1, 2]}, {"values": [1, 3]})


def test_lists_of_different_lengths_are_not_equivalent() -> None:
    # Lists with different shapes cannot represent the same answer.
    assert not equivalent([1, 2], [1, 2, 3])


def test_non_finite_numbers_are_not_equivalent() -> None:
    # NaN must never validate as a stable, JSON-compatible answer.
    assert not equivalent(float("nan"), float("nan"))


def test_different_scalar_types_are_not_equivalent() -> None:
    # String and numeric answers must not be coerced into equivalence.
    assert not equivalent("16", 16)


def test_distinct_whole_numbers_stay_distinct_at_large_magnitudes() -> None:
    assert not equivalent(999_999_999, 1_000_000_000)
    assert not equivalent([999_999_999.0], [1_000_000_000])
    assert equivalent(1_000_000_000, 1_000_000_000.0)
