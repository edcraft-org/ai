"""Local adapter for executing a batch with the Python tracing tool."""

from dataclasses import dataclass, replace
from time import monotonic
from typing import Any, Protocol

from edcraft_validator.tools.isolated_process import (
    DEFAULT_MEMORY_LIMIT_BYTES,
    CodedWorkerError,
    MemoryLimitUnavailable,
    cpu_limit_for_timeout,
    run_json_worker,
)

WORKER_MODULE = "edcraft_validator.tools.python_worker"


class PythonToolTimeout(TimeoutError):
    """The Python execution worker exceeded its wall-clock deadline."""


class PythonToolWorkerError(CodedWorkerError):
    """The Python execution worker failed before returning a usable result."""


class PythonToolMemoryError(RuntimeError):
    """The Python execution worker exceeded its memory limit."""


@dataclass
class ExecutionResult:
    ok: bool
    answer: Any | None = None
    trace_summary: dict[str, Any] | None = None
    error_code: str | None = None
    error_message: str | None = None


class PythonExecutionTool(Protocol):
    """Interface required by code-domain execution checks."""

    def execute_batch(
        self,
        code: str,
        entry_function: str,
        inputs: list[dict[str, Any]],
        *,
        timeout_seconds: float,
    ) -> list[ExecutionResult]: ...


class LocalPythonTool:
    """Run the packaged tracing worker in a local Python subprocess."""

    def __init__(self, *, deadline: float | None = None) -> None:
        """Accept an absolute monotonic deadline for a series of calls."""
        self._deadline = deadline

    def execute_batch(
        self,
        code: str,
        entry_function: str,
        inputs: list[dict[str, Any]],
        *,
        timeout_seconds: float,
    ) -> list[ExecutionResult]:
        if not inputs:
            return []

        host_timeout = timeout_seconds * len(inputs) + 1
        if self._deadline is not None:
            host_timeout = min(host_timeout, self._deadline - monotonic())
            if host_timeout <= 0:
                return [_timeout_result() for _ in inputs]

        response = self._invoke(
            {
                "code": code,
                "entry_function": entry_function,
                "cases": [{"inputs": value} for value in inputs],
                "timeout_seconds": timeout_seconds,
            },
            host_timeout=host_timeout,
        )
        if isinstance(response, ExecutionResult):
            return [replace(response) for _ in inputs]

        if response.get("ok") is False:
            failure = _to_result(response)
            return [replace(failure) for _ in inputs]

        results = response.get("results")
        if response.get("ok") is not True or not isinstance(results, list):
            failure = _invalid_output("Python tool returned an invalid result batch")
            return [replace(failure) for _ in inputs]
        if len(results) != len(inputs):
            failure = _invalid_output("Python tool returned the wrong result count")
            return [replace(failure) for _ in inputs]

        return [_to_result(result) for result in results]

    @staticmethod
    def _invoke(
        payload: dict[str, Any], *, host_timeout: float
    ) -> dict[str, Any] | ExecutionResult:
        try:
            response = run_json_worker(
                payload,
                module=WORKER_MODULE,
                timeout_seconds=host_timeout,
                timeout_error=PythonToolTimeout,
                worker_error=PythonToolWorkerError,
                memory_error=PythonToolMemoryError,
                description="Python tool",
                worker_description="Python tool worker",
                cpu_seconds=cpu_limit_for_timeout(host_timeout),
                memory_bytes=DEFAULT_MEMORY_LIMIT_BYTES,
            )
        except TimeoutError:
            return _timeout_result()
        except RuntimeError as exc:
            return _worker_failure(exc)

        return response


def _timeout_result() -> ExecutionResult:
    return ExecutionResult(
        ok=False,
        error_code="EXECUTION_TIMEOUT",
        error_message="Python tool exceeded its execution timeout",
    )


def _worker_failure(exc: RuntimeError) -> ExecutionResult:
    """Map a runner failure onto the historical execution error codes.

    The error message can contain up to ``MAX_STDERR_CHARS`` of the untrusted
    program's stderr, so classification uses only the exception type and the
    runner's ``failure_kind`` marker.
    """
    if isinstance(exc, PythonToolMemoryError):
        return ExecutionResult(
            ok=False,
            error_code="RESOURCE_LIMIT_EXCEEDED",
            error_message="Python tool was stopped by an operating-system limit",
        )
    if isinstance(exc, MemoryLimitUnavailable):
        # The runner builds this as a subclass of the caller's worker error. It
        # is a policy gap rather than a limit violation, so it stays a failure.
        return _tool_failure(exc)

    if isinstance(exc, CodedWorkerError):
        if exc.failure_kind == "signal":
            return ExecutionResult(
                ok=False,
                error_code="RESOURCE_LIMIT_EXCEEDED",
                error_message="Python tool was stopped by an operating-system limit",
            )
        if exc.failure_kind == "invalid_output":
            return ExecutionResult(
                ok=False,
                error_code="INVALID_TOOL_OUTPUT",
                error_message="Python tool returned invalid JSON",
            )

    return _tool_failure(exc)


def _tool_failure(exc: RuntimeError) -> ExecutionResult:
    return ExecutionResult(
        ok=False,
        error_code="TOOL_FAILURE",
        error_message=str(exc) or "Python tool failed",
    )


def _invalid_output(message: str) -> ExecutionResult:
    return ExecutionResult(
        ok=False,
        error_code="INVALID_TOOL_OUTPUT",
        error_message=message,
    )


def _to_result(result: object) -> ExecutionResult:
    if not isinstance(result, dict) or type(result.get("ok")) is not bool:
        return _invalid_output("Python tool returned an invalid case result")

    if result["ok"]:
        summary = result.get("trace_summary")
        if "answer" not in result or not isinstance(summary, dict):
            return _invalid_output("Python tool returned an incomplete case result")
        answer = result["answer"]
        if summary.get("return_type") == "tuple":
            # JSON transports tuples as arrays. Keep the return target distinct
            # from a Python list while preserving the other trace targets.
            if not isinstance(answer, list):
                return _invalid_output("Python tuple was not encoded as an array")
            answer = tuple(answer)
        return ExecutionResult(ok=True, answer=answer, trace_summary=summary)

    code, message = result.get("error_code"), result.get("error_message")
    if not isinstance(code, str) or not code or not isinstance(message, str):
        return _invalid_output("Python tool returned an invalid case error")
    return ExecutionResult(ok=False, error_code=code, error_message=message)
