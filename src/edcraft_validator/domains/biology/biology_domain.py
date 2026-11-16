"""Biology-domain implementation of the generic domain contract.

The domain builds a candidate from a model proposal, binds its MCP checks,
finalises the checked template, and expands it into a seeded question.
"""

from typing import Any

from fastmcp import FastMCP
from pydantic import BaseModel

from edcraft_validator.application.difficulty_rubrics import (
    register_difficulty_rubric,
)
from edcraft_validator.artifact_contracts import ValidatedTemplateArtifact
from edcraft_validator.domains.biology.biology_schemas import (
    BiologyQuestionInstance,
    BiologyTemplateCandidate,
    BiologyTemplateContent,
    BiologyTemplateRequest,
    BiologyValidationSummary,
    MonohybridTemplateSpec,
    ValidatedBiologyTemplate,
)
from edcraft_validator.domains.biology.biology_types import (
    BIOLOGY_CROSS_TOOL,
    BIOLOGY_FIDELITY_TOOL,
    BIOLOGY_OPTIONS_TOOL,
    MAX_DISTRACTORS,
    MIN_DISTRACTORS,
)
from edcraft_validator.domains.biology.candidate_builder import (
    build_biology_candidate,
    template_sha256,
)
from edcraft_validator.domains.biology.difficulty import (
    BIOLOGY_DIFFICULTY_RUBRIC_ID,
    blinded_biology_template_payload,
    load_biology_difficulty_rubric,
)
from edcraft_validator.domains.biology.prompt_builder import (
    build_biology_generation_request,
)
from edcraft_validator.domains.biology.question_generator import (
    generate_biology_question,
    render_text,
)
from edcraft_validator.domains.biology.relevance import template_relevance_text
from edcraft_validator.domains.domain_support import (
    ReviewTemplateView,
    build_review_view,
    require_checked,
    require_type,
    save_checked_evidence,
)
from edcraft_validator.llm.llm_contracts import (
    PlannedGenerationResponse,
    StructuredGenerationRequest,
)
from edcraft_validator.mcp.biology_tools import register_biology_tools
from edcraft_validator.mcp.tool_dependencies import ToolDependencies
from edcraft_validator.validation.check_contracts import ToolEvidence
from edcraft_validator.validation.check_names import (
    TEMPLATE_DIFFICULTY_CAPABILITY,
    TEMPLATE_DIFFICULTY_CHECK,
    TEMPLATE_RELEVANCE_CAPABILITY,
    TEMPLATE_RELEVANCE_CHECK,
)
from edcraft_validator.validation.property_summary import property_details


class BiologyDomain:
    """Prompting, validation, and expansion for monohybrid biology templates."""

    name = "biology"
    request_model = BiologyTemplateRequest
    candidate_model = BiologyTemplateCandidate
    validated_model = ValidatedBiologyTemplate
    question_model = BiologyQuestionInstance
    template_language = None
    capabilities = frozenset(
        {TEMPLATE_DIFFICULTY_CAPABILITY, TEMPLATE_RELEVANCE_CAPABILITY}
    )

    def register_tools(self, server: FastMCP, dependencies: ToolDependencies) -> None:
        """Register the biology domain's authoritative and advisory tools."""
        register_difficulty_rubric(load_biology_difficulty_rubric())
        register_biology_tools(
            server,
            property_settings=dependencies.property_settings,
            fidelity_provider_factory=dependencies.fidelity_provider_factory,
            fidelity_timeout_seconds=dependencies.fidelity_timeout_seconds,
        )

    def review_view(
        self, artifact: ValidatedTemplateArtifact
    ) -> ReviewTemplateView | None:
        return build_review_view(artifact, language=self.template_language)

    def generation_request(
        self, request: BaseModel
    ) -> StructuredGenerationRequest[PlannedGenerationResponse[BiologyTemplateContent]]:
        typed_request = require_type(request, BiologyTemplateRequest)
        return build_biology_generation_request(typed_request)

    def build_candidate(
        self, request: BaseModel, proposal: BaseModel
    ) -> BiologyTemplateCandidate:
        return build_biology_candidate(
            require_type(request, BiologyTemplateRequest),
            require_type(proposal, BiologyTemplateContent),
        )

    def tool_bindings(
        self, request: BaseModel, candidate: BaseModel, tool_name: str
    ) -> dict[str, Any]:
        """Application-owned values never come from model tool arguments."""
        typed_candidate = require_type(candidate, BiologyTemplateCandidate)
        template = typed_candidate.item
        if tool_name == TEMPLATE_RELEVANCE_CHECK:
            return {
                "author_request": require_type(request, BiologyTemplateRequest).prompt,
                "question_text": template_relevance_text(typed_candidate),
                "subject_sha256": template_sha256(typed_candidate),
            }
        if tool_name == TEMPLATE_DIFFICULTY_CHECK:
            return {
                "rubric_id": BIOLOGY_DIFFICULTY_RUBRIC_ID,
                "question_payload": blinded_biology_template_payload(typed_candidate),
                "distractor_count": len(template.distractors),
                "requested_difficulty": typed_candidate.difficulty,
                "subject_sha256": template_sha256(typed_candidate),
            }
        if tool_name in {BIOLOGY_CROSS_TOOL, BIOLOGY_OPTIONS_TOOL}:
            return {"template": template.model_dump(mode="json")}
        if tool_name == BIOLOGY_FIDELITY_TOOL:
            # One representative variant is the first combination in declaration
            # order. Anchors read the authored template, so the subject keeps it
            # and the rendered text is passed separately.
            values = {
                parameter.name: parameter.values[0] for parameter in template.parameters
            }
            return {
                "subject": {
                    "template": template.model_dump(mode="json"),
                    "parameters": values,
                },
                "text": render_text(template, values),
            }
        return {"candidate": typed_candidate.model_dump(mode="json")}

    def distractor_count(self, candidate: BaseModel) -> int:
        template = require_type(candidate, BiologyTemplateCandidate).item
        return len(template.distractors)

    def required_checks(self, candidate: BaseModel) -> frozenset[str]:
        """All biology checks always run: the text is always prose."""
        require_type(candidate, BiologyTemplateCandidate)
        return frozenset(
            {BIOLOGY_CROSS_TOOL, BIOLOGY_OPTIONS_TOOL, BIOLOGY_FIDELITY_TOOL}
        )

    def finalize_checked_template(
        self,
        candidate: BaseModel,
        evidence: list[ToolEvidence],
        *,
        advisory_checks: frozenset[str],
    ) -> ValidatedBiologyTemplate:
        """Package the checks' evidence without running them again."""
        template = require_type(candidate, BiologyTemplateCandidate)
        template_spec = template.item

        require_checked(
            evidence,
            required=self.required_checks(template),
            advisory_checks=advisory_checks,
        )
        _require_distractor_count(template_spec)

        cross_evidence = _cross_evidence(evidence)
        checked = _checked_property_details(cross_evidence)
        saved_evidence = [
            save_checked_evidence(
                item, template_sha256(template), advisory_checks=advisory_checks
            )
            for item in evidence
        ]

        summary = BiologyValidationSummary(
            **checked,
            evidence=saved_evidence,
        )

        return ValidatedBiologyTemplate(template=template, validation=summary)

    def checked_tool_bindings(
        self,
        request: BaseModel,
        candidate: BaseModel,
        tool_name: str,
        evidence: list[ToolEvidence],
    ) -> dict[str, Any]:
        """Checking never rewrites a biology template, so the candidate is bound."""
        return self.tool_bindings(request, candidate, tool_name)

    def generate_question(
        self, validated: BaseModel, *, seed: int
    ) -> BiologyQuestionInstance:
        return generate_biology_question(
            require_type(validated, ValidatedBiologyTemplate), seed
        )


def _require_distractor_count(template: MonohybridTemplateSpec) -> None:
    """Keep the option count within the range the artifact format allows."""
    count = len(template.distractors)
    if count < MIN_DISTRACTORS:
        raise ValueError("Biology templates require at least one distractor")
    if count > MAX_DISTRACTORS:
        raise ValueError(
            f"Biology templates allow at most {MAX_DISTRACTORS} distractors"
        )


def _cross_evidence(evidence: list[ToolEvidence]) -> ToolEvidence:
    return next(item for item in evidence if item.tool == BIOLOGY_CROSS_TOOL)


def _checked_property_details(cross_evidence: ToolEvidence) -> dict[str, Any]:
    """Refuse a pass that sampled no parameter combinations."""
    checked = property_details(cross_evidence.details)
    if checked["examples_checked"] < 1:
        raise ValueError("Biology validation checked no parameter combinations")
    return checked
