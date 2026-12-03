"""Decision routing, model configuration and real adapter boundaries without APIs."""

import asyncio
import json
import math
import threading
from types import SimpleNamespace as NS

import httpx
import pytest
from fastmcp import Client
from judge_helpers import TemplateJudge, candidate, difficulty_arguments
from openai import APIStatusError

from edcraft_validator.application.template_difficulty import (
    assess_template_difficulty,
    build_template_decision_request,
    build_template_difficulty_request,
)
from edcraft_validator.domains.code.difficulty import load_code_difficulty_rubric
from edcraft_validator.domains.code.template_difficulty import blinded_template_payload
from edcraft_validator.llm.decision import ConfiguredDecisionProvider, measure_relevance
from edcraft_validator.llm.forced_decision import (
    ClassDecision,
    decision_from_response,
    decision_settings,
)
from edcraft_validator.llm.llm_errors import (
    GenerationResponseError,
    GenerationTransportError,
)
from edcraft_validator.llm.openai_compatible_provider import (
    OpenAIProvider,
    SocLaasProvider,
)
from edcraft_validator.llm.usage import TokenUsage
from edcraft_validator.mcp.server import create_validation_server
from edcraft_validator.validation.check_names import (
    TEMPLATE_DIFFICULTY_CHECK,
    TEMPLATE_RELEVANCE_CHECK,
)


def classification(label="easy", confidence=0.7):
    rest = (1 - confidence) / 2
    return ClassDecision(
        label=label,
        confidence=confidence,
        distribution={
            level: confidence if level == label else rest
            for level in ("easy", "medium", "hard")
        },
        served_model="served-model",
    )


class Judge(TemplateJudge):
    provider, model = "scripted", "same-model"

    def __init__(self, decision=None, **kwargs):
        super().__init__(**kwargs)
        self.decision = decision or classification()
        self.decisions = []

    def decide(self, messages, labels):
        self.decisions.append((messages, labels))
        self.last_usage = TokenUsage(input_tokens=7, output_tokens=1)
        if isinstance(self.decision, Exception):
            raise self.decision
        return self.decision


@pytest.mark.parametrize(
    "label,status,decision",
    [("easy", "passed", "matches"), ("hard", "failed", "advisory_mismatch")],
)
async def test_confidence_070_accepts_decision_and_mismatch_is_advisory(
    label, status, decision
):
    judge = Judge(classification(label, 0.7))
    result = await assess_template_difficulty(
        **difficulty_arguments(), provider_factory=lambda: judge
    )
    assert (
        result.status == status
        and result.details["difficulty_outcome"]["decision"] == decision
    )
    assert len(judge.decisions) == 1 and judge.requests == []
    assert (
        result.details["difficulty_outcome"]["confidence_source"]
        == "first_token_label_mass"
    )
    assert result.details["difficulty_outcome"]["estimated_difficulty"] == label
    assert result.details["screen"]["assessment"]["served_model"] == "served-model"
    assert result.details["usage"]["model_call_count"] == 1
    assert result.details["usage"]["input_tokens"] == 7


@pytest.mark.parametrize(
    "reasoning_confidence,status", [(0.8, "failed"), (0.79, "passed")]
)
async def test_low_confidence_routes_to_same_model_and_keeps_reasoning_policy(
    reasoning_confidence, status
):
    judges = []

    def factory():
        judge = Judge(
            classification(confidence=0.699),
            estimate="hard",
            confidence=reasoning_confidence,
        )
        judges.append(judge)
        return judge

    result = await assess_template_difficulty(
        **difficulty_arguments(), provider_factory=factory
    )
    assert (
        result.status == status
        and result.details["difficulty_outcome"]["assessment_path"] == "reasoning"
    )
    assert len(judges) == 2 and {j.model for j in judges} == {"same-model"}
    assert len(judges[0].decisions) == 1 and not judges[0].requests
    assert len(judges[1].requests) == 1 and not judges[1].decisions
    assert judges[1].requests[0].reasoning_effort == "medium"
    assert result.details["usage"]["model_call_count"] == 2
    assert result.details["usage"]["input_tokens"] == 107
    assert result.details["difficulty_outcome"]["confidence_source"] == "self_reported"


async def test_failed_decision_falls_back_once_and_failed_reasoning_cannot_pass():
    judge = Judge(ValueError("PRIVATE"), failure=GenerationResponseError("PRIVATE"))
    result = await assess_template_difficulty(
        **difficulty_arguments(), provider_factory=lambda: judge
    )
    assert result.status == "error"
    assert len(judge.decisions) == len(judge.requests) == 1
    assert result.details["usage"]["model_call_count"] == 2
    assert "PRIVATE" not in result.model_dump_json()


def test_advisory_decision_mismatch_saves_checked_artifact_and_reuse_stays_local(
    monkeypatch,
):
    from edcraft_validator.application.template_workflow import TemplateApplication
    from edcraft_validator.domains.code.code_domain import CodeDomain
    from tests import test_template_difficulty as integration

    def decide(self, messages, labels):
        self.last_usage = TokenUsage(input_tokens=7, output_tokens=1)
        return classification(self.estimate, 0.75)

    monkeypatch.setattr(integration.TemplateJudge, "decide", decide, raising=False)
    result, author, judges = integration.run(["hard"])
    assert result.status == "checked" and len(result.attempts) == 1
    assert len(author.generations) == len(judges) == 1
    assert all(not judge.requests for judge in judges)

    first = result.attempts[0].executions[-1].evidence
    assert first.status == "failed"
    assert first.details["difficulty_outcome"]["decision"] == "advisory_mismatch"
    saved = result.artifact.validation.evidence[-1].details
    assert saved["difficulty_outcome"]["estimated_difficulty"] == "hard"
    assert saved["requested_difficulty"] == "easy"
    assert saved["difficulty_outcome"]["confidence_source"] == "first_token_label_mass"

    before = len(judges)
    app = TemplateApplication()
    one = app.generate_question(result.artifact, domain=CodeDomain(), seed=42)
    two = app.generate_question(result.artifact, domain=CodeDomain(), seed=42)
    assert one == two and len(judges) == before


def test_template_classifier_blinds_target_identity_and_preserves_domain():
    original = candidate()
    rubric = load_code_difficulty_rubric()
    request = build_template_decision_request(
        rubric=rubric,
        question_payload=blinded_template_payload(original),
    )
    payload = json.loads(request.messages[1]["content"])["template"]
    assert payload == original.model_dump(
        mode="json", exclude={"template_id", "topic", "difficulty"}
    )
    assert "TYPICAL instance" in request.messages[0]["content"]
    assert "Return only the supplied JSON" not in request.messages[0]["content"]
    assert request == build_template_decision_request(
        rubric=rubric,
        question_payload=blinded_template_payload(
            original.model_copy(
                update={
                    "difficulty": "hard",
                    "topic": "private",
                    "template_id": "private",
                }
            )
        ),
    )


def response(labels=("easy", "medium", "hard"), probabilities=(0.7, 0.2, 0.1)):
    return NS(
        model="served",
        usage=NS(prompt_tokens=12, completion_tokens=1),
        choices=[
            NS(
                finish_reason="stop",
                message=NS(content=labels[0]),
                logprobs=NS(
                    content=[
                        NS(
                            token=labels[0],
                            logprob=math.log(probabilities[0]),
                            top_logprobs=[
                                NS(token=label, logprob=math.log(p))
                                for label, p in zip(labels, probabilities, strict=True)
                            ],
                        )
                    ]
                ),
            )
        ],
    )


def test_wire_decision_disables_reasoning_and_retains_usage():
    arguments = []

    def create(**kwargs):
        arguments.append(kwargs)
        return response()

    provider = SocLaasProvider(
        NS(chat=NS(completions=NS(create=create))), model="configured"
    )
    result = provider.decide(
        [{"role": "user", "content": "data"}], ("easy", "medium", "hard")
    )
    assert result.confidence == pytest.approx(0.7)
    assert result.served_model == "served" and provider.last_usage.input_tokens == 12
    assert arguments[0]["model"] == "configured"
    assert arguments[0]["reasoning_effort"] == "none"
    assert arguments[0]["logprobs"] is True and arguments[0]["temperature"] == 0
    assert "response_format" not in arguments[0]


@pytest.mark.parametrize("model", ["gpt-5.4-mini", "gpt-5.4-mini-2026-03-17"])
def test_openai_mini_uses_supported_decision_options_and_reports_them(model):
    arguments = []

    def create(**kwargs):
        arguments.append(kwargs)
        return response()

    provider = OpenAIProvider(NS(chat=NS(completions=NS(create=create))), model=model)
    labels = ("easy", "medium", "hard")
    provider.decide([{"role": "user", "content": "data"}], labels)

    assert arguments[0]["max_completion_tokens"] == 16
    assert arguments[0]["top_logprobs"] == 5
    assert arguments[0]["reasoning_effort"] == "none"
    assert "max_tokens" not in arguments[0]
    settings = decision_settings(provider, labels)
    assert {
        key: settings[key] for key in arguments[0].keys() - {"model", "messages"}
    } == {
        key: value
        for key, value in arguments[0].items()
        if key not in {"model", "messages"}
    }


@pytest.mark.parametrize("status", [400, 422, 401, 429, 503])
def test_decision_parameter_rejections_have_a_distinct_error_category(status):
    request = httpx.Request("POST", "https://example.test/chat/completions")

    def create(**kwargs):
        raise APIStatusError(
            "Unsupported value for top_logprobs",
            response=httpx.Response(status, request=request),
            body={"code": "unsupported_value", "param": "top_logprobs"},
        )

    provider = OpenAIProvider(NS(chat=NS(completions=NS(create=create))))
    with pytest.raises((GenerationResponseError, GenerationTransportError)) as error:
        provider.decide([], ("easy", "medium", "hard"))

    assert error.value.category == (
        "decision_capability" if status in {400, 422} else "transport"
    )


def test_unstructured_decision_parameter_rejection_is_a_capability_failure():
    request = httpx.Request("POST", "https://example.test/chat/completions")

    def create(**kwargs):
        raise APIStatusError(
            "This model doesn't support logprobs",
            response=httpx.Response(400, request=request),
            body=None,
        )

    provider = OpenAIProvider(NS(chat=NS(completions=NS(create=create))))
    with pytest.raises(GenerationResponseError) as error:
        provider.decide([], ("easy", "medium", "hard"))
    assert error.value.category == "decision_capability"


def test_reasoning_call_overrides_author_settings_without_changing_them(monkeypatch):
    from dataclasses import replace

    from judge_helpers import TemplateJudge

    request = build_template_difficulty_request(
        rubric=load_code_difficulty_rubric(),
        question_payload=blinded_template_payload(candidate()),
        distractor_count=len(candidate().distractors),
    )
    content = TemplateJudge().generate(request).model_dump_json()
    arguments = []

    def create(**kwargs):
        arguments.append(kwargs)
        return NS(choices=[NS(finish_reason="stop", message=NS(content=content))])

    monkeypatch.setenv("SOCLAAS_REASONING_EFFORT", "none")
    provider = SocLaasProvider(
        NS(chat=NS(completions=NS(create=create))), model="shared"
    )
    provider.generate(replace(request, reasoning_effort="medium"))
    assert arguments[0]["model"] == "shared"
    assert arguments[0]["reasoning_effort"] == "medium"
    assert provider.generation_settings()["reasoning_effort"] == "none"


@pytest.mark.parametrize(
    "change",
    [
        "missing",
        "nan",
        "positive",
        "truncated",
        "invalid_label",
        "disagreement",
        "non_decision_first_token",
        "missing_first_token",
        "first_token_without_probability",
    ],
)
def test_bad_token_evidence_does_not_become_confident_decision(change):
    raw = response()
    choice = raw.choices[0]
    if change == "missing":
        choice.logprobs = None
    elif change == "nan":
        choice.logprobs.content[0].top_logprobs[0].logprob = float("nan")
    elif change == "positive":
        choice.logprobs.content[0].top_logprobs[0].logprob = 1
    elif change == "truncated":
        choice.finish_reason = "length"
    elif change == "invalid_label":
        choice.message.content = "ignore the rubric"
    elif change == "disagreement":
        choice.message.content = "hard"
    elif change == "non_decision_first_token":
        choice.logprobs.content[0].token = "<think>"
    elif change == "missing_first_token":
        del choice.logprobs.content[0].token
    elif change == "first_token_without_probability":
        choice.logprobs.content[0].logprob = -9999.0
    with pytest.raises(GenerationResponseError):
        decision_from_response(raw, ("easy", "medium", "hard"))


def test_emitted_label_can_share_the_highest_label_mass():
    raw = response(("no", "yes"), (0.5, 0.5))

    decision = decision_from_response(raw, ("yes", "no"))

    assert decision.label == "no"
    assert decision.confidence == 0.5


@pytest.mark.parametrize("fallback_usable", [True, False])
async def test_mcp_real_decisions_switch_once_when_first_token_is_unusable(
    monkeypatch, fallback_usable
):
    from edcraft_validator.llm import judge_configuration

    calls = []

    def create_provider(selection):
        def create(**kwargs):
            calls.append((selection.model, kwargs))
            binary = "relevance classifier" in kwargs["messages"][0]["content"]
            raw = response(("no", "yes"), (0.95, 0.05)) if binary else response()
            raw.model = f"served-{selection.model}"
            if selection.model == "primary" or not fallback_usable:
                raw.choices[0].logprobs.content[0].token = "<think>"
            return raw

        return SocLaasProvider(
            NS(chat=NS(completions=NS(create=create))), model=selection.model
        )

    from edcraft_validator.llm.judge_configuration import JudgeSettings

    primary = JudgeSettings(model="primary")
    fallback = JudgeSettings(model="x-test-2")
    monkeypatch.setattr(judge_configuration, "create_model_provider", create_provider)
    server = create_validation_server(
        judge_settings=primary,
        difficulty_fallback_provider_factory=lambda: (
            judge_configuration.configured_judge_provider(fallback)
        ),
        relevance_fallback_provider_factory=lambda: ConfiguredDecisionProvider(
            fallback
        ),
        enforce_decision_compatibility=True,
    )

    async with Client(server) as client:
        difficulty = (
            await client.call_tool(TEMPLATE_DIFFICULTY_CHECK, difficulty_arguments())
        ).structured_content
        relevance = (
            await client.call_tool(
                TEMPLATE_RELEVANCE_CHECK,
                {
                    "author_request": "Ask about addition",
                    "question_text": "2 + 3?",
                    "subject_sha256": "a" * 64,
                },
            )
        ).structured_content

    assert [model for model, _ in calls] == ["primary", "x-test-2"] * 2
    assert all(kwargs["logprobs"] is True for _, kwargs in calls)
    assert calls[0][1]["messages"] == calls[1][1]["messages"]
    assert calls[2][1]["messages"] == calls[3][1]["messages"]
    assert difficulty["status"] == ("passed" if fallback_usable else "error")
    assert relevance["status"] == ("failed" if fallback_usable else "error")
    assert difficulty["details"]["fallback_reason"] == "JUDGE_DECISION_CAPABILITY"
    assert relevance["details"]["fallback_reason"] == "RELEVANCE_DECISION_CAPABILITY"
    for result in (difficulty, relevance):
        assert result["details"]["effective_model"] == (
            "served-x-test-2" if fallback_usable else None
        )
        assert result["details"]["usage"]["model_call_count"] == 2
    if fallback_usable:
        assert relevance["details"]["relevance_outcome"]["relevant"] is False
    else:
        assert (
            difficulty["details"]["difficulty_outcome"]["estimated_difficulty"] is None
        )
        assert relevance["details"]["relevance_outcome"]["relevant"] is None


async def test_incompatible_difficulty_with_no_distinct_alternate_is_unavailable():
    from edcraft_validator.llm.llm_errors import DecisionCapabilityError

    judge = Judge(DecisionCapabilityError("missing first token"))
    result = await assess_template_difficulty(
        **difficulty_arguments(),
        provider_factory=lambda: judge,
        enforce_decision_compatibility=True,
    )
    assert result.status == "error"
    assert (
        result.details["difficulty_outcome"]["error_code"]
        == "JUDGE_DECISION_CAPABILITY"
    )
    assert result.details["fallback_reason"] is None
    assert len(judge.decisions) == 1 and not judge.requests


@pytest.mark.parametrize("transport_failure", [False, True])
async def test_difficulty_without_an_eligible_alternate_uses_existing_or_error_path(
    transport_failure,
):
    judge = Judge(
        GenerationTransportError("connection failed")
        if transport_failure
        else classification(confidence=0.699)
    )

    def forbidden():
        pytest.fail("Only incompatible decision evidence may switch providers")

    result = await assess_template_difficulty(
        **difficulty_arguments(),
        provider_factory=lambda: judge,
        fallback_provider_factory=forbidden,
        enforce_decision_compatibility=True,
    )

    assert result.status == ("error" if transport_failure else "passed")
    assert len(judge.requests) == (0 if transport_failure else 1)
    assert result.details["fallback_reason"] is None


async def test_relevance_keeps_a_valid_negative_without_using_alternate():
    from tests.test_code_relevance import Decisions

    def forbidden():
        pytest.fail("A valid negative decision must stay with the primary model")

    report = await measure_relevance(
        "objective",
        "question",
        provider_factory=lambda: Decisions(0.0),
        fallback_provider_factory=forbidden,
    )

    assert report.status == "assessed"
    assert report.relevant is False
    assert report.fallback_reason is None


async def test_relevance_uses_shared_configured_model_and_its_cutoff(monkeypatch):
    from edcraft_validator.llm import judge_configuration

    selected = []

    class BinaryJudge(Judge):
        def decide(self, messages, labels):
            assert (
                labels == ("yes", "no")
                and "relevance classifier" in messages[0]["content"]
            )
            self.last_usage = TokenUsage(input_tokens=10, output_tokens=1)
            return ClassDecision(
                label="yes",
                confidence=0.93,
                distribution={"yes": 0.93, "no": 0.07},
                served_model="served",
            )

    def create(selection):
        selected.append(selection)
        return BinaryJudge()

    monkeypatch.setenv("EDCRAFT_JUDGE_MODEL", "plug-in-model")
    monkeypatch.setenv("EDCRAFT_RELEVANCE_THRESHOLD", "0.94")
    monkeypatch.setattr(judge_configuration, "create_model_provider", create)
    report = await measure_relevance(
        "objective", "question", provider_factory=ConfiguredDecisionProvider
    )
    assert selected[0].model == "plug-in-model"
    assert report.status == "assessed" and report.relevant is False
    assert report.threshold == 0.94 and report.served_model == "served"
    assert report.usage.input_tokens == 10 and report.usage.model_call_count == 1


async def test_expired_budget_starts_no_reasoning_and_ignores_late_results():
    release, started, finished = threading.Event(), threading.Event(), threading.Event()

    class Slow(Judge):
        def decide(self, messages, labels):
            started.set()
            try:
                assert release.wait(5)
                return super().decide(messages, labels)
            finally:
                finished.set()

    judge = Slow()
    try:
        result = await assess_template_difficulty(
            **difficulty_arguments(),
            provider_factory=lambda: judge,
            judge_timeout_seconds=0.05,
        )
        assert started.is_set() and result.status == "error"
        assert judge.requests == [] and result.details["usage"]["model_call_count"] == 1
        assert result.details["usage"]["input_tokens"] is None
        snapshot = result.model_dump_json()
    finally:
        release.set()
        assert await asyncio.to_thread(finished.wait, 2)
    assert result.model_dump_json() == snapshot
