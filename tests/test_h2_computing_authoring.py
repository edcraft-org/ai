import pytest

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.domain_modes import for_request, load_artifact
from edcraft_validator.domains.domain_registry import create_domain
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server

QUEUE_REQUEST = (
    "Create an H2 Computing circular queue question. After the front pointer wraps "
    "around an array, ask for the final front index. Show the capacity, initial "
    "state and operations."
)
MERGE_REQUEST = (
    "Create an H2 Computing stable merge question. Supply two sorted runs with tagged "
    "records and a tied key in both runs. Ask for the complete merged order of the "
    "tags. State the tie rule."
)


def _choices(expressions):
    return [{"expression": expr, "reason": reason} for expr, reason in expressions]


def _merge():
    return {
        "kind": "merge",
        "target": "tag_order",
        "parameters": [{"name": "p", "kind": "integer", "values": [-1, 0, 1, 2]}],
        "left": [{"key": "p", "tag": "L"}, {"key": "p + 1", "tag": "M"}],
        "right": [{"key": "p", "tag": "R"}, {"key": "p + 2", "tag": "S"}],
        "checkpoint": 0,
        "write_count": 1,
        "proposed_answer": "['L', 'R', 'M', 'S']",
        "distractors": _choices(
            [
                (
                    "[answer[1], answer[0]] + answer[2:]",
                    "Prefer the right run on a tie",
                ),
                (
                    "[answer[0], answer[2], answer[1], answer[3]]",
                    "Drain the left run first",
                ),
                ("answer[::-1]", "Merge in descending order"),
                ("answer[:-1]", "Omit the final write"),
                ("answer[1:]", "Omit the first write"),
            ]
        ),
    }


def _queue(target="front_index"):
    return {
        "kind": "queue",
        "target": target,
        "parameters": [{"name": "p", "kind": "integer", "values": [-1, 0, 1, 2]}],
        "initial": {"array": "[9, 8, 7, p]", "front": 3, "size": 1},
        "program": [
            {"operation": "dequeue", "save_as": "x"},
            {"operation": "enqueue", "value": "p + 5"},
            {"operation": "enqueue", "value": "x"},
            {"operation": "dequeue", "save_as": None},
            {"operation": "enqueue", "value": "p + 3"},
        ],
        "proposed_answer": "1",
        "distractors": _choices(
            [
                ("0", "Skip advancing the front on the second dequeue"),
                ("2", "Advance front when writing the last item"),
                ("3", "Leave front at the initial index"),
                ("answer", "Read the correct front"),
                ("0", "Confuse front with first index"),
            ]
        ),
    }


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


def _author(prompt, proposal, *, tool="code_verify_authored_h2_trace", materials=None):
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


def test_model_authored_merge_derives_answer_and_replays_parameterised_runs():
    domain, app, result = _author(MERGE_REQUEST, _merge())
    assert result.status == "checked", (
        result.reason,
        _failure_messages(result),
        result.failure,
    )
    assert result.artifact.validation.checking_mode == "property_based"
    assert result.artifact.validation.examples_checked == 4
    saved = load_artifact(domain, result.artifact.model_dump_json())
    questions = [
        app.generate_question(saved, domain=domain, seed=seed) for seed in range(15)
    ]
    assert questions[0] == app.generate_question(saved, domain=domain, seed=0)
    assert len({q.question for q in questions}) == 4
    for question in questions:
        assert "Left run" in question.question and "Right run" in question.question
        assert "preserving original order among equal keys" in question.question
        assert question.answer == "L, R, M, S"
        assert len(set(question.choices)) == 3


def test_merge_rejects_wrong_answer_at_zero_boundary():
    proposal = _merge()
    proposal["proposed_answer"] = (
        "['R', 'L', 'M', 'S'] if p == 0 else ['L', 'R', 'M', 'S']"
    )
    _, _, result = _author(MERGE_REQUEST, proposal)
    assert result.status != "checked"
    assert any("'p': 0" in message for message in _failure_messages(result))


def test_trace_rejects_collision_covered_by_one_declared_boundary():
    proposal = _merge()
    proposal["distractors"] = _choices(
        [
            ("answer if p == 0 else answer[::-1]", "Reverse the result outside zero"),
            *[("answer[:-1]", "Omit the final write")] * 4,
        ]
    )
    _, _, result = _author(MERGE_REQUEST, proposal)
    assert result.status != "checked"
    assert any("No fixed set" in message for message in _failure_messages(result))


def test_queue_preserves_front_wrap_and_the_exact_index_target():
    domain, app, result = _author(QUEUE_REQUEST, _queue())
    assert result.status == "checked", (result.reason, _failure_messages(result))
    question = app.generate_question(result.artifact, domain=domain, seed=0)
    assert question.answer == "1"
    assert "capacity 4" in question.question
    assert "initial front index is 3" in question.question
    assert "What is the final front index" in question.question


def test_rear_write_wrap_cannot_substitute_for_front_wrap():
    proposal = _queue()
    proposal["initial"] = {"array": "[9, 8, 7, p]", "front": 2, "size": 1}
    proposal["program"] = [{"operation": "enqueue", "value": "p"}]
    proposal["proposed_answer"] = "2"
    _, _, result = _author(QUEUE_REQUEST, proposal)
    assert result.artifact is None
    assert any(
        "wrap the front index" in message for message in _failure_messages(result)
    )


@pytest.mark.parametrize(
    "request_suffix,target,answer,expected,alternatives",
    [
        (
            "Dequeue an item and later reinsert it. Which item is now at the rear?",
            "rear_item",
            "p",
            "0",
            [
                ("p + 3", "Use the item before the final insert"),
                ("p + 5", "Use the removed front"),
                ("p - 1", "Adjust the value instead of the index"),
                ("answer", "Duplicate the key"),
                ("p + 3", "Duplicate an option"),
            ],
        ),
        (
            "After several operations, which items remain in FIFO order?",
            "fifo",
            "[p, p + 3]",
            "[0, 3]",
            [
                ("answer[::-1]", "Read from rear to front"),
                ("[p + 5, p]", "Keep the removed item"),
                ("answer[:1]", "Omit the last insertion"),
                ("answer", "Duplicate the key"),
                ("answer[:1]", "Duplicate an option"),
            ],
        ),
    ],
)
def test_queue_supports_reinserted_item_and_fifo_answer_targets(
    request_suffix, target, answer, expected, alternatives
):
    proposal = _queue(target)
    if target == "rear_item":
        proposal["program"].append({"operation": "enqueue", "value": "x"})
    proposal["parameters"][0]["values"] = [0, 1]
    proposal["proposed_answer"] = answer
    proposal["distractors"] = _choices(alternatives)
    domain, app, result = _author(
        "Create an H2 Computing circular queue question. " + request_suffix, proposal
    )
    assert result.status == "checked", (result.reason, _failure_messages(result))
    artifact = result.artifact
    questions = [
        app.generate_question(artifact, domain=domain, seed=i) for i in range(12)
    ]
    assert expected in {question.answer for question in questions}
    assert "Enqueue(x)" in questions[0].question


def test_structured_unsupported_trace_explains_what_operation_is_missing():
    _, _, result = _author(
        "Create an H2 Computing circular queue in which full queues overwrite entries.",
        {"unsupported": "This checker requires a full queue to reject an enqueue."},
    )
    assert result.artifact is None
    assert "reject an enqueue" in result.reason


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


def test_conditional_queue_uses_parameter_values_to_choose_both_branches():
    proposal = _queue("state")
    proposal["parameters"][0]["values"] = [2, 4, 8]
    proposal["program"] = [
        {"operation": "dequeue", "save_as": "x"},
        {"operation": "enqueue", "value": 4},
        {"operation": "enqueue", "value": 7},
        {
            "operation": "if_peek",
            "comparison": "<",
            "against": "x",
            "then_do": [{"operation": "dequeue", "save_as": None}],
            "else_do": [{"operation": "enqueue", "value": 5}],
        },
        {"operation": "enqueue", "value": 6},
        {"operation": "dequeue", "save_as": None},
    ]
    proposal["proposed_answer"] = (
        "[2, 1, [4, 7, 6, p]] if p > 4 else [1, 3, [4, 7, 5, 6]]"
    )
    proposal["distractors"] = _choices(
        [
            ("[0, answer[1], answer[2]]", "Reset the front after the last dequeue"),
            ("[answer[0], 0, answer[2]]", "Empty the logical queue"),
            ("[answer[0], answer[1], answer[2][::-1]]", "Reverse the physical storage"),
            ("answer", "Duplicate the key"),
            ("[0, answer[1], answer[2]]", "Duplicate the first wrong choice"),
        ]
    )
    domain, app, result = _author(
        "Make an H2 Computing circular queue trace with a conditional operation. "
        "The front wraps around, then an item is removed. Ask for the queue state.",
        proposal,
    )
    assert result.status == "checked", (result.reason, _failure_messages(result))
    questions = [
        app.generate_question(result.artifact, domain=domain, seed=i) for i in range(9)
    ]
    assert {question.answer for question in questions} == {
        "front = 2, size = 1, array = [4, 7, 6, 8]",
        "front = 1, size = 3, array = [4, 7, 5, 6]",
    }


def test_merge_checkpoint_preserves_requested_number_of_prior_and_remaining_writes():
    proposal = _merge()
    proposal["target"] = "checkpoint"
    proposal["checkpoint"] = 1
    proposal["write_count"] = 3
    proposal["proposed_answer"] = "['M', 'R', ['R', 'M', 'S']]"
    proposal["distractors"] = _choices(
        [
            ("['L', 'R', ['R', 'M', 'S']]", "Retain the original left head"),
            ("['M', 'R', ['M', 'R', 'S']]", "Write the left head on every step"),
            ("['M', 'R', ['R', 'S', 'M']]", "Drain the remaining right run first"),
            ("answer", "Duplicate the correct result"),
            ("['R', 'M', answer[2]]", "Reverse the head labels"),
        ]
    )
    prompt = (
        "Create an H2 Computing stable merge with tagged runs and a tied key. "
        "After writing one record, ask for the head tags and the next three writes."
    )
    domain, app, result = _author(prompt, proposal)
    assert result.status == "checked", (result.reason, _failure_messages(result))
    question = app.generate_question(result.artifact, domain=domain, seed=8)
    assert question.answer == "Heads M, R. Next R, M, S"
    assert "After writing 1 record" in question.question

    proposal["checkpoint"] = 0
    proposal["proposed_answer"] = "['L', 'R', ['L', 'R', 'M']]"
    _, _, result = _author(prompt, proposal)
    assert result.artifact is None
    assert any(
        "checkpoint must follow 1" in message for message in _failure_messages(result)
    )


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


def test_writing_last_slot_wraps_the_cursor_but_not_the_rear_occupied_index():
    proposal = _queue()
    proposal["initial"] = {"array": "[9, 8, 7, p]", "front": 2, "size": 1}
    proposal["program"] = [{"operation": "enqueue", "value": "p"}]
    proposal["proposed_answer"] = "2"
    proposal["distractors"][1]["expression"] = "1"
    prompt = (
        "Create an H2 Computing circular queue question in which the rear index "
        "wraps around. Ask for the final front index."
    )
    _, _, result = _author(prompt, proposal)
    assert result.artifact is None
    assert any(
        "wrap the rear occupied index" in message
        for message in _failure_messages(result)
    )

    proposal["program"].append({"operation": "enqueue", "value": "p + 1"})
    domain, app, result = _author(prompt, proposal)
    assert result.status == "checked", (result.reason, _failure_messages(result))
    assert (
        "The rear is the last occupied slot."
        in app.generate_question(result.artifact, domain=domain, seed=2).question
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


@pytest.mark.parametrize(
    ("prompt", "item", "source", "operation"),
    [
        (
            QUEUE_REQUEST,
            _queue(),
            "Merging combines two sorted runs.",
            "circular queue",
        ),
        (
            MERGE_REQUEST,
            _merge(),
            "A circular queue wraps its front index.",
            "stable merge",
        ),
    ],
)
def test_uploaded_typed_trace_needs_the_matching_lecture_skill(
    prompt, item, source, operation
):
    _, _, result = _author(prompt, item, materials=_lecture(source))

    assert result.status == "needs_review"
    assert result.failure.code == "UNSUPPORTED_REQUEST"
    assert result.artifact is None
    assert "reviewed lecture" in result.reason
    assert operation in result.reason


def test_upload_can_author_a_queue_from_the_selected_topic_without_a_syllabus_prefix():
    _, _, result = _author(
        "Create a multiple-choice question on circular queues. "
        "Use the reviewed lecture.",
        _queue(),
        materials=_lecture(
            "Merging combines two sorted runs.",
            "A circular queue advances its front index modulo capacity.",
        ),
    )

    assert result.status == "checked", (result.reason, _failure_messages(result))


@pytest.mark.parametrize("prefix", ["", "H2 Computing. "])
def test_model_can_select_simulation_from_the_common_computing_catalogue(prefix):
    _, _, result = _author(
        prefix
        + "Show two ordered runs of tagged records and ask for the order of the tags.",
        _merge(),
    )
    assert result.status == "checked", result.reason
    descriptions = {tool["name"]: tool["description"] for tool in result.tool_catalogue}
    assert "queue" in descriptions["code_verify_authored_h2_trace"]
    assert "Python" in descriptions["code_validate_answers_and_distractors"]
    assert result.fixed_plan == ["code_verify_authored_h2_trace"]


def test_trace_tool_rejects_a_python_proposal_instead_of_certifying_it():
    _, _, result = _author(
        "Trace a function returning a list slice.",
        _strided_python(["def odd_sum(xs):", "    return sum(xs[1::2])"]),
    )
    assert result.artifact is None
    assert "Python" in result.reason and "simulat" in result.reason


def test_selected_simulator_revises_its_authored_data_under_the_same_plan():
    import json

    class RepairingAuthor(StubProvider):
        def generate(self, request):
            if request.schema_name == "template_revision":
                feedback = json.loads(request.messages[-1]["content"])
                assert feedback["latest_candidate"]["kind"] == "merge"
                assert feedback["latest_candidate"]["left"] == self.proposal["left"]
                return request.response_model.model_validate(_merge())
            return super().generate(request)

    domain = create_domain("code")
    author = RepairingAuthor(
        _merge() | {"proposed_answer": "['S']"}, "code_verify_authored_h2_trace"
    )
    app = TemplateApplication(tool_client=FastMcpToolClient(create_validation_server()))
    request = domain.request_model(
        prompt="Interleave two ordered runs of tagged records. Ask for the tag order.",
        difficulty="medium",
        num_distractors=2,
    )
    result = app.author_template(request, domain=domain, provider=author)
    assert result.status == "checked", result.reason
    assert len(result.attempts) == 2
    assert result.fixed_plan == [author.tool]
