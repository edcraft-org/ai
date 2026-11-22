"""Code-domain implementation of the generic domain contract.

The domain builds a candidate from a model proposal, binds its MCP checks,
finalises the checked template, and expands it into a seeded question.
"""

from __future__ import annotations

from fastmcp import FastMCP
from pydantic import BaseModel

from edcraft_validator.application.difficulty_rubrics import (
    register_difficulty_rubric,
)
from edcraft_validator.artifact_contracts import ValidatedTemplateArtifact
from edcraft_validator.domains.code.candidate_builder import (
    build_code_candidate,
    template_sha256,
)
from edcraft_validator.domains.code.code_schemas import (
    CodeQuestionInstance,
    CodeTemplateCandidate,
    CodeTemplateContent,
    CodeTemplateRequest,
    DistractorRecipe,
    TemplateValidationSummary,
    ValidatedCodeTemplate,
)
from edcraft_validator.domains.code.code_types import MIN_DISTRACTORS
from edcraft_validator.domains.code.difficulty import (
    CODE_DIFFICULTY_RUBRIC_ID,
    load_code_difficulty_rubric,
)
from edcraft_validator.domains.code.h2_python import (
    require_python_task,
    require_supported_python_task,
)
from edcraft_validator.domains.code.h2_trace_contracts import (
    TRACE_FORMAT,
    MergeProposal,
    QueueProposal,
)
from edcraft_validator.domains.code.h2_trace_domain import (
    H2ComputingTraceDomain,
    register_h2_trace_check,
)
from edcraft_validator.domains.code.prompt_builder import (
    build_code_generation_request,
)
from edcraft_validator.domains.code.proposal_response import UnsupportedComputingTask
from edcraft_validator.domains.code.question_generator import generate_code_question
from edcraft_validator.domains.code.relevance import template_relevance_text
from edcraft_validator.domains.code.template_difficulty import (
    blinded_template_payload,
)
from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
from edcraft_validator.domains.domain_support import (
    ReviewTemplateView,
    build_review_view,
    require_checked,
    require_type,
    save_checked_evidence,
)
from edcraft_validator.domains.h2.difficulty import h2_difficulty_rubric
from edcraft_validator.domains.h2.domain import (
    H2Domain,
    H2SyllabusModes,
    is_h2_request,
    requires_student_submission,
)
from edcraft_validator.llm.llm_contracts import (
    StructuredGenerationRequest,
)
from edcraft_validator.mcp.code_tools import register_code_validation_tools
from edcraft_validator.mcp.tool_dependencies import ToolDependencies
from edcraft_validator.validation.check_contracts import ToolEvidence
from edcraft_validator.validation.check_names import (
    TEMPLATE_DIFFICULTY_CAPABILITY,
    TEMPLATE_DIFFICULTY_CHECK,
    TEMPLATE_RELEVANCE_CAPABILITY,
    TEMPLATE_RELEVANCE_CHECK,
)
from edcraft_validator.validation.distractor_pool import (
    SURPLUS_RECIPES,
    DistractorPoolError,
)
from edcraft_validator.validation.property_summary import property_details
from edcraft_validator.validation.validation_contracts import ValidationEvidence

SEMANTIC_CHECK = "code_validate_answers_and_distractors"


class CodeDomain(H2SyllabusModes):
    """Prompting, validation, and expansion for code templates."""

    name = "code"
    request_model = CodeTemplateRequest
    candidate_model = CodeTemplateCandidate
    validated_model = ValidatedCodeTemplate
    question_model = CodeQuestionInstance
    template_language = "python"
    capabilities = frozenset(
        {TEMPLATE_DIFFICULTY_CAPABILITY, TEMPLATE_RELEVANCE_CAPABILITY}
    )

    def for_proposal(self, proposal: BaseModel) -> CodeDomain | H2ComputingTraceDomain:
        """Bind the authored representation to its independent verifier."""
        if isinstance(proposal, (QueueProposal, MergeProposal)):
            return H2ComputingTraceDomain(proposal.kind)
        return self

    def for_saved_format(
        self, version: str | None
    ) -> CodeDomain | H2ComputingTraceDomain | H2Domain:
        if version == TRACE_FORMAT:
            return H2ComputingTraceDomain()
        return super().for_saved_format(version)

    def register_tools(self, server: FastMCP, dependencies: ToolDependencies) -> None:
        """Register the code domain's authoritative and advisory tools."""
        register_difficulty_rubric(load_code_difficulty_rubric())
        register_difficulty_rubric(h2_difficulty_rubric("code"))
        register_h2_trace_check(server)
        register_code_validation_tools(
            server,
            execution_tool=dependencies.execution_tool,
            timeout_seconds=dependencies.code_execution_timeout_seconds,
            property_settings=dependencies.property_settings,
        )

    def review_view(
        self, artifact: ValidatedTemplateArtifact
    ) -> ReviewTemplateView | None:
        return build_review_view(artifact, language=self.template_language)

    def generation_request(self, request: BaseModel) -> StructuredGenerationRequest:
        typed_request = require_type(request, CodeTemplateRequest)
        h2 = is_h2_request(typed_request.prompt)
        if requires_student_submission(typed_request.prompt):
            raise UnsupportedAuthoringRequest(
                "This checker supports bounded Python multiple-choice traces. "
                "Assessing a student's own work requires a submission checker."
            )
        require_supported_python_task(typed_request.prompt)
        return build_code_generation_request(typed_request, h2=h2)

    def build_candidate(
        self, request: BaseModel, proposal: BaseModel
    ) -> CodeTemplateCandidate:
        if isinstance(proposal, UnsupportedComputingTask):
            raise UnsupportedAuthoringRequest(proposal.unsupported)
        typed_request = require_type(request, CodeTemplateRequest)
        content = require_type(proposal, CodeTemplateContent)
        h2 = is_h2_request(typed_request.prompt)
        require_python_task(typed_request, content, h2=h2)
        if len(content.distractors) != typed_request.num_distractors + SURPLUS_RECIPES:
            raise DistractorPoolError(
                "Author the requested number of distractors plus three reserves."
            )
        return build_code_candidate(
            typed_request,
            content,
        )

    def tool_bindings(self, request, candidate, tool_name):
        """Application-owned values never come from model tool arguments."""
        typed_candidate = require_type(candidate, CodeTemplateCandidate)
        if tool_name == TEMPLATE_RELEVANCE_CHECK:
            return {
                "author_request": require_type(request, CodeTemplateRequest).prompt,
                "question_text": template_relevance_text(typed_candidate),
                "subject_sha256": template_sha256(typed_candidate),
            }

        if tool_name == TEMPLATE_DIFFICULTY_CHECK:
            return {
                "rubric_id": CODE_DIFFICULTY_RUBRIC_ID,
                "question_payload": blinded_template_payload(typed_candidate),
                "distractor_count": len(typed_candidate.distractors),
                "requested_difficulty": typed_candidate.difficulty,
                "subject_sha256": template_sha256(typed_candidate),
            }

        bindings = {"candidate": typed_candidate.model_dump(mode="json")}
        if tool_name == SEMANTIC_CHECK:
            bindings["required_distractors"] = require_type(
                request, CodeTemplateRequest
            ).num_distractors
        return bindings

    def distractor_count(self, candidate: BaseModel) -> int:
        return len(require_type(candidate, CodeTemplateCandidate).distractors)

    def required_checks(self, candidate: BaseModel) -> frozenset[str]:
        """Only this check yields the execution-derived answers a template needs."""
        return frozenset({SEMANTIC_CHECK})

    def finalize_checked_template(
        self,
        candidate: BaseModel,
        evidence: list[ToolEvidence],
        *,
        advisory_checks: frozenset[str],
    ) -> ValidatedCodeTemplate:
        """Package actual MCP outputs without re-execution or answer repair."""
        template = require_type(candidate, CodeTemplateCandidate)
        require_checked(
            evidence,
            required=self.required_checks(template),
            advisory_checks=advisory_checks,
        )

        semantic = next(item for item in evidence if item.tool == SEMANTIC_CHECK)
        reusable = _reusable_checked_template(template, semantic)
        saved_evidence = [
            save_checked_evidence(
                item, template_sha256(reusable), advisory_checks=advisory_checks
            )
            for item in evidence
        ]

        return ValidatedCodeTemplate(
            template=reusable,
            validation=_validation_summary(semantic, saved_evidence),
        )

    def checked_tool_bindings(self, request, candidate, tool_name, evidence):
        """Assess exactly the reusable template produced by correctness checks."""
        semantic = [
            item
            for item in evidence
            if item.tool == SEMANTIC_CHECK and item.status == "passed"
        ]

        checked = self.finalize_checked_template(
            candidate, semantic, advisory_checks=frozenset()
        )
        return self.tool_bindings(request, checked.template, tool_name)

    def generate_question(
        self, validated: BaseModel, *, seed: int
    ) -> CodeQuestionInstance:
        return generate_code_question(
            require_type(validated, ValidatedCodeTemplate), seed
        )


def _reusable_checked_template(
    template: CodeTemplateCandidate,
    semantic: ToolEvidence,
) -> CodeTemplateCandidate:
    """Keep only the distractors the semantic check actually accepted."""
    selected = [
        DistractorRecipe.model_validate(item)
        for item in semantic.details["selected_distractors"]
    ]
    if len(selected) < MIN_DISTRACTORS or any(
        recipe not in template.distractors for recipe in selected
    ):
        raise ValueError("Selected distractors are not checked proposal recipes")

    reusable = template.model_copy(
        update={
            "distractors": selected,
        },
        deep=True,
    )
    return CodeTemplateCandidate.model_validate(reusable.model_dump())


def _validation_summary(
    semantic: ToolEvidence,
    saved_evidence: list[ValidationEvidence],
) -> TemplateValidationSummary:
    """Copy the execution coverage onto the saved template."""
    return TemplateValidationSummary.model_validate(
        {**property_details(semantic.details), "evidence": saved_evidence}
    )
