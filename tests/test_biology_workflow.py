"""End-to-end biology authoring through the generic template application."""

from __future__ import annotations

from typing import Any

import pytest
from authoring_helpers import RequestPendingTools
from biology_helpers import (
    conditional_count_template,
    first_parameters,
    matching_reconstruction,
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
from edcraft_validator.llm.llm_contracts import StructuredGenerationRequest
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server
from tests.test_code_relevance import Decisions


class StubBiologyFidelityProvider:
    provider, model = "scripted", "blind-parser"

    def __init__(self, response: Any) -> None:
        self.response = response

    def generation_settings(self) -> dict[str, Any]:
        return {"mode": "scripted"}

    def generate(self, request: StructuredGenerationRequest[Any]) -> Any:
        return request.response_model.model_validate(self.response.model_dump())


@pytest.fixture(autouse=True)
def _isolate_fidelity_cache() -> None:
    """Start without a blind parse cached by another test."""
    default_cache().clear()


def test_biology_authoring_and_question_generation_round_trip(
    monkeypatch,
) -> None:
    item = MonohybridTemplateSpec.model_validate(conditional_count_template())
    proposal = BiologyTemplateContent(item=item)
    parameters = first_parameters(item)
    reconstruction = matching_reconstruction(item, parameters)
    offered: list[str] = []

    class StubProvider(RequestPendingTools):
        provider = "stub"
        model = "stub-model"

        def generate(self, request):
            offered.extend(request.offered_tool_names)
            return request.response_model.model_validate(
                {
                    "proposal": proposal.model_dump(mode="json"),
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
        return StubBiologyFidelityProvider(reconstruction)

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

    validated = application.create_validated_template(
        request,
        domain=BiologyDomain(),
        provider=StubProvider(),
    )

    instance = application.generate_question(validated, domain=BiologyDomain(), seed=7)

    assert {BIOLOGY_CROSS_TOOL, BIOLOGY_OPTIONS_TOOL, BIOLOGY_FIDELITY_TOOL} <= set(
        offered
    )
    assert validated.template.template_id.startswith("biology.easy.")
    assert validated.authoring.domain == "biology"
    assert validated.authoring.provider == "stub"
    assert len(validated.template.item.distractors) == 3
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
