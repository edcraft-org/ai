from pathlib import Path

import pytest
from code_validation_helpers import validate_code

from edcraft_validator.domains.code.code_domain import CodeDomain
from edcraft_validator.domains.code.code_schemas import (
    CodeTemplateCandidate,
    ValidatedCodeTemplate,
)
from edcraft_validator.domains.code.reference import (
    PythonExecutionEngine,
    PythonProgram,
)
from edcraft_validator.domains.execution_engine import ComputeResult
from edcraft_validator.mcp.code_checks.answer_checks import check_reference_answers
from edcraft_validator.mcp.code_checks.validation_context import (
    CodeValidationContext,
)
from edcraft_validator.mcp.evidence import ToolEvidence
from edcraft_validator.tools.python_execution import ExecutionResult
from edcraft_validator.validation.validation_contracts import ValidationFailure


def candidate():
    return CodeTemplateCandidate.model_validate_json(
        Path("examples/templates/arithmetic_linear.json").read_text()
    )


class ArithmeticExecutor:
    def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
        return [
            ExecutionResult(ok=True, answer=x["a"] + x["b"] - x["c"]) for x in inputs
        ]


@pytest.mark.parametrize(
    "failure_code",
    [
        "EXECUTION_TIMEOUT",
        "TRACE_LIMIT_EXCEEDED",
        "RESOURCE_LIMIT_EXCEEDED",
        "TOOL_FAILURE",
        "INVALID_TOOL_OUTPUT",
    ],
)
def test_execution_failure_retains_domain_error(failure_code):
    class Executor:
        def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
            return [ExecutionResult(ok=False, error_code=failure_code) for _ in inputs]

    template = candidate()
    program = PythonProgram(
        template.code, template.entry_function, template.answer_target
    )
    cases = CodeValidationContext(template).inputs_cases
    with pytest.raises(ValidationFailure) as caught:
        PythonExecutionEngine(Executor()).compute_batch(program, cases)

    assert caught.value.code == failure_code
    assert caught.value.field == "code"
    assert caught.value.inputs


def test_execution_engine_uses_injected_tool_and_timeout():
    calls = []

    class Executor:
        def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
            calls.append((code, entry_function, inputs, timeout_seconds))
            return [ExecutionResult(ok=True, answer=0) for _ in inputs]

    context = CodeValidationContext(candidate())
    program = PythonProgram(
        context.template.code,
        context.template.entry_function,
        context.template.answer_target,
    )
    references = PythonExecutionEngine(Executor(), timeout_seconds=0.25).compute_batch(
        program, context.inputs_cases
    )

    assert calls == [
        (
            context.template.code,
            context.template.entry_function,
            context.inputs_cases,
            0.25,
        )
    ]
    assert references == [
        ComputeResult(answer=0, steps=None) for _ in context.inputs_cases
    ]


def test_reference_answer_validation_preserves_the_proposal():
    context = CodeValidationContext(candidate())
    original = context.template.model_copy(deep=True)
    context.proposed_answers = [999] * len(context.inputs_cases)
    references = [ComputeResult(answer=6, steps=None) for _ in context.inputs_cases]
    check_reference_answers(context, references)

    assert context.reference_answers == [6] * len(context.inputs_cases)
    assert context.template == original
    assert context.candidates == []


def test_finalization_preserves_checked_content_and_deterministic_questions():
    domain = CodeDomain()
    original = candidate()
    actual = validate_code(original, execution_tool=ArithmeticExecutor())

    assert actual.template == original
    assert actual.validation.checking_mode == "property_based"
    reloaded = ValidatedCodeTemplate.model_validate_json(actual.model_dump_json())
    assert domain.generate_question(actual, seed=42) == domain.generate_question(
        reloaded, seed=42
    )
    assert original.answer_expression is not None


@pytest.mark.parametrize("status", ["failed", "error"])
def test_finalization_rejects_unsuccessful_evidence(status):
    evidence = ToolEvidence(
        tool="code_validate_answers_and_distractors",
        version="1",
        status=status,
        findings=[{"code": "TEST_FAILURE", "message": "failed"}],
    )

    with pytest.raises(ValueError, match="All selected checks must pass"):
        CodeDomain().finalize_checked_template(
            candidate(), [evidence], advisory_checks=frozenset()
        )


def test_finalization_requires_canonical_answers():
    evidence = ToolEvidence(
        tool="code_verify_template_structure", version="1", status="passed"
    )

    with pytest.raises(ValueError, match="Missing passing required checks"):
        CodeDomain().finalize_checked_template(
            candidate(), [evidence], advisory_checks=frozenset()
        )
