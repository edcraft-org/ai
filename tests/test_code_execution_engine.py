import pytest

from edcraft_validator.domains.code.code_schemas import TemplateValidationError
from edcraft_validator.domains.code.reference import (
    PythonExecutionEngine,
    PythonProgram,
)
from edcraft_validator.tools.python_execution import LocalPythonTool

PROGRAM = """\
def double(n):
    return n * 2

def total(n):
    result = 0
    for i in range(n):
        if i > 0:
            result += double(i)
    return result
"""


@pytest.mark.parametrize(
    ("target", "expected"),
    [
        ("return_value", 12),
        ("loop_iterations", 4),
        ("loop_executions", 1),
        ("branch_executions", 4),
        ("function_calls", 5),
    ],
)
def test_reference_reads_requested_target_from_the_bounded_tracer(target, expected):
    engine = PythonExecutionEngine(LocalPythonTool())

    reference = engine.compute(PythonProgram(PROGRAM, "total", target), {"n": 4})

    assert reference.answer == expected
    assert reference.steps["entry_function"] == "total"
    assert reference.steps["branch_executions"] >= 1


def test_reference_rejects_unsupported_source_before_calling_the_tracer():
    class UnreachableExecutor:
        def execute_batch(self, *args, **kwargs):
            pytest.fail("Unsupported source reached the tracer")

    engine = PythonExecutionEngine(UnreachableExecutor())
    program = PythonProgram("import random\n" + PROGRAM, "total", "return_value")

    with pytest.raises(TemplateValidationError) as caught:
        engine.compute(program, {"n": 4})

    assert caught.value.code == "UNSUPPORTED_CODE"
