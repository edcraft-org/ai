"""Expand and verify each seeded Python draft with isolated execution."""

from __future__ import annotations

import copy
import json
import math
from time import monotonic
from typing import Any

from edcraft_validator.domains.code.code_schemas import (
    CodeQuestionInstance,
    CodeTemplateCandidate,
    GeneratedQuestion,
    TemplateValidationError,
    ValidatedCodeTemplate,
)
from edcraft_validator.domains.code.code_types import ParameterValue
from edcraft_validator.domains.code.question_values import (
    _validate_distractors,
    execution_answer,
    require_json_value,
    same_python_answer,
    validate_supported_answer,
)
from edcraft_validator.domains.code.safe_expressions import SafeExpression
from edcraft_validator.domains.code.text_rendering import render_template
from edcraft_validator.domains.domain_support import seeded_index
from edcraft_validator.tools.python_analysis import analyze_python_subset
from edcraft_validator.tools.python_execution import (
    ExecutionResult,
    LocalPythonTool,
    PythonExecutionTool,
)
from edcraft_validator.validation.validation_contracts import (
    GenerationWorkerUnavailable,
)

MAX_GENERATION_ATTEMPTS = 32
GENERATION_TIMEOUT_SECONDS = 5.0
_INPUT_EXECUTION_ERRORS = {
    "EXECUTION_FAILED",
    "TRACE_LIMIT_EXCEEDED",
    "UNSUPPORTED_RESULT",
}


def generate_code_question(
    validated: ValidatedCodeTemplate,
    seed: int,
    *,
    execution_tool: PythonExecutionTool | None = None,
    timeout_seconds: float = 2.0,
    generation_timeout_seconds: float = GENERATION_TIMEOUT_SECONDS,
) -> CodeQuestionInstance:
    """Expand a validated template without model calls and check the exact input."""
    template = validated.template
    if not math.isfinite(timeout_seconds) or timeout_seconds <= 0:
        raise ValueError("execution timeout must be finite and positive")
    if not math.isfinite(generation_timeout_seconds) or generation_timeout_seconds <= 0:
        raise ValueError("generation timeout must be finite and positive")
    deadline = monotonic() + generation_timeout_seconds
    analysis = analyze_python_subset(template.code, template.entry_function)
    if not analysis.is_valid:
        raise TemplateValidationError(
            "; ".join(analysis.errors), code="UNSUPPORTED_CODE", field="code"
        )

    names = tuple(p.name for p in template.parameters)
    answer_recipe = SafeExpression(template.answer_expression, names)
    distractor_recipes = [
        SafeExpression(r.expression, names) for r in template.distractors
    ]

    inputs, answer, distractors, question_text = _first_usable_draft(
        template,
        answer_recipe,
        distractor_recipes,
        seed,
        execution_tool=(
            LocalPythonTool(deadline=deadline)
            if execution_tool is None
            else execution_tool
        ),
        timeout_seconds=timeout_seconds,
        deadline=deadline,
    )
    question = GeneratedQuestion(
        code=template.code,
        entry_function=template.entry_function,
        inputs=inputs,
        question=question_text,
        proposed_answer=answer,
        distractors=distractors,
        distractor_reasons=_distractor_reasons(template, inputs),
        answer_target=template.answer_target,
        question_type=template.question_type,
    )

    instance = CodeQuestionInstance(
        template_id=template.template_id,
        artifact_id=validated.artifact_id,
        seed=seed,
        parameters=inputs,
        question=question,
    )
    _remaining_seconds(deadline)
    return instance


def _first_usable_draft(
    template: CodeTemplateCandidate,
    answer_recipe: SafeExpression,
    distractor_recipes: list[SafeExpression],
    seed: int,
    *,
    execution_tool: PythonExecutionTool,
    timeout_seconds: float,
    deadline: float,
) -> tuple[dict[str, ParameterValue], Any, list[Any], str]:
    """Resample invalid inputs in seed order until a draft passes both checks."""
    last_rejection: TemplateValidationError | None = None
    seen_inputs: set[str] = set()
    for attempt in range(MAX_GENERATION_ATTEMPTS):
        _remaining_seconds(deadline)
        inputs = _seeded_inputs(template, seed, attempt)
        key = json.dumps(inputs, sort_keys=True)
        if key in seen_inputs:
            continue
        seen_inputs.add(key)
        try:
            answer, distractors, question_text = _accepted_values(
                inputs, answer_recipe, distractor_recipes, template
            )
            canonical = _execute_draft(
                template, inputs, execution_tool, timeout_seconds, deadline
            )
            _check_canonical_values(inputs, canonical, answer, distractors)
        except TemplateValidationError as exc:
            last_rejection = exc
            continue
        return inputs, canonical, distractors, question_text

    detail = f" Last rejection: {last_rejection}" if last_rejection else ""
    raise TemplateValidationError(
        f"Could not produce a checked draft within {MAX_GENERATION_ATTEMPTS} attempts."
        f"{detail}",
        code="GENERATION_ATTEMPTS_EXHAUSTED",
        inputs=last_rejection.inputs if last_rejection is not None else None,
    ) from last_rejection


def _remaining_seconds(deadline: float) -> float:
    remaining = deadline - monotonic()
    if remaining <= 0:
        raise GenerationWorkerUnavailable(
            "Python generation exceeded the verification deadline",
            code="GENERATION_TIMEOUT",
            field="code",
        )
    return remaining


def _execute_draft(
    template: CodeTemplateCandidate,
    inputs: dict[str, ParameterValue],
    execution_tool: PythonExecutionTool,
    timeout_seconds: float,
    deadline: float,
) -> Any:
    case_timeout = min(timeout_seconds, _remaining_seconds(deadline))
    try:
        results = execution_tool.execute_batch(
            template.code,
            template.entry_function,
            [inputs],
            timeout_seconds=case_timeout,
        )
    except TimeoutError as exc:
        raise GenerationWorkerUnavailable(
            "Python execution timed out while checking this draft",
            code="EXECUTION_TIMEOUT",
            field="code",
            context={"failing_inputs": inputs},
        ) from exc
    except (OSError, RuntimeError) as exc:
        raise GenerationWorkerUnavailable(
            "The Python execution worker failed while checking this draft",
            code="TOOL_FAILURE",
            field="code",
            context={"failing_inputs": inputs},
        ) from exc
    _remaining_seconds(deadline)
    if (
        not isinstance(results, list)
        or len(results) != 1
        or not isinstance(results[0], ExecutionResult)
        or type(results[0].ok) is not bool
    ):
        raise GenerationWorkerUnavailable(
            "The executor did not return one valid result",
            code="EXECUTOR_PROTOCOL_ERROR",
            field="code",
            context={"failing_inputs": inputs},
        )
    execution = results[0]
    if not execution.ok:
        failure_code = execution.error_code
        if not isinstance(failure_code, str) or not failure_code:
            failure_code = "EXECUTOR_PROTOCOL_ERROR"
        if failure_code in _INPUT_EXECUTION_ERRORS:
            raise TemplateValidationError(
                f"Python execution could not verify this draft ({failure_code})",
                code=failure_code,
                field="code",
                inputs=inputs,
            )
        raise GenerationWorkerUnavailable(
            "Python execution could not verify this draft",
            code=failure_code,
            field="code",
            context={"failing_inputs": inputs},
        )
    return _canonical_answer(execution, template, inputs)


def _canonical_answer(
    execution: ExecutionResult,
    template: CodeTemplateCandidate,
    inputs: dict[str, ParameterValue],
) -> Any:
    try:
        answer = execution_answer(execution, template.answer_target)
    except TemplateValidationError as exc:
        raise GenerationWorkerUnavailable(
            str(exc), code=exc.code, field=exc.field, context={"failing_inputs": inputs}
        ) from exc
    try:
        require_json_value(answer, "execution answer")
    except TemplateValidationError as exc:
        raise GenerationWorkerUnavailable(
            str(exc),
            code="INVALID_TOOL_OUTPUT",
            field="code",
            context={"failing_inputs": inputs},
        ) from exc
    return answer


def _check_canonical_values(
    inputs: dict[str, ParameterValue],
    canonical: Any,
    proposed: Any,
    distractors: list[Any],
) -> None:
    validate_supported_answer(inputs, canonical)
    if not same_python_answer(proposed, canonical):
        raise TemplateValidationError(
            "The answer recipe disagrees with execution for the seeded inputs",
            code="PROPOSED_ANSWER_MISMATCH",
            field="answer_expression",
            inputs=inputs,
        )
    _validate_distractors(inputs, canonical, distractors)


def _seeded_inputs(
    template: CodeTemplateCandidate,
    seed: int,
    attempt: int,
) -> dict[str, ParameterValue]:
    """Choose one reproducible value for every declared parameter."""
    return {
        p.name: copy.deepcopy(
            _seeded_choice(p.values, template.template_id, seed, f"{p.name}:{attempt}")
        )
        for p in template.parameters
    }


def _accepted_values(
    inputs: dict[str, ParameterValue],
    answer_recipe: SafeExpression,
    distractor_recipes: list[SafeExpression],
    template: CodeTemplateCandidate,
) -> tuple[Any, list[Any], str]:
    """Evaluate one draft and reject it when its recipes are unusable."""
    answer = answer_recipe.evaluate(inputs)
    validate_supported_answer(inputs, answer)
    distractors = [recipe.evaluate(inputs) for recipe in distractor_recipes]
    question_text = render_template(
        template.question_template, inputs, require_all=True
    )
    return answer, distractors, question_text


def _distractor_reasons(
    template: CodeTemplateCandidate,
    inputs: dict[str, ParameterValue],
) -> list[str]:
    return [
        render_template(recipe.reason_template, inputs)
        for recipe in template.distractors
    ]


def _seeded_choice[ValueT](
    values: list[ValueT], digest: str, seed: int, name: str
) -> ValueT:
    return values[seeded_index(digest, seed, name, len(values))]
