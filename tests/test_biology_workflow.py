"""End-to-end biology authoring through the generic template application."""

from __future__ import annotations

import json

import pytest
from authoring_helpers import RequestPendingTools
from biology_helpers import (
    TextKeyedBlindParser,
    conditional_count_pool_template,
)
from math_helpers import MathTemplateJudge

from edcraft_validator.application.fidelity.engine import default_cache
from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.biology.biology_domain import BiologyDomain
from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateContent,
    BiologyTemplateRequest,
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.biology.biology_types import (
    BIOLOGY_CROSS_TOOL,
    BIOLOGY_FIDELITY_TOOL,
    BIOLOGY_OPTIONS_TOOL,
)
from edcraft_validator.llm.llm_contracts import PlannedGenerationResponse
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server
from tests.test_code_relevance import Decisions


@pytest.fixture(autouse=True)
def _isolate_fidelity_cache() -> None:
    """Start without a blind parse cached by another test."""
    default_cache().clear()


@pytest.mark.parametrize(
    ("revisions", "fix_inputs", "expected_status", "expected_calls"),
    [
        (3, True, "checked", 2),
        (3, False, "needs_review", 2),
        (0, True, "needs_review", 1),
    ],
)
def test_fixed_inputs_get_one_revision_within_the_job_budget(
    revisions, fix_inputs, expected_status, expected_calls
):
    calls = []

    class Author:
        provider = "scripted"
        model = "scripted"

        def generate(self, request):
            calls.append(request)
            item = conditional_count_pool_template()
            item.pop("text")
            if len(calls) == 1 or not fix_inputs:
                item["parameters"][-1]["values"] = ["90"]
            proposal = {"item": item}
            if len(calls) == 1:
                return request.response_model.model_validate(
                    {
                        "proposal": proposal,
                        "checks": [{"name": BIOLOGY_CROSS_TOOL, "arguments": {}}],
                    }
                )
            return request.response_model.model_validate(proposal)

    request = BiologyTemplateRequest(
        prompt="Use Pp × Pp for a monohybrid conditional expected-count question.",
        difficulty="easy",
    )
    result = TemplateApplication(max_correction_attempts=revisions).author_template(
        request, domain=BiologyDomain(), provider=Author()
    )
    assert result.status == expected_status, result.reason
    assert len(calls) == len(result.attempts) == expected_calls
    first = result.attempts[0].executions[0].evidence.findings[0]
    assert first.code == "FIXED_INPUTS"
    if expected_calls == 2:
        feedback = json.loads(calls[1].messages[-1]["content"])
        assert feedback["author_request"]["prompt"] == request.prompt
        assert first.message in str(feedback["check_results"])
    if fix_inputs and revisions:
        assert result.artifact is not None
        assert {entry.tool for entry in result.attempts[-1].executions} >= {
            BIOLOGY_CROSS_TOOL,
            BIOLOGY_OPTIONS_TOOL,
            BIOLOGY_FIDELITY_TOOL,
        }
    else:
        assert result.artifact is None
        assert result.failure.code == "FIXED_INPUTS"
        assert result.reason == first.message


@pytest.mark.parametrize(
    "first_failure", [None, "short_pool", "collisions", "wrong_claim"]
)
def test_biology_authoring_and_question_generation_round_trip(
    monkeypatch,
    first_failure,
) -> None:
    item = MonohybridTemplateSpec.model_validate(conditional_count_pool_template())
    proposal = BiologyTemplateContent(item=item)
    offered: list[str] = []
    author_messages: list[str] = []

    class StubProvider(RequestPendingTools):
        provider = "stub"
        model = "stub-model"

        def generate(self, request):
            offered.extend(request.offered_tool_names)
            author_messages.append(request.messages[-1]["content"])
            content = proposal.model_dump(mode="json")
            content["item"].pop("text")  # Rendered by the independent checker.
            if len(author_messages) == 1 and first_failure is not None:
                pool = content["item"]["distractors"]
                if first_failure == "short_pool":
                    content["item"]["distractors"] = pool[:5]
                elif first_failure == "collisions":
                    content["item"]["distractors"] = [pool[0]] * 6
                else:
                    content["item"]["answer_recipe"]["claimed_examples"][0][
                        "answer"
                    ] = "61"
            if not issubclass(request.response_model, PlannedGenerationResponse):
                return request.response_model.model_validate(content)
            return request.response_model.model_validate(
                {
                    "proposal": content,
                    "checks": [
                        {"name": BIOLOGY_CROSS_TOOL, "arguments": {}},
                        {"name": BIOLOGY_OPTIONS_TOOL, "arguments": {}},
                        {"name": BIOLOGY_FIDELITY_TOOL, "arguments": {}},
                        {
                            "name": "assess_template_difficulty",
                            "arguments": {},
                        },
                        {
                            "name": "assess_template_relevance",
                            "arguments": {},
                        },
                    ],
                }
            )

    def fake_fidelity_provider(settings=None):
        return TextKeyedBlindParser(item)

    # create_validation_server builds the fidelity factory with a partial, so
    # patching its module-level name injects the blind parse before wiring.
    monkeypatch.setattr(
        "edcraft_validator.mcp.server.configured_judge_provider",
        fake_fidelity_provider,
    )

    server = create_validation_server(
        decision_provider_factory=Decisions,
        difficulty_provider_factory=MathTemplateJudge,
    )
    application = TemplateApplication(tool_client=FastMcpToolClient(server))
    request = BiologyTemplateRequest(
        prompt="Author a monohybrid conditional expected-count question.",
        difficulty="easy",
        num_distractors=3,
    )

    result = application.author_template(
        request,
        domain=BiologyDomain(),
        provider=StubProvider(),
    )
    assert result.status == "checked", result
    validated = result.artifact
    assert validated is not None
    if first_failure is None:
        assert len(result.attempts) == 1
    else:
        assert len(result.attempts) == 2
        rejection = result.attempts[0].executions[0].evidence
        assert rejection is not None
        expected_code = (
            "CLAIMED_ANSWER_MISMATCH"
            if first_failure == "wrong_claim"
            else "DISTRACTOR_POOL_REJECTED"
        )
        assert rejection.findings[0].code == expected_code
        assert expected_code in author_messages[1]
        if first_failure == "wrong_claim":
            assert len(result.attempts[0].candidate["item"]["distractors"]) == 3
            revision = json.loads(author_messages[1])
            assert (
                revision["checked_candidate"]["item"]["distractors"]
                == (result.attempts[0].candidate["item"]["distractors"])
            )
            original = revision["latest_candidate"]["item"]["distractors"]
            assert original == proposal.model_dump(mode="json")["item"]["distractors"]

    instance = application.generate_question(validated, domain=BiologyDomain(), seed=7)

    assert {BIOLOGY_CROSS_TOOL, BIOLOGY_OPTIONS_TOOL, BIOLOGY_FIDELITY_TOOL} <= set(
        offered
    )
    assert validated.template.template_id.startswith("biology.easy.")
    assert validated.authoring.domain == "biology"
    assert validated.authoring.provider == "stub"
    assert [recipe.rule for recipe in validated.template.item.distractors] == [
        "uniform_genotype_classes",
        "complement",
        "reverse_condition",
    ]
    assert len(instance.choices) == 4
    assert {
        BIOLOGY_CROSS_TOOL,
        BIOLOGY_OPTIONS_TOOL,
        BIOLOGY_FIDELITY_TOOL,
    } <= {evidence.check for evidence in validated.validation.evidence}
    assert validated.validation.examples_checked >= 1

    assert instance.template_id == validated.template.template_id
    assert instance.artifact_id == validated.artifact_id
    assert instance.choices[instance.correct_index] == instance.answer
    assert instance.requires_manual_review is True
    assert instance == application.generate_question(
        validated, domain=BiologyDomain(), seed=7
    )
