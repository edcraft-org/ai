import asyncio
import threading
from functools import partial
from pathlib import Path
from textwrap import indent

import pytest
from fastmcp import Client, FastMCP
from fastmcp.exceptions import ToolError

from edcraft_validator.domains import domain_registry
from edcraft_validator.domains.code.code_domain import CodeDomain
from edcraft_validator.domains.code.code_schemas import CodeTemplateCandidate
from edcraft_validator.domains.code.code_types import MAX_DISTRACTORS, MIN_DISTRACTORS
from edcraft_validator.domains.domain_registry import available_domains, create_domain
from edcraft_validator.llm.judge_configuration import (
    configured_judge_provider,
    load_judge_settings,
)
from edcraft_validator.llm.judging import DEFAULT_JUDGE_TIMEOUT_SECONDS
from edcraft_validator.mcp import code_tools
from edcraft_validator.mcp.code_tools import CODE_TOOL_VERSION
from edcraft_validator.mcp.server import create_validation_server
from edcraft_validator.mcp.tool_dependencies import ToolDependencies
from edcraft_validator.tools.python_execution import ExecutionResult, LocalPythonTool
from edcraft_validator.validation.property_checks import (
    PropertyCheckRun,
    PropertyCheckSettings,
)


def candidate() -> CodeTemplateCandidate:
    return CodeTemplateCandidate.model_validate_json(
        Path("examples/templates/arithmetic_linear.json").read_text()
    )


class ArithmeticExecutor:
    def __init__(self) -> None:
        self.calls = 0

    def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
        self.calls += 1
        return [
            ExecutionResult(ok=True, answer=item["a"] + item["b"] - item["c"])
            for item in inputs
        ]


def nested_loop_template() -> CodeTemplateCandidate:
    return CodeTemplateCandidate.model_validate(
        {
            "template_id": "loops.nested",
            "difficulty": "medium",
            "code": (
                "def nested(n, k):\n"
                "    total = 0\n"
                "    for i in range(n):\n"
                "        for j in range(k):\n"
                "            total += i + j\n"
                "    return total"
            ),
            "entry_function": "nested",
            "parameters": [
                {"name": "n", "kind": "integer", "values": [5, 100]},
                {"name": "k", "kind": "integer", "values": [4, 40]},
            ],
            "question_template": (
                "How many loop iterations does nested({n}, {k}) perform?"
            ),
            "answer_target": "loop_iterations",
            "answer_expression": "n * k + n",
            "distractors": [
                {
                    "expression": "n * k",
                    "reason_template": "Omits the outer loop.",
                },
                {
                    "expression": "n * k + k",
                    "reason_template": "Counts the wrong outer bound.",
                },
                {
                    "expression": "n * k + 1",
                    "reason_template": "Counts one extra iteration.",
                },
            ],
            "question_type": "mcq",
        }
    )


async def call_tool(server, name: str, arguments: dict) -> dict:
    async with Client(server) as client:
        result = await client.call_tool(name, arguments)
    assert not result.is_error
    assert result.structured_content is not None
    return result.structured_content


async def test_catalogue_exposes_authoritative_names_descriptions_and_schemas():
    async with Client(create_validation_server()) as client:
        tools = await client.list_tools()

    assert [tool.name for tool in tools] == [
        "h2_verify_syllabus_family",
        "code_verify_authored_h2_trace",
        "code_verify_template_structure",
        "code_validate_answers_and_distractors",
        "code_require_features",
        "math_verify_item_spec",
        "math_validate_options",
        "math_verify_answer_form",
        "math_verify_text_fidelity",
        "physics_verify_item",
        "physics_validate_options",
        "physics_verify_text",
        "physics_verify_text_fidelity",
        "physics_verify_authored_task",
        "biology_verify_cross",
        "biology_validate_options",
        "biology_verify_text_fidelity",
        "chemistry_verify_balance",
        "chemistry_verify_content",
        "chemistry_verify_options",
        "chemistry_verify_authored_task",
        "assess_relevance",
        "assess_template_relevance",
        "assess_template_difficulty",
    ]

    assert tools[0].model_dump(by_alias=True)["_meta"]["fastmcp"]["tags"] == [
        "domain:h2-syllabus"
    ]
    for tool in (tool for tool in tools if tool.name.startswith("code_")):
        assert tool.description
        scope = (
            "domain:code-h2-trace"
            if tool.name == "code_verify_authored_h2_trace"
            else "domain:code"
        )
        assert tool.model_dump(by_alias=True)["_meta"]["fastmcp"]["tags"] == [scope]
        assert tool.input_schema["additionalProperties"] is False
        assert tool.output_schema["properties"]["status"]["enum"] == [
            "passed",
            "failed",
            "error",
        ]
        assert "assurance" not in tool.output_schema["properties"]
        assert tool.output_schema["properties"]["version"]["minLength"] == 1

    advisory = next(tool for tool in tools if tool.name == "assess_template_difficulty")
    assert {
        "capability:difficulty",
        "policy:advisory",
        "stage:after-validation",
    } <= set(advisory.model_dump(by_alias=True)["_meta"]["fastmcp"]["tags"])
    assert advisory.annotations.open_world_hint is True
    assert advisory.annotations.idempotent_hint is False
    assert advisory.output_schema["properties"]["status"]["enum"] == [
        "passed",
        "failed",
        "error",
    ]

    executable = next(
        tool for tool in tools if tool.name == "code_validate_answers_and_distractors"
    )
    assert "supported Python subset" in executable.description
    assert "sampling-budget limits" in executable.description
    assert "explicit error evidence" in (executable.description)


async def test_structure_and_feature_tools_are_independently_callable():
    template = candidate()
    server = create_validation_server(code_execution_tool=ArithmeticExecutor())

    structure = await call_tool(
        server,
        "code_verify_template_structure",
        {"candidate": template.model_dump(mode="json")},
    )
    features = await call_tool(
        server,
        "code_require_features",
        {
            "candidate": template.model_dump(mode="json"),
            "required": ["arithmetic"],
        },
    )

    assert structure["status"] == "passed"
    assert "assurance" not in structure
    assert structure["version"] == CODE_TOOL_VERSION
    assert structure["details"]["cases"] == 5
    assert features["status"] == "passed"
    assert features["details"] == {
        "required": ["arithmetic"],
        "observed": ["arithmetic"],
    }


async def test_missing_required_feature_is_a_validation_failure():
    result = await call_tool(
        create_validation_server(),
        "code_require_features",
        {
            "candidate": candidate().model_dump(mode="json"),
            "required": ["loop"],
        },
    )

    assert result["status"] == "failed"
    assert result["findings"][0]["code"] == "REQUIRED_FEATURE_MISSING"
    assert result["details"]["missing"] == ["loop"]


@pytest.mark.parametrize(
    "placement, expected_status",
    [
        ("uncalled_global", "failed"),
        ("uncalled_local", "failed"),
        ("called_only_by_uncalled_local", "failed"),
        ("called_global", "passed"),
    ],
)
async def test_required_nested_features_must_be_in_reachable_functions(
    placement, expected_status
):
    helper = (
        "def helper(n):\n"
        "    for i in range(n):\n"
        "        for j in range(n):\n"
        "            pass\n"
        "    if n:\n"
        "        if n > 1:\n"
        "            return 1\n"
        "    return 0\n"
    )
    programs = {
        "uncalled_global": (
            "def calculate(a, b, c):\n    return a + b - c\n\n" + helper
        ),
        "uncalled_local": (
            "def calculate(a, b, c):\n"
            + indent(helper, "    ")
            + "    return a + b - c\n"
        ),
        "called_only_by_uncalled_local": (
            "def calculate(a, b, c):\n"
            "    def unused():\n"
            "        return helper(a)\n"
            "    return a + b - c\n\n" + helper
        ),
        "called_global": (
            "def calculate(a, b, c):\n    return a + b - c + helper(a)\n\n" + helper
        ),
    }
    template = candidate().model_copy(update={"code": programs[placement]})

    result = await call_tool(
        create_validation_server(),
        "code_require_features",
        {
            "candidate": template.model_dump(mode="json"),
            "required": ["nested_loop", "nested_conditional"],
        },
    )

    assert result["status"] == expected_status
    if expected_status == "failed":
        assert result["findings"][0]["code"] == "REQUIRED_FEATURE_MISSING"
        assert result["details"]["missing"] == ["nested_conditional", "nested_loop"]
        assert result["details"]["observed"] == ["arithmetic"]
    else:
        assert {"loop", "nested_loop", "conditional", "nested_conditional"} <= set(
            result["details"]["observed"]
        )


@pytest.mark.parametrize(
    "tool_name, arguments",
    [
        ("code_verify_template_structure", {}),
        ("code_require_features", {"required": ["arithmetic"]}),
        ("code_validate_answers_and_distractors", {"required_distractors": 3}),
    ],
)
async def test_mcp_deadline_returns_error_without_waiting_for_synchronous_work(
    monkeypatch, tool_name, arguments
):
    started = threading.Event()
    release = threading.Event()
    finished = threading.Event()

    def blocked_operation(*args, **kwargs):
        started.set()
        try:
            release.wait(timeout=10)
            return {}
        finally:
            finished.set()

    # Isolate the MCP deadline from sampling's own budget, which can expire
    # during Hypothesis setup before an executor is ever called.
    monkeypatch.setattr(code_tools, tool_name.removeprefix("code_"), blocked_operation)
    monkeypatch.setattr(code_tools, "STATIC_TOOL_TIMEOUT_SECONDS", 0.1)

    server = create_validation_server(
        code_execution_tool=ArithmeticExecutor(),
        code_execution_timeout_seconds=0.001,
        template_property_settings=PropertyCheckSettings(timeout_seconds=0.1),
    )
    try:
        result = await asyncio.wait_for(
            call_tool(
                server,
                tool_name,
                {"candidate": candidate().model_dump(mode="json"), **arguments},
            ),
            timeout=5,
        )
        assert started.is_set()
        assert not finished.is_set()
        assert result["status"] == "error"
        assert result["findings"][0]["code"] == "CHECK_TIMEOUT"
        assert result["details"] == {}
    finally:
        # Python cannot kill threads. Release the fake work even if the test fails.
        release.set()
        if started.is_set():
            assert await asyncio.to_thread(finished.wait, 2)


async def test_semantic_budget_can_expire_before_executor_starts(monkeypatch):
    original_check = PropertyCheckRun.check

    def check_after_slow_setup(self, *args, **kwargs):
        # Simulate setup consuming the budget without depending on runner speed.
        self.started -= self.config.timeout_seconds
        return original_check(self, *args, **kwargs)

    monkeypatch.setattr(PropertyCheckRun, "check", check_after_slow_setup)
    executor = ArithmeticExecutor()
    result = await call_tool(
        create_validation_server(code_execution_tool=executor),
        "code_validate_answers_and_distractors",
        {"candidate": candidate().model_dump(mode="json"), "required_distractors": 3},
    )

    assert result["status"] == "error"
    assert result["findings"][0]["code"] == "PROPERTY_CHECK_BUDGET_EXCEEDED"
    assert result["details"]["execution_calls"] == executor.calls == 0
    assert result["details"]["examples_checked"] == 0


async def test_semantic_tool_executes_once_and_returns_canonical_results():
    executor = ArithmeticExecutor()
    template = candidate()
    original = template.model_copy(deep=True)

    result = await call_tool(
        create_validation_server(code_execution_tool=executor),
        "code_validate_answers_and_distractors",
        {
            "candidate": template.model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    assert result["status"] == "passed"
    assert executor.calls == result["details"]["execution_calls"]
    assert template == original
    assert result["details"]["checking_mode"] == "property_based"
    assert result["details"]["examples_checked"] > 0
    assert len(result["details"]["selected_distractors"]) == 3


async def test_wrong_proposed_answer_fails_before_distractor_validation():
    executor = ArithmeticExecutor()
    template = candidate().model_copy(update={"answer_expression": "a + b + c"})

    result = await call_tool(
        create_validation_server(code_execution_tool=executor),
        "code_validate_answers_and_distractors",
        {
            "candidate": template.model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    assert result["status"] == "failed"
    assert result["findings"][0]["code"] == "PROPOSED_ANSWER_MISMATCH"
    assert result["details"]["failing_inputs"]
    assert result["details"]["proposed"] != result["details"]["actual"]
    assert executor.calls == result["details"]["execution_calls"]


async def test_insufficient_model_distractors_fails_without_fallbacks():
    executor = ArithmeticExecutor()
    template = candidate()
    invalid = template.distractors[0].model_copy(
        update={"expression": template.answer_expression}
    )
    template = template.model_copy(
        update={"distractors": [invalid, *template.distractors[1:]]}, deep=True
    )

    result = await call_tool(
        create_validation_server(code_execution_tool=executor),
        "code_validate_answers_and_distractors",
        {
            "candidate": template.model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    assert result["status"] == "failed"
    assert result["findings"][0]["code"] == "DISTRACTOR_SELECTION_FAILED"
    assert executor.calls == result["details"]["execution_calls"]


@pytest.mark.parametrize(
    "error_code",
    [
        "CHECK_TIMEOUT",
        "EXECUTOR_PROTOCOL_ERROR",
        "TOOL_FAILURE",
        "INVALID_TOOL_OUTPUT",
    ],
)
async def test_execution_infrastructure_failures_return_error_evidence(error_code):
    class FailingExecutor:
        def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
            return [ExecutionResult(ok=False, error_code=error_code) for _ in inputs]

    result = await call_tool(
        create_validation_server(code_execution_tool=FailingExecutor()),
        "code_validate_answers_and_distractors",
        {
            "candidate": candidate().model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    assert result["status"] == "error"
    assert result["findings"][0]["code"] == error_code


@pytest.mark.parametrize(
    "error_code, summary",
    [
        ("EXECUTION_TIMEOUT", "took longer than the time limit"),
        ("RESOURCE_LIMIT_EXCEEDED", "used too much memory"),
        ("TRACE_LIMIT_EXCEEDED", "ran too long"),
    ],
)
async def test_template_execution_limits_fail_with_actionable_evidence(
    error_code, summary
):
    class LimitExecutor:
        def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
            return [
                ExecutionResult(
                    ok=False,
                    error_code=error_code,
                    error_message="Execution exceeded the limit",
                )
                for _ in inputs
            ]

    result = await call_tool(
        create_validation_server(code_execution_tool=LimitExecutor()),
        "code_validate_answers_and_distractors",
        {
            "candidate": candidate().model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    finding = result["findings"][0]
    assert result["status"] == "failed"
    assert finding["code"] == error_code
    assert finding["message"].startswith(f"The program {summary} for inputs ")
    assert finding["message"].endswith(
        "Reduce the largest parameter values or simplify the loops so every input "
        "stays well within the limit."
    )
    assert result["details"]["failing_inputs"]


async def test_trace_limit_for_largest_declared_inputs_fails_actionably():
    result = await call_tool(
        create_validation_server(
            code_execution_tool=LocalPythonTool(),
            code_execution_timeout_seconds=5.0,
        ),
        "code_validate_answers_and_distractors",
        {
            "candidate": nested_loop_template().model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    finding = result["findings"][0]
    assert result["status"] == "failed"
    assert finding["code"] == "TRACE_LIMIT_EXCEEDED"
    assert finding["message"] == (
        "The program ran too long for inputs n=100, k=40: Execution exceeded the "
        "100000 trace-event limit. Reduce the largest parameter values or simplify "
        "the loops so every input stays well within the limit."
    )
    assert result["details"]["failing_inputs"] == {"n": 100, "k": 40}


async def test_execution_timeout_for_declared_inputs_fails_actionably():
    result = await call_tool(
        create_validation_server(
            code_execution_tool=LocalPythonTool(),
            code_execution_timeout_seconds=0.001,
        ),
        "code_validate_answers_and_distractors",
        {
            "candidate": nested_loop_template().model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    finding = result["findings"][0]
    assert result["status"] == "failed"
    assert finding["code"] == "EXECUTION_TIMEOUT"
    assert finding["message"].startswith(
        "The program took longer than the time limit for inputs "
    )
    assert (
        "Reduce the largest parameter values or simplify the loops"
        in (finding["message"])
    )
    assert result["details"]["failing_inputs"]


async def test_candidate_runtime_failure_is_a_validation_failure():
    class RuntimeFailureExecutor:
        def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
            return [
                ExecutionResult(
                    ok=False,
                    error_code="EXECUTION_FAILED",
                    error_message="ZeroDivisionError: division by zero",
                )
                for _ in inputs
            ]

    result = await call_tool(
        create_validation_server(code_execution_tool=RuntimeFailureExecutor()),
        "code_validate_answers_and_distractors",
        {
            "candidate": candidate().model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    assert result["status"] == "failed"
    assert result["findings"][0]["code"] == "EXECUTION_FAILED"


async def test_unexpected_execution_failure_is_masked_as_error_evidence():
    class BrokenExecutor:
        def execute_batch(self, code, entry_function, inputs, *, timeout_seconds):
            raise RuntimeError("secret internal detail")

    result = await call_tool(
        create_validation_server(code_execution_tool=BrokenExecutor()),
        "code_validate_answers_and_distractors",
        {
            "candidate": candidate().model_dump(mode="json"),
            "required_distractors": 3,
        },
    )

    assert result["status"] == "error"
    assert result["findings"] == [
        {
            "code": "TOOL_EXECUTION_ERROR",
            "message": "Validation tool failed with RuntimeError",
            "field": None,
        }
    ]


async def test_invalid_arguments_and_unknown_tools_are_protocol_errors():
    async with Client(create_validation_server()) as client:
        with pytest.raises(ToolError, match="less_than_equal"):
            await client.call_tool(
                "code_validate_answers_and_distractors",
                {
                    "candidate": candidate().model_dump(mode="json"),
                    "required_distractors": MAX_DISTRACTORS + 1,
                },
            )
        with pytest.raises(ToolError, match="greater_than_equal"):
            await client.call_tool(
                "code_validate_answers_and_distractors",
                {
                    "candidate": candidate().model_dump(mode="json"),
                    "required_distractors": MIN_DISTRACTORS - 1,
                },
            )
        with pytest.raises(ToolError, match="Unknown tool"):
            await client.call_tool("code_tool_that_is_not_available", {})


@pytest.fixture
def tool_dependencies() -> ToolDependencies:
    settings = load_judge_settings()
    return ToolDependencies(
        execution_tool=ArithmeticExecutor(),
        code_execution_timeout_seconds=2.0,
        property_settings=None,
        difficulty_provider_factory=partial(configured_judge_provider, settings),
        difficulty_judge_timeout_seconds=DEFAULT_JUDGE_TIMEOUT_SECONDS,
        judge_settings=settings,
        fidelity_provider_factory=partial(configured_judge_provider, settings),
        fidelity_timeout_seconds=60.0,
    )


@pytest.mark.parametrize("domain_name", available_domains())
async def test_every_registered_domain_registers_at_least_one_tool(
    domain_name, tool_dependencies
) -> None:
    server = FastMCP(name=f"{domain_name} tools")

    create_domain(domain_name).register_tools(server, tool_dependencies)

    assert await server.list_tools()


async def test_registered_domain_tools_appear_in_the_validation_server() -> None:
    class StubDomain(CodeDomain):
        name = "stub"
        capabilities = frozenset()

        def register_tools(self, server: FastMCP, dependencies) -> None:
            @server.tool(name="stub_check", description="Stub domain check.")
            def stub_check() -> str:
                return "passed"

    domain_registry.register_domain("stub", StubDomain)
    try:
        async with Client(create_validation_server()) as client:
            tools = await client.list_tools()
    finally:
        domain_registry.unregister_domain("stub")

    assert "stub_check" in [tool.name for tool in tools]
