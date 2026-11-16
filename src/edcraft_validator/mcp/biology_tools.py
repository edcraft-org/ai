"""Biology-domain validation and advisory tools for the authoring flow.

The tools treat a model proposal as an untrusted candidate and run exact,
fidelity and advisory checks through MCP before the application finalises it.
"""

from __future__ import annotations

import time
from functools import partial
from typing import Annotated, Any, Literal

from fastmcp import FastMCP
from pydantic import BaseModel, ConfigDict, Field

from edcraft_validator.application.fidelity.contracts import FidelityReport
from edcraft_validator.application.fidelity.engine import verify_text_fidelity
from edcraft_validator.domains.biology.biology_schemas import (
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.biology.biology_types import (
    BIOLOGY_CROSS_TOOL,
    BIOLOGY_FIDELITY_TOOL,
    BIOLOGY_OPTIONS_TOOL,
    BIOLOGY_TOOL_VERSION,
)
from edcraft_validator.domains.biology.checking import CheckReport, check_template
from edcraft_validator.domains.biology.cross import BiologyCheckError
from edcraft_validator.domains.biology.fidelity import (
    BiologyFidelitySubject,
    biology_fidelity_plugin,
)
from edcraft_validator.domains.biology.question_generator import render_text
from edcraft_validator.llm.judge_configuration import (
    configured_judge_provider,
    load_judge_settings,
)
from edcraft_validator.llm.judging import JudgeProviderFactory
from edcraft_validator.validation.check_contracts import ToolEvidence, ToolFinding
from edcraft_validator.validation.property_checks import PropertyCheckSettings


class BiologyFidelityRequest(BaseModel):
    """Blind parse-back check for one concrete monohybrid variant."""

    model_config = ConfigDict(extra="forbid", strict=True)

    subject: BiologyFidelitySubject | None = None
    text: str | None = Field(default=None, min_length=1, max_length=4000)
    timeout_seconds: float = Field(default=60.0, gt=0, le=310)


def register_biology_tools(
    server: FastMCP,
    *,
    property_settings: PropertyCheckSettings | None = None,
    fidelity_provider_factory: JudgeProviderFactory | None = None,
    fidelity_timeout_seconds: float = 60.0,
) -> None:
    """Register the biology-domain validation and advisory catalogue."""
    if fidelity_timeout_seconds <= 0:
        raise ValueError("fidelity timeout must be positive")

    selected_provider = fidelity_provider_factory
    if selected_provider is None:
        settings = load_judge_settings()
        selected_provider = partial(configured_judge_provider, settings)

    @server.tool(
        name=BIOLOGY_CROSS_TOOL,
        version=BIOLOGY_TOOL_VERSION,
        tags={"domain:biology", "validation:cross"},
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        description=(
            "Check a monohybrid biology template's cross exactly. The engine "
            "derives each variant's gametes, Punnett square, genotype and "
            "phenotype distributions and key, then compares every claimed "
            "example. It decides correctness only; options and text are separate "
            "checks. Returns passed, failed, or an execution error."
        ),
    )
    async def biology_verify_cross(
        template: MonohybridTemplateSpec | None = None,
    ) -> ToolEvidence:
        return verify_cross(template, settings=property_settings)

    @server.tool(
        name=BIOLOGY_OPTIONS_TOOL,
        version=BIOLOGY_TOOL_VERSION,
        tags={"domain:biology", "validation:options"},
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": False,
        },
        description=(
            "Check a biology template's MCQ options exactly. Every distractor "
            "rule must apply, stay in range, differ from the key and differ from "
            "every other option for every sampled parameter combination. Any "
            "failure blocks approval."
        ),
    )
    async def biology_validate_options(
        template: MonohybridTemplateSpec | None = None,
    ) -> ToolEvidence:
        return validate_options(template, settings=property_settings)

    @server.tool(
        name=BIOLOGY_FIDELITY_TOOL,
        version=BIOLOGY_TOOL_VERSION,
        tags={"domain:biology", "validation:fidelity"},
        annotations={
            "readOnlyHint": True,
            "destructiveHint": False,
            "idempotentHint": True,
            "openWorldHint": True,
        },
        description=(
            "Run the independent NL-fidelity gate for one concrete biology "
            "variant. Deterministic anchors reject literals, digits, zygosity "
            "words and real organisms; then a blind parse-back model reconstructs "
            "the cross without seeing the template. A mismatch quarantines the "
            "item and judge failures are inconclusive, never approved."
        ),
    )
    async def biology_verify_text_fidelity(
        subject: BiologyFidelitySubject | None = None,
        text: Annotated[str | None, Field(min_length=1, max_length=4000)] = None,
        timeout_seconds: Annotated[float, Field(gt=0, le=310)] = 60.0,
    ) -> ToolEvidence:
        request = BiologyFidelityRequest(
            subject=subject,
            text=text,
            timeout_seconds=timeout_seconds,
        )
        return await verify_text_fidelity_tool(
            request,
            provider_factory=selected_provider,
            timeout_seconds=min(request.timeout_seconds, fidelity_timeout_seconds),
        )


def verify_cross(
    template: MonohybridTemplateSpec | None,
    *,
    settings: PropertyCheckSettings | None = None,
) -> ToolEvidence:
    return _run_report(BIOLOGY_CROSS_TOOL, template, settings, aspect="cross")


def validate_options(
    template: MonohybridTemplateSpec | None,
    *,
    settings: PropertyCheckSettings | None = None,
) -> ToolEvidence:
    return _run_report(BIOLOGY_OPTIONS_TOOL, template, settings, aspect="options")


def _run_report(
    name: str,
    template: MonohybridTemplateSpec | None,
    settings: PropertyCheckSettings | None,
    *,
    aspect: Literal["cross", "options"],
) -> ToolEvidence:
    started = time.perf_counter()
    if template is None:
        return _missing_subject(name, "template")

    try:
        report = check_template(template, settings, aspect=aspect)
    except Exception as exc:  # noqa: BLE001 - the tool boundary reports failures
        return _check_error(name, exc, started)

    return ToolEvidence(
        tool=name,
        version=BIOLOGY_TOOL_VERSION,
        status=report.status,
        findings=report.findings,
        details=_report_details(report, settings),
        duration_ms=_elapsed_ms(started),
    )


def _report_details(
    report: CheckReport, settings: PropertyCheckSettings | None
) -> dict[str, Any]:
    details = dict(report.details)
    _ensure_property_fields(details, settings)
    details["biology_status"] = report.status
    details["routes_to_review"] = report.status != "passed"
    details["findings"] = [
        finding.model_dump(mode="json") for finding in report.findings
    ]
    return details


def _ensure_property_fields(
    details: dict[str, Any], settings: PropertyCheckSettings | None
) -> None:
    """Early template failures report no sampled coverage; keep the shape."""
    if "checking_mode" in details:
        return
    effective = settings or PropertyCheckSettings()
    details.update(
        checking_mode="property_based",
        examples_checked=0,
        execution_calls=0,
        max_examples=effective.max_examples,
        max_execution_calls=effective.max_execution_calls,
        timeout_seconds=effective.timeout_seconds,
        seed=effective.seed,
        whole_domain=False,
        declared_domain_size=None,
    )


def _check_error(name: str, exc: Exception, started: float) -> ToolEvidence:
    """Report an internal failure without leaking its message."""
    return ToolEvidence(
        tool=name,
        version=BIOLOGY_TOOL_VERSION,
        status="error",
        findings=[
            ToolFinding(
                code="BIOLOGY_CHECK_ERROR",
                message=f"biology check failed with {type(exc).__name__}",
            )
        ],
        duration_ms=_elapsed_ms(started),
    )


async def verify_text_fidelity_tool(
    request: BiologyFidelityRequest,
    *,
    provider_factory: JudgeProviderFactory,
    timeout_seconds: float,
) -> ToolEvidence:
    started = time.perf_counter()
    subject = request.subject
    if subject is None:
        return _missing_subject(BIOLOGY_FIDELITY_TOOL, "subject")

    text = request.text
    if text is None:
        try:
            text = render_text(subject.template, subject.parameters)
        except BiologyCheckError as exc:
            return _fidelity_error(exc, started)

    try:
        report = await verify_text_fidelity(
            biology_fidelity_plugin(),
            subject,
            text,
            provider_factory=provider_factory,
            timeout_seconds=timeout_seconds,
        )
    except Exception as exc:  # noqa: BLE001 - the tool boundary reports failures
        return _fidelity_error(exc, started)

    status, findings = _fidelity_outcome(report)
    return _fidelity_evidence(report, status, findings, started)


def _missing_subject(name: str, expected: str) -> ToolEvidence:
    return ToolEvidence(
        tool=name,
        version=BIOLOGY_TOOL_VERSION,
        status="error",
        findings=[
            ToolFinding(
                code="NO_SUBJECT",
                message=f"validation requires {expected}",
            )
        ],
    )


def _fidelity_error(exc: Exception, started: float) -> ToolEvidence:
    """Report an execution failure without leaking its message."""
    return ToolEvidence(
        tool=BIOLOGY_FIDELITY_TOOL,
        version=BIOLOGY_TOOL_VERSION,
        status="error",
        findings=[
            ToolFinding(
                code="FIDELITY_EXECUTION_ERROR",
                message=f"fidelity check failed with {type(exc).__name__}",
            )
        ],
        duration_ms=_elapsed_ms(started),
    )


def _fidelity_outcome(
    report: FidelityReport,
) -> tuple[Literal["passed", "failed"], list[ToolFinding]]:
    """Map a fidelity verdict onto the tool's status and findings."""
    if report.status == "passed":
        return "passed", []

    code = (
        "FIDELITY_INCONCLUSIVE"
        if report.status == "inconclusive"
        else "FIDELITY_MISMATCH"
    )
    reasons = report.verdict.reasons or ["fidelity check did not pass"]
    return "failed", [ToolFinding(code=code, message=reason) for reason in reasons]


def _fidelity_evidence(
    report: FidelityReport,
    status: Literal["passed", "failed"],
    findings: list[ToolFinding],
    started: float,
) -> ToolEvidence:
    return ToolEvidence(
        tool=BIOLOGY_FIDELITY_TOOL,
        version=BIOLOGY_TOOL_VERSION,
        status=status,
        findings=findings,
        details={
            **report.model_dump(mode="json"),
            "routes_to_review": report.status != "passed",
        },
        duration_ms=_elapsed_ms(started),
    )


def _elapsed_ms(started: float) -> float:
    return (time.perf_counter() - started) * 1000
