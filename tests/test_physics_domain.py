"""Domain-contract tests for the physics domain."""

from __future__ import annotations

import json
from typing import Any

import pytest
from physics_helpers import SPEC_BUILDERS, mass_spec

from edcraft_validator.domains.physics import correctness
from edcraft_validator.domains.physics.candidate_builder import (
    build_physics_candidate,
    template_sha256,
)
from edcraft_validator.domains.physics.checks import (
    validate_options,
    verify_item,
    verify_text,
)
from edcraft_validator.domains.physics.physics_domain import PhysicsDomain
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsTemplateCandidate,
    PhysicsTemplateContent,
    PhysicsTemplateRequest,
    PhysicsTemplateSpec,
    PhysicsValidationSummary,
    ValidatedPhysicsTemplate,
)
from edcraft_validator.domains.physics.physics_types import (
    PHYSICS_FIDELITY_TOOL,
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
    PHYSICS_TOOL_VERSION,
)
from edcraft_validator.domains.physics.quantities import QUANTITY_UNITS
from edcraft_validator.domains.physics.question_generator import (
    generate_physics_question,
)
from edcraft_validator.domains.physics.relevance import template_relevance_text
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.validation.check_contracts import (
    ToolEvidence,
    ToolFinding,
)
from edcraft_validator.validation.check_names import (
    TEMPLATE_DIFFICULTY_CHECK,
    TEMPLATE_RELEVANCE_CHECK,
)
from edcraft_validator.validation.validation_contracts import ValidationEvidence

_REQUIRED = frozenset(
    {
        PHYSICS_ITEM_TOOL,
        PHYSICS_OPTIONS_TOOL,
        PHYSICS_TEXT_TOOL,
        PHYSICS_FIDELITY_TOOL,
    }
)
_TARGET_QUANTITIES = {
    "acceleration": "acceleration",
    "net_force": "force",
    "mass": "mass",
    "missing_force": "force",
}


def make_request(num_distractors: int = 4) -> PhysicsTemplateRequest:
    return PhysicsTemplateRequest(
        prompt="Author a generic physics multiple-choice template.",
        difficulty="easy",
        num_distractors=num_distractors,
    )


def make_candidate(data: dict[str, Any] | None = None) -> PhysicsTemplateCandidate:
    return PhysicsTemplateCandidate(
        template_id="physics.easy.test",
        difficulty="easy",
        item=PhysicsTemplateSpec.model_validate(
            data if data is not None else SPEC_BUILDERS[0]()
        ),
    )


def make_validated(
    candidate: PhysicsTemplateCandidate | None = None,
) -> ValidatedPhysicsTemplate:
    return ValidatedPhysicsTemplate(
        artifact_id="artifact-1",
        template=candidate or make_candidate(),
        validation=PhysicsValidationSummary(
            examples_checked=4,
            execution_calls=4,
            max_examples=4,
            max_execution_calls=16,
            timeout_seconds=15.0,
            seed=0,
            whole_domain=True,
            declared_domain_size=4,
            evidence=[ValidationEvidence(check=PHYSICS_ITEM_TOOL, status="passed")],
        ),
    )


def checked_evidence(
    candidate: PhysicsTemplateCandidate | None = None,
) -> list[ToolEvidence]:
    spec = (candidate or make_candidate()).item
    return [
        verify_item(spec),
        validate_options(spec),
        verify_text(spec),
        ToolEvidence(
            tool=PHYSICS_FIDELITY_TOOL,
            version=PHYSICS_TOOL_VERSION,
            status="passed",
        ),
    ]


def test_required_checks_are_the_four_physics_tools() -> None:
    assert PhysicsDomain().required_checks(make_candidate()) == _REQUIRED


@pytest.mark.parametrize(
    "tool",
    [
        PHYSICS_ITEM_TOOL,
        PHYSICS_OPTIONS_TOOL,
        PHYSICS_TEXT_TOOL,
        PHYSICS_FIDELITY_TOOL,
    ],
)
def test_tool_bindings_wrap_only_the_template(tool: str) -> None:
    candidate = make_candidate()

    bindings = PhysicsDomain().tool_bindings(make_request(), candidate, tool)

    assert set(bindings) == {"template"}
    assert bindings["template"] == candidate.item.model_dump(mode="json")
    json.dumps(bindings)


def test_difficulty_binding_is_blinded_and_physics_scoped() -> None:
    candidate = make_candidate()

    bindings = PhysicsDomain().tool_bindings(
        make_request(), candidate, TEMPLATE_DIFFICULTY_CHECK
    )

    assert bindings["rubric_id"] == "physics"
    assert bindings["distractor_count"] == 4
    assert bindings["requested_difficulty"] == "easy"
    assert bindings["subject_sha256"] == template_sha256(candidate)
    payload = json.loads(bindings["question_payload"])
    assert "template_id" not in payload["template"]
    assert "difficulty" not in payload["template"]
    assert "topic" not in payload["template"]["item"]


def test_relevance_binding_carries_the_learner_facing_text() -> None:
    candidate = make_candidate()
    request = make_request()

    bindings = PhysicsDomain().tool_bindings(
        request, candidate, TEMPLATE_RELEVANCE_CHECK
    )

    assert bindings == {
        "author_request": request.prompt,
        "question_text": template_relevance_text(candidate),
        "subject_sha256": template_sha256(candidate),
    }


def test_build_candidate_trims_extra_distractors_and_prefixes_the_id() -> None:
    request = make_request(num_distractors=2)

    built = build_physics_candidate(
        request, PhysicsTemplateContent(item=make_candidate().item)
    )

    assert len(built.item.body.distractors) == 2
    assert built.template_id.startswith("physics.easy.")
    assert built.difficulty == "easy"
    assert built.question_type == "mcq"


def test_finalize_packages_passing_evidence() -> None:
    candidate = make_candidate()

    artifact = PhysicsDomain().finalize_checked_template(
        candidate, checked_evidence(candidate), advisory_checks=frozenset()
    )

    assert artifact.validation.examples_checked >= 1
    assert {item.check for item in artifact.validation.evidence} == _REQUIRED


def test_finalize_rejects_a_missing_required_check() -> None:
    candidate = make_candidate()
    evidence = checked_evidence(candidate)

    for missing in sorted(_REQUIRED):
        remaining = [item for item in evidence if item.tool != missing]
        with pytest.raises(ValueError):
            PhysicsDomain().finalize_checked_template(
                candidate, remaining, advisory_checks=frozenset()
            )


def test_finalize_rejects_a_failed_required_check() -> None:
    candidate = make_candidate()
    evidence = [
        item.model_copy(
            update={
                "status": "failed",
                "findings": [
                    ToolFinding(
                        code="PHYSICS_FAILURE",
                        message="Synthetic required-check failure",
                    )
                ],
            }
        )
        if item.tool == PHYSICS_OPTIONS_TOOL
        else item
        for item in checked_evidence(candidate)
    ]

    with pytest.raises(ValueError):
        PhysicsDomain().finalize_checked_template(
            candidate, evidence, advisory_checks=frozenset()
        )


def test_finalize_rejects_a_candidate_without_distractors() -> None:
    candidate = make_candidate()
    body = candidate.item.body.model_copy(update={"distractors": []})
    stripped = candidate.model_copy(
        update={"item": candidate.item.model_copy(update={"body": body})}
    )

    with pytest.raises(ValueError, match="at least one distractor"):
        PhysicsDomain().finalize_checked_template(
            stripped, checked_evidence(candidate), advisory_checks=frozenset()
        )


def test_generation_is_deterministic_for_a_seed() -> None:
    artifact = make_validated()

    first = generate_physics_question(artifact, 7)
    second = generate_physics_question(artifact, 7)

    assert first == second


def test_different_seeds_change_the_combination_or_key_position() -> None:
    artifact = make_validated()

    variants = {
        (tuple(sorted(question.parameters.items())), question.correct_index)
        for question in (
            generate_physics_question(artifact, seed) for seed in range(12)
        )
    }

    assert len(variants) > 1


def _canonical_text(spec: PhysicsTemplateSpec, parameters: dict[str, str]) -> str:
    values = correctness.parameter_values(spec, parameters)
    value = correctness.canonical_answer(spec, values)
    quantity = _TARGET_QUANTITIES[spec.body.target]
    return correctness.render_answer(
        value,
        unit=QUANTITY_UNITS[quantity],
        decimals=spec.body.display.decimals,
        form=spec.body.answer_form,
        axis_positive=spec.axis.positive,
    )


@pytest.mark.parametrize("builder", SPEC_BUILDERS)
def test_each_generated_question_uses_the_canonical_rendered_key(
    builder: Any,
) -> None:
    candidate = make_candidate(builder())
    artifact = make_validated(candidate)
    spec = candidate.item

    for seed in range(8):
        question = generate_physics_question(artifact, seed)
        values = correctness.parameter_values(spec, question.parameters)
        correctness.check_key(spec, question.parameters)
        entries = correctness.check_options(spec, question.parameters)
        assert all(entry["status"] == "passed" for entry in entries)
        assert values
        assert question.answer == _canonical_text(spec, question.parameters)
        assert question.choices[question.correct_index] == question.answer
        assert len(question.choices) == len(set(question.choices))


def test_generation_skips_inconsistent_combinations_in_a_large_domain() -> None:
    data = mass_spec()
    data["parameters"][0]["values"] = [str(value) for value in range(1, 13)]
    data["parameters"][1]["values"] = ["0"] + [str(value) for value in range(1, 16)]
    candidate = make_candidate(data)
    artifact = make_validated(candidate)
    spec = candidate.item
    assert len(spec.parameters[0].values) * len(spec.parameters[1].values) == 192

    for seed in range(16):
        question = generate_physics_question(artifact, seed)
        assert question.parameters["a"] != "0"
        assert question.answer == _canonical_text(spec, question.parameters)
        assert question.choices[question.correct_index] == question.answer


def test_generation_makes_no_external_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    artifact = make_validated()
    expected = generate_physics_question(artifact, 7)

    def unexpected_call(*args: Any, **kwargs: Any) -> None:
        pytest.fail("Question generation must not call MCP or a model provider")

    monkeypatch.setattr(FastMcpToolClient, "__enter__", unexpected_call)
    monkeypatch.setattr(FastMcpToolClient, "list_tools", unexpected_call)
    monkeypatch.setattr(FastMcpToolClient, "call_tool", unexpected_call)
    monkeypatch.setattr(
        "edcraft_validator.bootstrap.create_tool_client", unexpected_call
    )
    monkeypatch.setattr(
        "edcraft_validator.llm.judge_configuration.configured_judge_provider",
        unexpected_call,
    )
    monkeypatch.setattr(
        "edcraft_validator.llm.decision.ConfiguredDecisionProvider",
        unexpected_call,
    )
    monkeypatch.setattr(
        "edcraft_validator.mcp.server.create_validation_server", unexpected_call
    )

    assert generate_physics_question(artifact, 7) == expected


def test_generation_raises_when_no_combination_is_usable() -> None:
    data = mass_spec()
    data["parameters"][1]["values"] = ["0"]
    artifact = make_validated(make_candidate(data))

    with pytest.raises(ValueError, match="Could not produce a usable question"):
        generate_physics_question(artifact, 0)


def test_generation_opens_no_socket(monkeypatch) -> None:
    import socket

    def refuse(*args, **kwargs):
        pytest.fail("Physics question generation must not open a network socket")

    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    validated = make_validated()

    for seed in range(5):
        question = generate_physics_question(validated, seed)
        assert question.answer == question.choices[question.correct_index]
