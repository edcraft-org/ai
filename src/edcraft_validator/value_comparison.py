import math
from typing import Any


def equivalent(left: Any, right: Any, *, tolerance: float = 1e-9) -> bool:
    """Compare JSON-like answers without treating booleans as integers."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right) and left == right

    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        if (isinstance(left, int) or left.is_integer()) and (
            isinstance(right, int) or right.is_integer()
        ):
            return left == right
        try:
            return (
                math.isfinite(left)
                and math.isfinite(right)
                and math.isclose(left, right, rel_tol=tolerance, abs_tol=tolerance)
            )
        except OverflowError:
            # An arbitrary-precision integer may exceed the range of floats.
            return False

    if isinstance(left, list) and isinstance(right, list):
        return len(left) == len(right) and all(
            equivalent(a, b, tolerance=tolerance)
            for a, b in zip(left, right, strict=True)
        )

    if isinstance(left, dict) and isinstance(right, dict):
        return left.keys() == right.keys() and all(
            equivalent(left[key], right[key], tolerance=tolerance) for key in left
        )

    return type(left) is type(right) and left == right


def same_value_shape(left: Any, right: Any) -> bool:
    """Return whether two JSON values have compatible MCQ answer shapes."""
    if isinstance(left, bool) or isinstance(right, bool):
        return type(left) is type(right)
    if isinstance(left, (int, float)) and isinstance(right, (int, float)):
        return True
    if isinstance(left, list) or isinstance(right, list):
        return isinstance(left, list) and isinstance(right, list)
    if isinstance(left, dict) or isinstance(right, dict):
        return isinstance(left, dict) and isinstance(right, dict)
    return type(left) is type(right)
