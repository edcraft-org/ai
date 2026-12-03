import json
from pathlib import Path

import pytest

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.domain_modes import for_request, load_artifact
from edcraft_validator.domains.domain_registry import create_domain
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server


class StubProvider:
    provider = "stub"
    model = "trace-author"

    def __init__(self, proposal, tool):
        self.proposal = proposal
        self.tool = tool

    def generate(self, request):
        assert "Select one 2026" not in request.messages[0]["content"]
        return request.response_model.model_validate(
            {
                "proposal": self.proposal,
                "checks": [{"name": self.tool, "arguments": {}}],
            }
        )


def _author(
    prompt, proposal, *, tool="code_validate_answers_and_distractors", materials=None
):
    domain = create_domain("code")
    request = domain.request_model(
        prompt=prompt, difficulty="hard", num_distractors=2, materials=materials
    )
    app = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server()),
        max_correction_attempts=0,
    )
    result = app.author_template(
        request, domain=domain, provider=StubProvider(proposal, tool)
    )
    return domain, app, result


def _failure_messages(result):
    return [
        finding.message
        for attempt in result.attempts
        for execution in attempt.executions
        if execution.evidence is not None
        for finding in execution.evidence.findings
    ]


def test_h2_python_routes_to_model_authored_python():
    domain = create_domain("code")
    request = domain.request_model(
        prompt="H2 Computing question on nested Python loops.", difficulty="hard"
    )
    prompt = for_request(domain, request).generation_request(request)
    assert "question_template" in str(prompt.response_model.model_json_schema())
    assert "Select one 2026" not in prompt.messages[0]["content"]


def _strided_python(code):
    return {
        "code": code,
        "entry_function": "odd_sum",
        "question_template": "What does odd_sum({xs}) return?",
        "parameters": [
            {
                "name": "xs",
                "kind": "integer_list",
                "values": [[1, 2, 3, 4], [-4, 0, 5, 8]],
            },
        ],
        "answer_target": "return_value",
        "answer_expression": "sum(xs[1::2])",
        "distractors": [
            {"expression": "sum(xs[::2])", "reason_template": "Sum the even indices"},
            {"expression": "sum(xs)", "reason_template": "Ignore the stride"},
            {"expression": "sum(xs[1::2]) + 1", "reason_template": "Adds one extra"},
            {"expression": "sum(xs[1::2]) - 1", "reason_template": "Drops one"},
            {
                "expression": "sum(xs[1::2]) + 2",
                "reason_template": "Adds the step size",
            },
        ],
    }


def test_ordinary_python_preserves_a_required_strided_slice_and_checks_its_value():
    domain, app, result = _author(
        "Ask for the return value of a Python function using a strided slice.",
        _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"]),
        tool="code_verify_template_structure",
    )
    assert result.status == "checked", (result.reason, _failure_messages(result))
    assert "code_validate_answers_and_distractors" in result.fixed_plan
    for seed in range(5):
        question = app.generate_question(result.artifact, domain=domain, seed=seed)
        assert question.question.proposed_answer == sum(question.parameters["xs"][1::2])


def test_python_rejects_a_proposal_that_uses_a_strided_slice_only_in_a_dead_helper():
    _, _, result = _author(
        "Ask for the return value of a Python function using a strided slice.",
        _strided_python(
            [
                "def alternate(xs):",
                "    return sum(xs[1::2])",
                "def odd_sum(xs):",
                "    return xs[1] + xs[3]",
            ]
        ),
        tool="code_verify_template_structure",
    )
    assert result.artifact is None
    assert any("strided slice" in message for message in _failure_messages(result))


def test_h2_python_reports_unsupported_syntax_without_substituting_a_for_loop():
    _, _, result = _author(
        "Create an H2 Computing question on counting iterations of a while loop.",
        _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"]),
        tool="code_verify_template_structure",
    )
    assert result.artifact is None
    assert "does not support while loops" in result.reason


def test_h2_python_does_not_drop_nested_loops_from_the_requested_task():
    proposal = _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"])
    _, _, result = _author(
        "Create an H2 Computing question with nested Python loops. "
        "Ask for the return value.",
        proposal,
        tool="code_verify_template_structure",
    )
    assert result.artifact is None
    assert any("nested_loop" in message for message in _failure_messages(result))


def test_university_computing_can_decline_when_the_task_needs_another_checker():
    _, _, result = _author(
        "Create a university computing MCQ on interpreting an operating-system log.",
        {"unsupported": "This log format needs a dedicated parser and checker."},
        tool="code_verify_template_structure",
    )
    assert result.artifact is None
    assert "dedicated parser and checker" in result.reason


def test_ordinary_code_needs_three_reserves_in_addition_to_the_displayed_choices():
    proposal = _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"])
    proposal["distractors"] = proposal["distractors"][:2]
    _, _, result = _author(
        "Ask for the return value of a Python function using a strided slice.",
        proposal,
        tool="code_verify_template_structure",
    )
    assert result.artifact is None
    assert any(
        "plus three reserves" in message for message in _failure_messages(result)
    )


def test_selected_exam_requires_its_strided_slice_even_with_a_generic_prompt():
    materials = {
        "lecture": [
            {"document": "lecture.pdf", "pages": [12], "text": "Slicing lists."}
        ],
        "exam": {
            "document": "exam.pdf",
            "pages": [3],
            "text": "Trace sum(xs[1::2]). What does the function return?",
        },
    }
    proposal = _strided_python(["def odd_sum(xs):", "    return xs[1] + xs[3]"])
    _, _, result = _author(
        "Create a question about lists using the selected exam skill.",
        proposal,
        tool="code_verify_template_structure",
        materials=materials,
    )
    assert result.artifact is None
    assert any("strided slice" in message for message in _failure_messages(result))


def _lecture(*texts):
    return {
        "lecture": [
            {"document": "lecture.pdf", "pages": [page], "text": text}
            for page, text in enumerate(texts, 1)
        ]
    }


@pytest.mark.parametrize(
    "source",
    [
        "Relational joins combine rows and return a result set.",
        "In Python, for loops visit each member of a sequence.",
        "List indexing gives a single value at a position.",
    ],
)
def test_uploaded_python_needs_lecture_support_for_its_operation(source):
    _, _, result = _author(
        "Create a multiple-choice question on list slicing using the reviewed lecture.",
        _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"]),
        tool="code_verify_template_structure",
        materials=_lecture(source),
    )

    assert result.status == "needs_review"
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert result.artifact is None
    assert "reviewed lecture" in result.reason
    assert "slicing" in result.reason


def test_uploaded_python_can_use_one_supported_operation_from_mixed_lecture_sources():
    _, _, result = _author(
        "Create a multiple-choice question on list slicing using the reviewed lecture.",
        _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"]),
        tool="code_verify_template_structure",
        materials=_lecture(
            "In Python, for loops visit each member of a sequence.",
            "Slicing lists selects elements by a start, stop and step.",
        ),
    )

    assert result.status == "checked", (result.reason, _failure_messages(result))


def test_uploaded_python_can_take_stride_detail_from_a_related_exam():
    materials = _lecture("Slicing lists selects a subset of elements.")
    materials["exam"] = {
        "document": "exam.pdf",
        "pages": [3],
        "text": "Trace sum(xs[1::2]). What does the function return?",
    }
    _, _, result = _author(
        "Create a multiple-choice question on list slicing using the exam skill.",
        _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"]),
        tool="code_verify_template_structure",
        materials=materials,
    )

    assert result.status == "checked", (result.reason, _failure_messages(result))


def test_saved_queue_and_merge_questions_replay_the_recorded_previews():
    filename = Path(__file__).with_name("fixtures") / "saved-computing-traces.json"
    domain = create_domain("code")
    app = TemplateApplication()
    for record in json.loads(filename.read_text()):
        expected = record["question"]
        saved = load_artifact(domain, json.dumps(record["artifact"]))
        preview = app.generate_question(saved, domain=domain, seed=expected["seed"])
        assert preview.model_dump(mode="json") == expected


@pytest.mark.parametrize(
    "prompt",
    [
        "Trace these queue operations by hand without showing Python code.",
        "Without showing any code, ask students for the final queue.",
        "Trace a queue without showing code to students, using five operations.",
        "Write a code-free queue trace.",
        "Ask for the final state. No code.",
    ],
)
def test_explicit_hand_trace_without_code_explains_the_missing_checker(prompt):
    _, _, result = _author(
        prompt,
        _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"]),
    )
    assert result.artifact is None
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert "student-visible Python" in result.reason
