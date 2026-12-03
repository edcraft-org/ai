"""Bounded answer/option checks shared by sampled validation and draft generation."""

import json
import math
from typing import Any

from edcraft_validator.domains.code.code_schemas import TemplateValidationError
from edcraft_validator.domains.code.code_types import AnswerTarget, ParameterValue
from edcraft_validator.tools.python_execution import ExecutionResult
from edcraft_validator.value_comparison import equivalent, same_value_shape


def same_python_answer(proposed: Any, actual: Any) -> bool:
    """Compare Python result types exactly and allow rounding error in floats."""
    if type(proposed) is not type(actual):
        return False
    if isinstance(actual, float):
        return (
            math.isfinite(proposed)
            and math.isfinite(actual)
            and math.isclose(proposed, actual, rel_tol=1e-9, abs_tol=1e-9)
        )
    if isinstance(actual, list):
        return len(proposed) == len(actual) and all(
            same_python_answer(left, right)
            for left, right in zip(proposed, actual, strict=True)
        )
    if isinstance(actual, dict):
        return proposed.keys() == actual.keys() and all(
            same_python_answer(proposed[key], actual[key]) for key in actual
        )
    return proposed == actual


def execution_answer(execution: ExecutionResult, target: AnswerTarget) -> Any:
    """Read the declared answer from a successful Python execution."""
    if target == "return_value":
        return execution.answer
    summary = execution.trace_summary
    count = summary.get(target) if isinstance(summary, dict) else None
    if type(count) is not int or count < 0:
        raise TemplateValidationError(
            f"execution did not provide a valid count for answer target {target!r}",
            code="ANSWER_TARGET_UNAVAILABLE",
            field="answer_target",
        )
    return count


def validate_supported_answer(inputs: dict[str, ParameterValue], answer: Any) -> None:
    valid = type(answer) in {int, float, str} or (
        type(answer) is list and all(type(item) is int for item in answer)
    )
    if not valid:
        raise TemplateValidationError(
            "answers must be numbers, strings, or integer lists; "
            f"received {type(answer).__name__} for inputs {inputs}",
            code="ANSWER_TYPE_UNSUPPORTED",
            field="answer_expression",
            inputs=inputs,
        )


def require_json_value(value: Any, label: str) -> None:
    try:
        json.dumps(value, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise TemplateValidationError(f"{label} is not a finite JSON value") from exc


def _validate_distractors(
    inputs: dict[str, ParameterValue], answer: Any, distractors: list[Any]
) -> None:
    for index, distractor in enumerate(distractors):
        _validate_distractor_value(inputs, answer, distractor, index)
        if any(equivalent(distractor, previous) for previous in distractors[:index]):
            raise TemplateValidationError(
                f"distractor {index} is duplicated for inputs {inputs}",
                code="DISTRACTOR_DUPLICATE",
                field=f"distractors.{index}",
                inputs=inputs,
            )


def _validate_distractor_value(
    inputs: dict[str, ParameterValue],
    answer: Any,
    distractor: Any,
    index: int,
) -> None:
    _validate_distractor_type(inputs, answer, distractor, index)

    if equivalent(distractor, answer):
        raise TemplateValidationError(
            f"distractor {index} equals the answer for inputs {inputs}",
            code="DISTRACTOR_EQUALS_ANSWER",
            field=f"distractors.{index}",
            inputs=inputs,
        )


def _validate_distractor_type(inputs, answer, distractor, index):
    require_json_value(distractor, f"distractor {index}")
    if not same_value_shape(distractor, answer):
        raise TemplateValidationError(
            f"distractor {index} has the wrong type for inputs {inputs}",
            code="DISTRACTOR_TYPE_MISMATCH",
            field=f"distractors.{index}",
            inputs=inputs,
        )
