"""Biology NL-fidelity anchors, blind parse-back and tool mapping."""

from __future__ import annotations

from typing import Any

import pytest
from biology_helpers import (
    conditional_count_item,
    first_parameters,
    matching_reconstruction,
    simple_probability_item,
)
from pydantic import BaseModel

from edcraft_validator.application.fidelity.engine import (
    FidelityCache,
    default_cache,
    verify_text_fidelity,
)
from edcraft_validator.domains.biology.biology_schemas import (
    MonohybridTemplateSpec,
    TextSpec,
)
from edcraft_validator.domains.biology.fidelity import (
    PROMPT_VERSION,
    BiologyFidelitySubject,
    biology_fidelity_plugin,
)
from edcraft_validator.domains.biology.question_generator import render_text
from edcraft_validator.llm.llm_contracts import StructuredGenerationRequest
from edcraft_validator.llm.usage import TokenUsage
from edcraft_validator.mcp import biology_tools
from edcraft_validator.mcp.biology_tools import (
    BiologyFidelityRequest,
    verify_text_fidelity_tool,
)

PLUGIN = biology_fidelity_plugin()
ITEM = conditional_count_item()
PARAMETERS = first_parameters(ITEM)
SUBJECT = BiologyFidelitySubject(template=ITEM, parameters=PARAMETERS)
TEXT = render_text(ITEM, PARAMETERS)


class FakeFidelityProvider:
    provider = "scripted"
    model = "blind-parser"

    def __init__(self, response: Any) -> None:
        self.response = response
        self.calls = 0

    def generation_settings(self) -> dict[str, Any]:
        return {"mode": "scripted"}

    def generate(self, request: StructuredGenerationRequest[Any]) -> Any:
        self.calls += 1
        self.last_usage = TokenUsage(input_tokens=11, output_tokens=3)
        if isinstance(self.response, Exception):
            raise self.response
        if isinstance(self.response, BaseModel):
            return request.response_model.model_validate(self.response.model_dump())
        return self.response


async def _verify(
    subject: BiologyFidelitySubject,
    response: Any,
    *,
    cache: FidelityCache | None = None,
) -> tuple[Any, FakeFidelityProvider]:
    fake = FakeFidelityProvider(response)
    report = await verify_text_fidelity(
        PLUGIN,
        subject,
        render_text(subject.template, subject.parameters),
        provider_factory=lambda: fake,
        cache=cache if cache is not None else FidelityCache(),
    )
    return report, fake


def _subject_with_text(text: str) -> BiologyFidelitySubject:
    item = ITEM.model_copy(update={"text": TextSpec(template=text)})
    return BiologyFidelitySubject(template=item, parameters=PARAMETERS)


def _anchor_verdict(text: str) -> Any:
    subject = _subject_with_text(text)
    try:
        rendered = render_text(subject.template, subject.parameters)
    except Exception:  # noqa: BLE001 - an unrenderable text is checked as is
        rendered = text
    return PLUGIN.check_anchors(subject, rendered)


def _different_parent_item() -> MonohybridTemplateSpec:
    data = simple_probability_item().model_dump(mode="json")
    data["parameters"][1]["values"] = ["pp"]
    data["text"]["template"] = (
        "In {organism}, {dominant_phenotype} {trait} is dominant over "
        "{recessive_phenotype}. A {parent1} plant is crossed with a {parent2} "
        "plant. What is the probability that an offspring has genotype "
        "{target}?"
    )
    return MonohybridTemplateSpec.model_validate(data)


def test_matching_subject_passes_every_anchor() -> None:
    verdict = PLUGIN.check_anchors(SUBJECT, TEXT)

    assert verdict.status == "passed"
    assert verdict.evidence["parameter_placeholders"] == [
        "n",
        "parent1",
        "parent2",
        "target",
    ]
    assert verdict.evidence["given_placeholder_expected"] is True


@pytest.mark.parametrize(
    ("suffix", "expected"),
    [
        (" The parent Pp is used.", "literal genotype"),
        (" 2 plants are used.", "digits"),
        (" A heterozygous plant is used.", "zygosity word"),
        (" This is X-linked.", "unsupported inheritance"),
        (" This pea plant is used.", "real-organism term"),
    ],
)
def test_anchor_rules_reject_literal_facts(suffix: str, expected: str) -> None:
    verdict = _anchor_verdict(ITEM.text.template + suffix)

    assert verdict.status == "failed"
    assert any(expected in reason for reason in verdict.reasons)


def test_every_parameter_needs_a_placeholder() -> None:
    verdict = _anchor_verdict(ITEM.text.template.replace("{target}", "the target"))

    assert verdict.status == "failed"
    assert any(
        "missing parameter placeholders: target" in reason for reason in verdict.reasons
    )


def test_unknown_placeholder_is_rejected() -> None:
    verdict = _anchor_verdict(ITEM.text.template + " {mystery}")

    assert verdict.status == "failed"
    assert any("unknown placeholders: mystery" in reason for reason in verdict.reasons)


def test_given_placeholder_without_a_given_phenotype_is_rejected() -> None:
    item = simple_probability_item()
    subject = BiologyFidelitySubject(
        template=item.model_copy(
            update={
                "text": TextSpec(template=item.text.template + " {given_phenotype}")
            }
        ),
        parameters=first_parameters(item),
    )

    verdict = PLUGIN.check_anchors(subject, "")

    assert verdict.status == "failed"
    assert any("has no given phenotype" in reason for reason in verdict.reasons)


def test_given_phenotype_must_appear_when_the_question_conditions() -> None:
    verdict = _anchor_verdict(ITEM.text.template.replace("{given_phenotype}", "purple"))

    assert verdict.status == "failed"
    assert any(
        "no {given_phenotype} placeholder" in reason for reason in verdict.reasons
    )


async def test_matching_reconstruction_passes() -> None:
    report, fake = await _verify(SUBJECT, matching_reconstruction(ITEM, PARAMETERS))

    assert report.status == "passed"
    assert fake.calls == 1
    assert report.provider == "scripted"
    assert report.model == "blind-parser"
    assert report.prompt_version == PROMPT_VERSION


async def test_swapped_parents_are_equivalent() -> None:
    item = _different_parent_item()
    parameters = {"parent1": "Pp", "parent2": "pp", "target": "Pp"}
    subject = BiologyFidelitySubject(template=item, parameters=parameters)
    reconstruction = matching_reconstruction(item, parameters).model_copy(
        update={"parent1_genotype": "pp", "parent2_genotype": "Pp"}
    )

    report, _ = await _verify(subject, reconstruction)

    assert report.status == "passed"


async def test_different_parents_fail() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"parent1_genotype": "PP"}
    )

    report, fake = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert fake.calls == 1
    assert any("parents are" in reason for reason in report.verdict.reasons)


async def test_wrong_given_phenotype_fails() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"given_phenotype": "white"}
    )

    report, _ = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert any("given phenotype" in reason for reason in report.verdict.reasons)


async def test_incomplete_dominance_fails() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"dominance": "incomplete"}
    )

    report, _ = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert any("dominance" in reason for reason in report.verdict.reasons)


async def test_two_genes_fail() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"gene_count": 2}
    )

    report, _ = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert any("gene count" in reason for reason in report.verdict.reasons)


async def test_ambiguous_reconstruction_is_inconclusive() -> None:
    reason = "The text does not say whether the count is 30 or 60."
    report, fake = await _verify(
        SUBJECT,
        matching_reconstruction(ITEM, PARAMETERS).model_copy(
            update={"ambiguous": True, "ambiguities": [reason]}
        ),
    )

    assert report.status == "inconclusive"
    assert fake.calls == 1
    assert report.verdict.reasons == [reason]


async def test_inconclusive_parse_is_a_failed_tool_result() -> None:
    default_cache().clear()
    response = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"ambiguous": True, "ambiguities": ["two readings"]}
    )

    evidence = await verify_text_fidelity_tool(
        BiologyFidelityRequest(subject=SUBJECT, text=TEXT, timeout_seconds=10),
        provider_factory=lambda: FakeFidelityProvider(response),
        timeout_seconds=10,
    )

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "FIDELITY_INCONCLUSIVE"
    assert evidence.details["routes_to_review"] is True


async def test_provider_exception_is_a_tool_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail(*args: object, **kwargs: object) -> Any:
        raise RuntimeError("provider exploded")

    monkeypatch.setattr(biology_tools, "verify_text_fidelity", fail)

    evidence = await verify_text_fidelity_tool(
        BiologyFidelityRequest(subject=SUBJECT, text=TEXT),
        provider_factory=lambda: FakeFidelityProvider(
            matching_reconstruction(ITEM, PARAMETERS)
        ),
        timeout_seconds=10,
    )

    assert evidence.status == "error"
    assert evidence.findings[0].code == "FIDELITY_EXECUTION_ERROR"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("organism", "a heterozygous glimmerwort"),
        ("organism", "a glimmerwort with 2 parents"),
        ("trait", "Pp petal colour"),
        ("trait", "x-linked petal colour"),
    ],
)
def test_free_text_fields_obey_the_literal_rules(field: str, value: str) -> None:
    # Organism and trait reach the learner through placeholders, so a literal
    # genotype, digit or zygosity word there must fail exactly as in the text.
    item = ITEM.model_copy(update={field: value})
    subject = BiologyFidelitySubject(template=item, parameters=PARAMETERS)
    verdict = PLUGIN.check_anchors(subject, render_text(item, PARAMETERS))
    assert verdict.status == "failed"
    assert any(reason.startswith(field) for reason in verdict.reasons)


def test_checked_text_must_be_the_rendered_variant() -> None:
    verdict = PLUGIN.check_anchors(SUBJECT, TEXT + " Assume the parents are PP.")
    assert verdict.status == "failed"
    assert "not the rendering" in " ".join(verdict.reasons)


def test_subject_parameters_must_be_declared() -> None:
    parameters = {**PARAMETERS, "n": "95"}
    subject = BiologyFidelitySubject(template=ITEM, parameters=parameters)
    verdict = PLUGIN.check_anchors(subject, render_text(ITEM, parameters))
    assert verdict.status == "failed"
    assert "not a declared combination" in " ".join(verdict.reasons)
