"""Derive Python reference answers through the bounded tracing tool."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from functools import partial
from typing import Any, Literal

from edcraft_validator.domains.code.code_schemas import TemplateValidationError
from edcraft_validator.domains.code.code_types import AnswerTarget, ParameterValue
from edcraft_validator.domains.execution_engine import (
    ComputeResult,
    ExecutionEngine,
    Operation,
)
from edcraft_validator.tools.python_analysis import analyze_python_subset
from edcraft_validator.tools.python_execution import (
    ExecutionResult,
    PythonExecutionTool,
)

type PythonGivens = dict[str, ParameterValue]
type PythonTraceSummary = dict[str, Any] | None
type PythonReferenceResult = ComputeResult[Any, PythonTraceSummary]
type PythonValueKind = Literal["trace", "value", "count"]
type PythonOperation = Operation[PythonValueKind, Callable[[ExecutionResult], Any]]

_LIMIT_FAILURES = {
    "EXECUTION_TIMEOUT": "took longer than the time limit",
    "RESOURCE_LIMIT_EXCEEDED": "used too much memory",
    "TRACE_LIMIT_EXCEEDED": "ran too long",
}
_LIMIT_GUIDANCE = (
    "Reduce the largest parameter values or simplify the loops so every input "
    "stays well within the limit."
)


def _read_count(execution: ExecutionResult, target: AnswerTarget) -> int:
    """Require the counter every successful trace reports, including zero."""
    summary = execution.trace_summary
    count = summary.get(target) if isinstance(summary, dict) else None
    if type(count) is not int or count < 0:
        raise _unavailable_target(target)
    return count


def _unavailable_target(target: AnswerTarget) -> TemplateValidationError:
    return TemplateValidationError(
        f"execution did not provide a valid count for answer target {target!r}",
        code="ANSWER_TARGET_UNAVAILABLE",
        field="answer_target",
    )


_COUNT_TARGETS: tuple[AnswerTarget, ...] = (
    "loop_iterations",
    "loop_executions",
    "branch_executions",
    "function_calls",
)
PYTHON_OPERATIONS: Mapping[AnswerTarget, PythonOperation] = {
    "return_value": Operation(
        inputs=("trace",), output="value", execute=lambda trace: trace.answer
    ),
    **{
        target: Operation(
            inputs=("trace",),
            output="count",
            execute=partial(_read_count, target=target),
        )
        for target in _COUNT_TARGETS
    },
}


@dataclass(frozen=True)
class PythonProgram:
    code: str
    entry_function: str
    answer_target: AnswerTarget


def require_supported_program(code: str, entry_function: str) -> None:
    analysis = analyze_python_subset(code, entry_function)
    if not analysis.is_valid:
        raise TemplateValidationError(
            "; ".join(analysis.errors), code="UNSUPPORTED_CODE", field="code"
        )


class PythonTraceFailure(TemplateValidationError):
    """Retain the worker's code so seeded generation can classify retries."""

    def __init__(self, inputs: PythonGivens, execution: ExecutionResult) -> None:
        code = execution.error_code
        self.worker_code = code if isinstance(code, str) and code else None
        super().__init__(
            _failure_message(inputs, self.worker_code, execution.error_message),
            code=self.worker_code or "EXECUTION_FAILED",
            field="code",
            inputs=inputs,
        )


@dataclass(frozen=True)
class PythonExecutionEngine(
    ExecutionEngine[PythonProgram, PythonGivens, Any, PythonTraceSummary]
):
    """Trace the learner-visible program and read its requested observation."""

    execution_tool: PythonExecutionTool
    timeout_seconds: float = 2.0

    def compute(
        self, problem: PythonProgram, givens: PythonGivens
    ) -> PythonReferenceResult:
        return self.compute_batch(problem, [givens])[0]

    def compute_batch(
        self, problem: PythonProgram, givens: list[PythonGivens]
    ) -> list[PythonReferenceResult]:
        require_supported_program(problem.code, problem.entry_function)
        executions = self.execution_tool.execute_batch(
            problem.code,
            problem.entry_function,
            givens,
            timeout_seconds=self.timeout_seconds,
        )
        if not isinstance(executions, list) or len(executions) != len(givens):
            raise TemplateValidationError(
                "executor returned the wrong number of batch results",
                code="EXECUTOR_PROTOCOL_ERROR",
                field="code",
            )

        for inputs, execution in zip(givens, executions, strict=True):
            if (
                not isinstance(execution, ExecutionResult)
                or type(execution.ok) is not bool
            ):
                raise TemplateValidationError(
                    "executor returned an invalid case result",
                    code="EXECUTOR_PROTOCOL_ERROR",
                    field="code",
                )
            if not execution.ok:
                raise PythonTraceFailure(inputs, execution)

        operation = PYTHON_OPERATIONS.get(problem.answer_target)
        if operation is None:
            raise _unavailable_target(problem.answer_target)
        return [
            ComputeResult(
                answer=operation.execute(execution), steps=execution.trace_summary
            )
            for execution in executions
        ]


def _failure_message(
    inputs: PythonGivens, code: str | None, message: str | None
) -> str:
    detail = message or code or "unknown"
    summary = _LIMIT_FAILURES.get(code or "")
    if summary is None:
        return f"template execution failed for inputs {inputs}: {detail}"

    formatted = ", ".join(f"{name}={value}" for name, value in inputs.items())
    return f"The program {summary} for inputs {formatted}: {detail}. {_LIMIT_GUIDANCE}"
