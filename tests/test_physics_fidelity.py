"""Blind parse-back tests for the physics fidelity plugin and MCP tool."""

from __future__ import annotations

import json
from typing import Any

import pytest
from fastmcp import FastMCP
from physics_helpers import (
    SPEC_BUILDERS,
    TextKeyedBlindParser,
    acceleration_from_forces_spec,
    missing_force_spec,
    net_force_spec,
)

from edcraft_validator.application.fidelity.engine import default_cache
from edcraft_validator.domains.physics.fidelity import (
    PROMPT_VERSION,
    SCHEMA_NAME,
    DirectedReading,
    ForceReading,
    PhysicsFidelitySubject,
    PhysicsReconstruction,
    identity_reconstruction,
    physics_fidelity_plugin,
    representative_variants,
)
from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from edcraft_validator.domains.physics.physics_types import PHYSICS_FIDELITY_TOOL
from edcraft_validator.domains.physics.text import render_question
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.physics_tools import register_physics_tools
from edcraft_validator.validation.check_contracts import ToolEvidence

PLUGIN = physics_fidelity_plugin()


@pytest.fixture(autouse=True)
def _clear_fidelity_cache() -> None:
    """Keep scripted readings from leaking between tests through the cache."""
    default_cache().clear()


class BrokenBlindParser:
    """A blind parser that raises, to show the tool masks the failure."""

    provider, model = "scripted", "broken-blind-parser"

    def generation_settings(self) -> dict[str, object]:
        return {"mode": "scripted"}

    def generate(self, request: Any) -> Any:
        raise RuntimeError("secret internal detail")


def subject(
    builder: Any,
    *,
    axis_positive: str = "right",
    variant: int = 0,
) -> PhysicsFidelitySubject:
    data = builder()
    data["axis"]["positive"] = axis_positive
    template = PhysicsTemplateSpec.model_validate(data)
    parameters = representative_variants(template)[variant]
    return PhysicsFidelitySubject(template=template, parameters=parameters)


def acceleration_subject() -> PhysicsFidelitySubject:
    return subject(acceleration_from_forces_spec)


def fidelity_server(provider_factory: Any) -> FastMCP:
    server = FastMCP("physics fidelity test")
    register_physics_tools(
        server,
        fidelity_provider_factory=provider_factory,
        fidelity_timeout_seconds=5.0,
    )
    return server


@pytest.mark.parametrize("builder", SPEC_BUILDERS)
def test_identity_reconstruction_passes_for_every_variant(builder: Any) -> None:
    first = subject(builder)
    for variant in range(len(representative_variants(first.template))):
        current = subject(builder, variant=variant)
        text = render_question(current.template, current.parameters)
        assert PLUGIN.check_anchors(current, text).status == "passed"
        verdict = PLUGIN.equivalent(current, identity_reconstruction(current))
        assert verdict.status == "passed", verdict.reasons


def test_identity_reconstruction_passes_on_a_left_axis() -> None:
    current = subject(acceleration_from_forces_spec, axis_positive="left")

    reading = identity_reconstruction(current)

    assert reading.positive_direction == "left"
    assert {force.side for force in reading.forces} == {"left", "right"}
    assert PLUGIN.equivalent(current, reading).status == "passed"


def _verdict(reading: PhysicsReconstruction, current: PhysicsFidelitySubject) -> Any:
    return PLUGIN.equivalent(current, reading)


def _copy(reading: PhysicsReconstruction, **update: Any) -> PhysicsReconstruction:
    return reading.model_copy(update=update)


def test_a_wrong_target_fails() -> None:
    current = acceleration_subject()
    reading = _copy(identity_reconstruction(current), target="mass")

    verdict = _verdict(reading, current)

    assert verdict.status == "failed"
    assert any("target" in reason for reason in verdict.reasons)


def test_a_wrong_mass_fails() -> None:
    current = acceleration_subject()
    reading = _copy(identity_reconstruction(current), mass_kg="99")

    verdict = _verdict(reading, current)

    assert verdict.status == "failed"
    assert any("mass" in reason for reason in verdict.reasons)


def test_a_payload_in_additional_rules_fails() -> None:
    current = acceleration_subject()
    reading = _copy(
        identity_reconstruction(current),
        additional_rules=["a 2 kg payload sits inside the box"],
    )

    verdict = _verdict(reading, current)

    assert verdict.status == "failed"
    assert any("payload" in reason for reason in verdict.reasons)


def test_a_motion_claim_fails() -> None:
    current = acceleration_subject()
    reading = _copy(identity_reconstruction(current), motion_claims=["at rest"])

    verdict = _verdict(reading, current)

    assert verdict.status == "failed"
    assert any("motion" in reason for reason in verdict.reasons)


def test_a_missing_force_given_a_value_fails() -> None:
    current = subject(missing_force_spec)
    reading = identity_reconstruction(current)
    forces = [
        ForceReading(label=force.label, magnitude="7", side=force.side)
        if force.magnitude is None
        else force
        for force in reading.forces
    ]

    verdict = _verdict(_copy(reading, forces=forces), current)

    assert verdict.status == "failed"
    assert any("without a magnitude" in reason for reason in verdict.reasons)


def test_a_wrong_side_fails() -> None:
    current = acceleration_subject()
    reading = identity_reconstruction(current)
    forces = [
        ForceReading(
            label=force.label,
            magnitude=force.magnitude,
            side="right" if force.side == "left" else force.side,
        )
        for force in reading.forces
    ]

    verdict = _verdict(_copy(reading, forces=forces), current)

    assert verdict.status == "failed"
    assert any("known forces" in reason for reason in verdict.reasons)


def test_a_wrong_positive_direction_fails() -> None:
    current = acceleration_subject()
    reading = _copy(identity_reconstruction(current), positive_direction="left")

    verdict = _verdict(reading, current)

    assert verdict.status == "failed"
    assert any("positive direction" in reason for reason in verdict.reasons)


def test_an_extra_force_fails() -> None:
    current = acceleration_subject()
    reading = identity_reconstruction(current)
    forces = [
        *reading.forces,
        ForceReading(label="gravity", magnitude="9.8", side="left"),
    ]

    verdict = _verdict(_copy(reading, forces=forces), current)

    assert verdict.status == "failed"
    assert any("known forces" in reason for reason in verdict.reasons)


def test_an_ambiguous_reading_is_inconclusive() -> None:
    current = acceleration_subject()
    reading = _copy(
        identity_reconstruction(current),
        ambiguous=True,
        ambiguities=["the box may be empty or contain a payload"],
    )

    verdict = _verdict(reading, current)

    assert verdict.status == "inconclusive"
    assert verdict.reasons == ["the box may be empty or contain a payload"]


def test_an_unparsable_magnitude_is_inconclusive() -> None:
    current = subject(net_force_spec)
    reading = identity_reconstruction(current)
    assert reading.acceleration is not None
    reading = _copy(
        reading,
        acceleration=DirectedReading(
            magnitude="one and a half", side=reading.acceleration.side
        ),
    )

    verdict = _verdict(reading, current)

    assert verdict.status == "inconclusive"
    assert any("cannot be read" in reason for reason in verdict.reasons)


def test_check_anchors_fails_for_a_stem_with_a_digit() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] = (
        "A {m} box with 2 newtons of drag is pushed with {F1} while friction "
        "of {F2} acts on it."
    )
    template = PhysicsTemplateSpec.model_validate(data)
    current = PhysicsFidelitySubject(
        template=template, parameters=representative_variants(template)[0]
    )

    verdict = PLUGIN.check_anchors(
        current, render_question(template, current.parameters)
    )

    assert verdict.status == "failed"
    assert any("number outside a placeholder" in reason for reason in verdict.reasons)


@pytest.mark.parametrize("builder", SPEC_BUILDERS)
def test_representative_variants_stay_small_and_cover_the_extremes(
    builder: Any,
) -> None:
    template = PhysicsTemplateSpec.model_validate(builder())

    variants = representative_variants(template)

    assert 1 <= len(variants) <= 3
    assert len({tuple(sorted(variant.items())) for variant in variants}) == len(
        variants
    )
    for parameter in template.parameters:
        ordered = sorted(parameter.values, key=lambda value: float(value))
        observed = {variant[parameter.name] for variant in variants}
        assert ordered[0] in observed
        assert ordered[-1] in observed


def test_the_parser_request_reveals_no_template_or_answers() -> None:
    current = acceleration_subject()
    text = render_question(current.template, current.parameters)

    request = PLUGIN.reconstruction_request(text)

    assert request.prompt_version == PROMPT_VERSION
    assert request.schema_name == SCHEMA_NAME
    assert request.messages[-1]["content"] == text
    payload = json.dumps(request.messages)
    for hidden in (
        "answer_recipe",
        "misconception",
        "schema_version",
        '"op"',
        '"param"',
        '"const"',
    ):
        assert hidden not in payload


def test_mcp_tool_passes_with_a_scripted_blind_parser() -> None:
    template = PhysicsTemplateSpec.model_validate(acceleration_from_forces_spec())
    parser = TextKeyedBlindParser(template)

    with FastMcpToolClient(fidelity_server(lambda: parser)) as client:
        payload = client.call_tool(
            PHYSICS_FIDELITY_TOOL, {"template": template.model_dump(mode="json")}
        )

    evidence = ToolEvidence.model_validate(payload)
    assert evidence.tool == PHYSICS_FIDELITY_TOOL
    assert evidence.status == "passed"
    assert evidence.details["routes_to_review"] is False
    assert len(evidence.details["variants"]) == len(representative_variants(template))
    assert all(
        variant["status"] == "passed" for variant in evidence.details["variants"]
    )
    assert parser.calls == len(representative_variants(template))


def test_mcp_tool_fails_on_a_reading_mismatch() -> None:
    template = PhysicsTemplateSpec.model_validate(acceleration_from_forces_spec())
    parser = TextKeyedBlindParser(template, overrides={"target": "mass"})

    with FastMcpToolClient(fidelity_server(lambda: parser)) as client:
        payload = client.call_tool(
            PHYSICS_FIDELITY_TOOL, {"template": template.model_dump(mode="json")}
        )

    evidence = ToolEvidence.model_validate(payload)
    assert evidence.status == "failed"
    assert evidence.findings[0].code == "FIDELITY_MISMATCH"
    assert evidence.details["routes_to_review"] is True
    assert parser.calls == 1


def test_mcp_tool_never_approves_when_the_parser_raises() -> None:
    template = PhysicsTemplateSpec.model_validate(acceleration_from_forces_spec())
    parser = BrokenBlindParser()

    with FastMcpToolClient(fidelity_server(lambda: parser)) as client:
        payload = client.call_tool(
            PHYSICS_FIDELITY_TOOL, {"template": template.model_dump(mode="json")}
        )

    evidence = ToolEvidence.model_validate(payload)
    assert evidence.status == "failed"
    assert evidence.findings[0].code == "FIDELITY_INCONCLUSIVE"
    assert "secret internal detail" not in evidence.findings[0].message
    assert evidence.details["routes_to_review"] is True


def test_mcp_tool_reports_an_error_when_rendering_raises(monkeypatch) -> None:
    template = PhysicsTemplateSpec.model_validate(acceleration_from_forces_spec())

    def broken_render(*args: Any, **kwargs: Any) -> str:
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(
        "edcraft_validator.mcp.physics_tools.physics_text.render_question",
        broken_render,
    )

    with FastMcpToolClient(fidelity_server(lambda: BrokenBlindParser())) as client:
        payload = client.call_tool(
            PHYSICS_FIDELITY_TOOL, {"template": template.model_dump(mode="json")}
        )

    evidence = ToolEvidence.model_validate(payload)
    assert evidence.status == "error"
    assert evidence.findings[0].code == "FIDELITY_EXECUTION_ERROR"
    assert "secret internal detail" not in evidence.findings[0].message
    assert evidence.findings[0].message.endswith("RuntimeError")


def test_standard_assumption_sentences_are_not_extra_rules() -> None:
    from physics_helpers import missing_force_spec

    from edcraft_validator.domains.physics.fidelity import (
        PhysicsFidelitySubject,
        identity_reconstruction,
        physics_fidelity_plugin,
        representative_variants,
    )
    from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
    from edcraft_validator.domains.physics.text import assumptions

    spec = PhysicsTemplateSpec.model_validate(missing_force_spec())
    subject = PhysicsFidelitySubject(
        template=spec, parameters=representative_variants(spec)[0]
    )
    echoed = identity_reconstruction(subject).model_copy(
        update={"additional_rules": [s.rstrip(".") for s in assumptions(spec)]}
    )
    assert physics_fidelity_plugin().equivalent(subject, echoed).status == "passed"

    for extra in (["gravity"], ["a payload sits inside the box"], ["forces"]):
        reading = identity_reconstruction(subject).model_copy(
            update={"additional_rules": extra}
        )
        assert physics_fidelity_plugin().equivalent(subject, reading).status == "failed"


def test_a_rule_that_extends_a_standard_sentence_still_fails() -> None:
    from physics_helpers import missing_force_spec

    from edcraft_validator.domains.physics.fidelity import (
        PhysicsFidelitySubject,
        identity_reconstruction,
        physics_fidelity_plugin,
        representative_variants,
    )
    from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec

    spec = PhysicsTemplateSpec.model_validate(missing_force_spec())
    subject = PhysicsFidelitySubject(
        template=spec, parameters=representative_variants(spec)[0]
    )
    reading = identity_reconstruction(subject).model_copy(
        update={
            "additional_rules": [
                "All forces act along one horizontal line, and friction of 2 N acts"
            ]
        }
    )
    assert physics_fidelity_plugin().equivalent(subject, reading).status == "failed"


def test_a_definite_mismatch_fails_even_with_an_unreadable_value() -> None:
    from physics_helpers import missing_force_spec

    from edcraft_validator.domains.physics.fidelity import (
        PhysicsFidelitySubject,
        identity_reconstruction,
        physics_fidelity_plugin,
        representative_variants,
    )
    from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec

    spec = PhysicsTemplateSpec.model_validate(missing_force_spec())
    subject = PhysicsFidelitySubject(
        template=spec, parameters=representative_variants(spec)[0]
    )
    reading = identity_reconstruction(subject).model_copy(
        update={"target": "mass", "positive_direction": "unspecified"}
    )
    verdict = physics_fidelity_plugin().equivalent(subject, reading)
    assert verdict.status == "failed"
