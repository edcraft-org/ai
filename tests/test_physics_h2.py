"""Checks of the revised H2 Physics route and its legacy compatibility."""

from fractions import Fraction

import pytest
from physics_helpers import const, distractor, net_force_spec, op, param
from pydantic import ValidationError

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.domain_modes import load_artifact
from edcraft_validator.domains.physics.candidate_builder import build_physics_candidate
from edcraft_validator.domains.physics.h2 import check_key, render_h2_stem
from edcraft_validator.domains.physics.h2_authoring import H2CompactProposal
from edcraft_validator.domains.physics.h2_catalog import FAMILIES
from edcraft_validator.domains.physics.physics_domain import (
    LegacyPhysicsDomain,
    PhysicsDomain,
)
from edcraft_validator.domains.physics.physics_schemas import (
    H2TemplateSpec,
    PhysicsTemplateContent,
    PhysicsTemplateRequest,
    PhysicsTemplateSpec,
)
from edcraft_validator.domains.physics.prompt_builder import H2_COMPACT_PROMPT_VERSION
from edcraft_validator.llm.llm_contracts import PlannedGenerationResponse
from edcraft_validator.validation.distractor_pool import DistractorPoolError


def h2_proposal(family: str = "average_net_force", answer=None):
    answer = answer or op(
        "div", op("mul", param("m"), op("sub", param("v"), param("u"))), param("t")
    )
    return {
        "item": {
            "schema_version": "physics-h2/1.0",
            "family_id": family,
            "body": {
                "answer_recipe": answer,
                "distractors": [
                    distractor(answer, "other", "Repeats the key."),
                    distractor(
                        op("neg", answer), "direction_sign_error", "Reverses the force."
                    ),
                    distractor(
                        op("mul", answer, const("2")), "other", "Doubles the force."
                    ),
                    distractor(
                        op("mul", answer, const("3")), "other", "Triples the force."
                    ),
                    distractor(
                        op("div", answer, const("2")), "other", "Halves the force."
                    ),
                    distractor(
                        op("mul", answer, const("4")), "other", "Uses an extra factor."
                    ),
                ],
            },
        }
    }


def test_every_official_topic_has_a_versioned_family():
    assert {family.topic for family in FAMILIES.values()} == set(range(1, 21))


def test_h2_force_uses_the_change_in_signed_momentum():
    proposal = PhysicsTemplateContent.model_validate(h2_proposal())
    candidate = build_physics_candidate(
        PhysicsTemplateRequest(
            prompt="Find force from momentum change.", difficulty="medium"
        ),
        proposal,
    )
    assert isinstance(candidate.item, H2TemplateSpec)
    assert len(candidate.item.body.distractors) == 3
    assert candidate.item.body.distractors[0].misconception == "direction_sign_error"
    variant = {"m": "3", "u": "2", "v": "-4", "t": "2"}
    assert check_key(candidate.item, variant) == Fraction(-9)
    assert "from 2 m/s to -4 m/s" in render_h2_stem(candidate.item, variant)


def test_wrong_key_cannot_be_selected_away():
    proposal = PhysicsTemplateContent.model_validate(h2_proposal(answer=const("1")))
    with pytest.raises(DistractorPoolError, match="PHYSICS_ANSWER_MISMATCH"):
        build_physics_candidate(
            PhysicsTemplateRequest(prompt="Find force.", difficulty="medium"), proposal
        )


def test_unsupported_family_and_values_fail_before_selection():
    with pytest.raises(ValidationError, match="H2 Physics family"):
        PhysicsTemplateContent.model_validate(h2_proposal("oscilloscope_image"))
    proposal = h2_proposal()
    proposal["item"]["parameters"] = {"t": ["0"]}
    with pytest.raises(ValidationError, match="outside the allowed values"):
        PhysicsTemplateContent.model_validate(proposal)


def test_legacy_schema_round_trip_does_not_add_h2_fields():
    legacy = PhysicsTemplateSpec.model_validate(net_force_spec())
    round_trip = PhysicsTemplateContent.model_validate({"item": legacy.model_dump()})
    assert round_trip.item.model_dump() == legacy.model_dump()


def test_h2_item_binds_the_catalogue_content_for_approval():
    proposal = PhysicsTemplateContent.model_validate(h2_proposal())
    item = proposal.model_dump()["item"]
    assert item["family_sha256"] == FAMILIES["average_net_force"].fingerprint
    item["family_sha256"] = "0" * 64
    with pytest.raises(ValidationError, match="no longer matches this artifact"):
        PhysicsTemplateContent.model_validate({"item": item})


def test_combined_gas_law_family_changes_both_volume_and_temperature():
    axes = FAMILIES["gas_final_pressure"].default_axes
    assert set(axes["V1"]).isdisjoint(axes["V2"])
    assert set(axes["T1"]).isdisjoint(axes["T2"])


def compact_wave(answer="f*w", count=6):
    return H2CompactProposal.model_validate(
        {
            "family_id": "wave_speed",
            "answer": answer,
            "distractors": [
                {"expression": reason, "explanation": f"Uses {reason}."}
                for reason in ("f+w", "f-w", "f/w", "w/f", "f", "w")[:count]
            ],
        }
    )


@pytest.mark.parametrize("answer", ["abs(f*w)", "f**2*w", "f*w+1"])
def test_compact_recipe_errors_still_fail_authoring_selection(answer: str):
    request = PhysicsTemplateRequest(prompt="H2 9478 wave speed", difficulty="easy")
    with pytest.raises(DistractorPoolError):
        LegacyPhysicsDomain().build_candidate(request, compact_wave(answer))


def test_compact_pool_count_still_equals_n_plus_three():
    request = PhysicsTemplateRequest(prompt="H2 9478 wave speed", difficulty="easy")
    with pytest.raises(DistractorPoolError, match="exactly 6"):
        LegacyPhysicsDomain().build_candidate(request, compact_wave(count=5))


def test_compact_pool_keeps_the_full_request_range():
    request = PhysicsTemplateRequest(
        prompt="H2 9478 wave speed", difficulty="easy", num_distractors=10
    )
    proposal = H2CompactProposal.model_validate(
        {
            "family_id": "wave_speed",
            "answer": "f*w",
            "distractors": [
                {"expression": f"f*w+{index}", "explanation": "Test offset."}
                for index in range(1, 14)
            ],
        }
    )
    candidate = LegacyPhysicsDomain().build_candidate(request, proposal)
    assert len(candidate.item.body.distractors) == 10


def test_compact_authoring_runs_all_checks_and_completes_a_revision():
    domain = LegacyPhysicsDomain()
    request = PhysicsTemplateRequest(prompt="H2 9478 wave speed", difficulty="easy")
    generation = domain.generation_request(request)
    assert generation.prompt_version == H2_COMPACT_PROMPT_VERSION
    assert generation.reasoning_effort == "low"

    class Author:
        provider, model = "scripted", "compact-h2"

        def generation_settings(self):
            return {"mode": "scripted"}

        def generate(self, request):
            if request.schema_name == "template_revision":
                return compact_wave()
            return PlannedGenerationResponse(
                proposal=compact_wave(count=5),
                checks=[{"name": "physics_verify_item", "arguments": {}}],
            )

    app = TemplateApplication(max_correction_attempts=1)
    result = app.author_template(request, domain=domain, provider=Author())
    assert result.status == "checked", result.reason
    assert len(result.attempts) == 2 and result.attempts[-1].passed
    assert len(result.artifact.template.item.body.distractors) == 3
    question = domain.generate_question(result.artifact, seed=1)
    assert question.choices[question.correct_index] == question.answer
    saved = load_artifact(PhysicsDomain(), result.artifact.model_dump_json())
    assert question == app.generate_question(saved, domain=PhysicsDomain(), seed=1)
