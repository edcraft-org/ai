"""Template-level judging and real MCP orchestration with scripted model calls."""

import json
from pathlib import Path

import pytest
from code_validation_helpers import CODE_ADVISORY_CHECKS
from fastmcp import Client
from judge_helpers import (
    ForbiddenExecutor,
    TemplateJudge,
    candidate,
    difficulty_arguments,
    proposal,
)
from pydantic import ValidationError
from test_authoring_loop import SEMANTIC, STRUCTURE, Executor, Provider

from edcraft_validator.application.difficulty_rubrics import difficulty_rubric
from edcraft_validator.application.template_difficulty import (
    assess_template_difficulty,
    build_template_decision_request,
    build_template_difficulty_request,
    template_assessment_model,
)
from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.code.candidate_builder import template_sha256
from edcraft_validator.domains.code.code_domain import CodeDomain
from edcraft_validator.domains.code.code_schemas import CodeTemplateRequest
from edcraft_validator.domains.code.difficulty import load_code_difficulty_rubric
from edcraft_validator.domains.code.template_difficulty import blinded_template_payload
from edcraft_validator.llm.llm_errors import (
    GenerationResponseError,
    GenerationTimeoutError,
    GenerationTransportError,
)
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server
from edcraft_validator.validation.check_contracts import ToolFinding
from edcraft_validator.validation.check_names import TEMPLATE_DIFFICULTY_CHECK


@pytest.mark.parametrize(
    ("rubric_id", "document"),
    [
        ("math-h2", "mathematics-difficulty.md"),
        ("physics-h2", "physics-h2-difficulty-rubric.md"),
        ("chemistry-h2", "chemistry-difficulty.md"),
    ],
)
def test_both_judge_prompts_include_the_reviewers_complete_rubric(rubric_id, document):
    create_validation_server()
    rubric = difficulty_rubric(rubric_id)
    guide = (Path(__file__).resolve().parents[1] / "docs" / document).read_text()
    decision = build_template_decision_request(rubric=rubric, question_payload="item")
    reasoning = build_template_difficulty_request(
        rubric=rubric, question_payload="item", distractor_count=3
    )
    for request in (decision, reasoning):
        assert guide in request.messages[0]["content"]


async def test_template_tool_gets_full_domain_without_correctness_execution():
    judge = TemplateJudge()
    server = create_validation_server(
        difficulty_provider_factory=lambda: judge,
        code_execution_tool=ForbiddenExecutor(),
    )
    original = candidate()
    async with Client(server) as client:
        result = await client.call_tool(
            TEMPLATE_DIFFICULTY_CHECK, difficulty_arguments(original)
        )
    evidence = result.structured_content
    assert evidence["status"] == "passed"
    assert 309 < evidence["details"]["judge"]["timeout_seconds"] <= 310
    assert evidence["details"]["advisory"] is True
    assert evidence["details"]["subject_sha256"] == template_sha256(original)
    assert evidence["details"]["usage"]["model_call_count"] == 1
    payload = json.loads(judge.requests[0].messages[1]["content"])
    assert payload == {
        "template": original.model_dump(
            mode="json", exclude={"template_id", "difficulty", "topic"}
        )
    }
    assert "inputs" not in payload["template"]
    assert "independently and uniformly" in judge.requests[0].messages[0]["content"]
    other = original.model_copy(update={"difficulty": "hard", "template_id": "hard"})
    assert (
        build_template_difficulty_request(
            rubric=load_code_difficulty_rubric(),
            question_payload=blinded_template_payload(other),
            distractor_count=len(other.distractors),
        ).messages
        == judge.requests[0].messages
    )
    assert judge.requests[0].reasoning_effort == "medium"


@pytest.mark.parametrize(
    ("provider", "model", "effort"),
    [
        ("soclaas", "x-test-2", "low"),
        ("soclaas", "x-test-3", "medium"),
        ("openai", "x-test-2", "medium"),
    ],
)
async def test_fallback_effort_follows_the_selected_difficulty_model(
    provider, model, effort
):
    judge = TemplateJudge()
    judge.provider, judge.model = provider, model
    server = create_validation_server(difficulty_provider_factory=lambda: judge)
    async with Client(server) as client:
        result = await client.call_tool(
            TEMPLATE_DIFFICULTY_CHECK, difficulty_arguments(candidate())
        )
    assert judge.requests[0].reasoning_effort == effort
    assert (
        result.structured_content["details"]["judge"]["provider_settings"][
            "reasoning_effort"
        ]
        == effort
    )


def serialise_request(request):
    return {
        "messages": request.messages,
        "prompt_version": request.prompt_version,
        "schema_name": request.schema_name,
        "json_schema": request.response_model.model_json_schema(),
    }


def test_code_requests_match_the_frozen_golden_requests():
    rubric = load_code_difficulty_rubric()
    original = candidate()
    payload = blinded_template_payload(original)
    generated = {
        "decision": serialise_request(
            build_template_decision_request(
                rubric=rubric,
                question_payload=payload,
            )
        ),
        "reasoning": serialise_request(
            build_template_difficulty_request(
                rubric=rubric,
                question_payload=payload,
                distractor_count=len(original.distractors),
            )
        ),
    }
    golden_path = (
        Path(__file__).parent / "fixtures/code-template-difficulty-request.json"
    )

    assert generated == json.loads(golden_path.read_text())


@pytest.mark.parametrize("count", range(1, 13))
def test_each_distractor_recipe_has_a_required_closed_evidence_key(count):
    rubric = load_code_difficulty_rubric()
    schema = template_assessment_model(rubric, count).model_json_schema()
    evidence = schema["$defs"][f"EvidenceFor{count}DistractorRecipes"]
    assert evidence["required"] == [f"D{i}" for i in range(1, count + 1)]
    for node in [schema, *schema["$defs"].values()]:
        if node.get("type") == "object":
            assert node["additionalProperties"] is False
            assert set(node["required"]) == set(node["properties"])
    with pytest.raises(ValidationError):
        template_assessment_model(rubric, count).model_validate({})


def run(
    estimates,
    failure=None,
    *,
    proposals=None,
    confidence=0.95,
    plan=None,
):
    judges = []
    pending = iter(estimates)

    def factory():
        judge = TemplateJudge(next(pending), failure=failure, confidence=confidence)
        judges.append(judge)
        return judge

    author = Provider(
        proposals=proposals,
        plan=plan or (SEMANTIC, STRUCTURE, TEMPLATE_DIFFICULTY_CHECK),
    )
    server = create_validation_server(
        difficulty_provider_factory=factory, code_execution_tool=Executor()
    )
    app = TemplateApplication(tool_client=FastMcpToolClient(server))
    result = app.author_template(
        CodeTemplateRequest(prompt="Create an addition question", difficulty="easy"),
        domain=CodeDomain(),
        provider=author,
    )
    return result, author, judges


async def test_unknown_rubric_id_is_unavailable_without_a_model_call():
    class Forbidden:
        def generation_settings(self):
            return {}

        def decide(self, messages, labels):
            raise AssertionError("an unknown rubric must not call a model")

    evidence = await assess_template_difficulty(
        rubric_id="missing-rubric",
        question_payload="{}",
        distractor_count=3,
        requested_difficulty="easy",
        subject_sha256="a" * 64,
        provider_factory=Forbidden,
    )

    assert evidence.status == "error"
    assert evidence.findings[0].code == "RUBRIC_UNAVAILABLE"
    assert evidence.details["advisory"] is True


def test_direct_template_tool_mismatch_is_advisory_and_reuse_stays_local():
    result, author, judges = run(["hard"])

    assert result.status == "checked" and len(result.attempts) == 1
    assert len(judges) == 1 and len(judges[0].requests) == 1
    assert len(author.generations) == 1
    assert result.attempts[0].candidate["difficulty"] == "easy"
    assert result.fixed_plan == [SEMANTIC, STRUCTURE, TEMPLATE_DIFFICULTY_CHECK]

    final_check = result.attempts[0].executions[-1]
    assert final_check.evidence.status == "failed"
    assert final_check.evidence.findings[0].code == "DIFFICULTY_MISMATCH"
    assert (
        final_check.evidence.details["difficulty_outcome"]["decision"]
        == "advisory_mismatch"
    )
    assert final_check.evidence.details["subject_sha256"] == template_sha256(
        result.artifact.template
    )

    saved = next(
        item
        for item in result.artifact.validation.evidence
        if item.check == TEMPLATE_DIFFICULTY_CHECK
    )
    assert saved.status == "failed"
    assert saved.details["advisory"] is True
    assert saved.details["requested_difficulty"] == "easy"
    assert saved.details["difficulty_outcome"]["estimated_difficulty"] == "hard"
    assert saved.details["subject_sha256"] == template_sha256(result.artifact.template)
    assert final_check.application_arguments["question_payload"] == (
        blinded_template_payload(result.artifact.template)
    )
    assert final_check.application_arguments["distractor_count"] == 3
    assert len(result.attempts[0].candidate["distractors"]) == 6
    assert final_check.requested_arguments == {}

    instance = TemplateApplication().generate_question(
        result.artifact, domain=CodeDomain(), seed=42
    )
    assert instance.question.proposed_answer in (4, 5, 6)
    assert len(judges) == 1  # Expansion makes no model calls.


@pytest.mark.parametrize(
    "failure",
    [GenerationResponseError, GenerationTransportError, GenerationTimeoutError],
)
def test_template_judge_failure_is_unavailable_without_revision_or_check_retry(failure):
    result, author, judges = run(["easy"], failure("private"))

    assert result.status == "checked" and result.artifact is not None
    assert len(result.attempts) == len(author.generations) == len(judges) == 1
    output = result.attempts[0].executions[-1].evidence
    assert output.status == "error" and output.details["retryable"] is False
    assert "private" not in output.model_dump_json()
    saved = result.artifact.validation.evidence[-1]
    assert saved.status == "incomplete" and saved.details["advisory"] is True
    assert result.warnings[0].code.startswith("JUDGE_")


def test_correctness_failure_defers_difficulty_without_spending_a_judge_call():
    wrong = proposal().model_copy(update={"answer_expression": "a - b"})
    result, author, judges = run([], proposals=[wrong])

    assert result.status == "needs_review" and len(result.attempts) == 4
    assert len(author.generations) == 4 and judges == []
    assert all(a.pending == [TEMPLATE_DIFFICULTY_CHECK] for a in result.attempts)
    assert all(
        a.executions[-1].tool == TEMPLATE_DIFFICULTY_CHECK
        and a.executions[-1].skip_reason == "Prerequisite checks did not pass"
        and a.executions[-1].evidence is None
        for a in result.attempts
    )


@pytest.mark.parametrize(
    ("change", "reason"),
    [
        ("stale", "different subject"),
        ("missing", "missing its subject identity"),
    ],
)
def test_saved_artifact_marks_bad_difficulty_identity_unavailable(change, reason):
    result, _, _ = run(["easy"])

    evidence = [e.evidence for e in result.attempts[0].executions]
    if change == "stale":
        evidence[-1].details["subject_sha256"] = "stale"
    else:
        evidence[-1].details.pop("subject_sha256")

    artifact = CodeDomain().finalize_checked_template(
        candidate(), evidence, advisory_checks=CODE_ADVISORY_CHECKS
    )
    saved = next(
        item
        for item in artifact.validation.evidence
        if item.check == TEMPLATE_DIFFICULTY_CHECK
    )
    assert saved.status == "incomplete"
    assert saved.details["unavailable"] is True
    assert reason in saved.details["unavailable_reason"]


@pytest.mark.parametrize("tool", [STRUCTURE, "unknown_check"])
def test_forged_technical_advisory_details_still_block(tool):
    result, _, _ = run(["easy"])

    evidence = [
        item.evidence.model_copy(deep=True) for item in result.attempts[0].executions
    ]
    forged = next(item for item in evidence if item.tool == STRUCTURE).model_copy(
        update={
            "tool": tool,
            "status": "failed",
            "findings": [ToolFinding(code="FORGED", message="forged advisory")],
            "details": {"advisory": True},
        }
    )
    evidence = [item for item in evidence if item.tool != STRUCTURE] + [forged]
    with pytest.raises(ValueError, match="All selected checks must pass"):
        CodeDomain().finalize_checked_template(
            candidate(), evidence, advisory_checks=CODE_ADVISORY_CHECKS
        )


def test_rubric_unavailable_is_typed_and_not_stale(monkeypatch):
    from edcraft_validator.application import (
        template_difficulty as difficulty_module,
    )
    from edcraft_validator.application.authoring_api import summarize_authoring

    def unavailable(rubric_id):
        raise OSError("missing rubric")

    monkeypatch.setattr(difficulty_module, "difficulty_rubric", unavailable)
    result, author, _ = run([])

    assert result.status == "checked" and len(author.generations) == 1
    saved = next(
        item
        for item in result.artifact.validation.evidence
        if item.check == TEMPLATE_DIFFICULTY_CHECK
    )
    assert saved.status == "incomplete"
    assert saved.details["advisory"] is True
    assert saved.details["subject_sha256"] == template_sha256(result.artifact.template)
    assert saved.details["unavailable"] is True
    assert "different template" not in saved.details["unavailable_reason"]
    outcome = saved.details["difficulty_outcome"]
    assert outcome["decision"] == "unavailable"
    assert outcome["status"] == "error"
    assert outcome["requested_difficulty"] == "easy"
    summary = summarize_authoring(result)
    assert summary.error is None
    assert summary.difficulty.decision == "unavailable"
    assert summary.difficulty.requested_difficulty == "easy"
    assert summary.difficulty.error_code == "RUBRIC_UNAVAILABLE"


def test_missing_information_is_unavailable_without_author_revision():
    result, author, judges = run([None])

    assert result.status == "checked" and len(author.generations) == len(judges) == 1
    assert all(len(j.requests) == 1 for j in judges)
    assert (
        result.attempts[0].executions[-1].evidence.findings[0].code
        == "DIFFICULTY_UNABLE_TO_ASSESS"
    )
    assert result.artifact is not None


def test_unresolved_advisory_mismatch_retains_one_checked_artifact():
    result, author, judges = run(["hard"])

    assert result.status == "checked" and result.artifact is not None
    assert len(result.attempts) == len(judges) == len(author.generations) == 1


@pytest.mark.parametrize("limit", [-1, 4, True, 1.5])
def test_template_revision_limit_is_bounded(limit):
    with pytest.raises(ValueError):
        TemplateApplication(max_correction_attempts=limit)


def test_mcp_client_allows_the_glm_judge_deadline_plus_overhead(monkeypatch):
    from types import SimpleNamespace

    from edcraft_validator.mcp import client as client_module

    timeouts = []

    class Client:
        def __init__(self, server, *, timeout):
            timeouts.append(timeout)

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        async def call_tool(self, name, arguments, **kwargs):
            timeouts.append(kwargs["timeout"])
            return SimpleNamespace(structured_content={"status": "passed"})

    monkeypatch.setattr(client_module, "Client", Client)

    with FastMcpToolClient(server=object()) as client:
        assert client.call_tool(TEMPLATE_DIFFICULTY_CHECK, {}) == {"status": "passed"}

    assert timeouts == [330, 330]


def test_application_stages_difficulty_even_if_model_lists_it_first():
    plan = (TEMPLATE_DIFFICULTY_CHECK, SEMANTIC, STRUCTURE)
    result, author, judges = run(["easy"], plan=plan)

    assert result.status == "checked"
    assert result.fixed_plan == list(plan)
    assert [entry.tool for entry in result.attempts[0].executions] == [
        SEMANTIC,
        STRUCTURE,
        TEMPLATE_DIFFICULTY_CHECK,
    ]
    assert len(judges) == 1 and len(judges[0].requests) == 1
    assert len(author.generations) == result.usage.model_call_count == 1
    judge_usage = result.attempts[0].executions[-1].evidence.details["usage"]
    assert judge_usage["model_call_count"] == 1
