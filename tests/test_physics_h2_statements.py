"""Regression controls for the selected-response H2 skill route."""

import pytest

from edcraft_validator.domains.physics.h2_statement_data import (
    ChoiceFamily,
    H2StatementProposal,
    catalogue,
    requested_skill,
)
from edcraft_validator.domains.physics.h2_statements import (
    build_statement_candidate,
    key_mask,
    labelled_mask,
    roll_question,
)
from edcraft_validator.domains.physics.physics_schemas import (
    H2StatementSpec,
    PhysicsTemplateRequest,
)
from edcraft_validator.validation.distractor_pool import DistractorPoolError


def test_installed_catalogue_has_every_numbered_outcome():
    counts = (10, 9, 9, 14, 5, 5, 6, 11, 12, 10, 13, 7, 7, 11, 10, 12, 13, 7, 13, 20)
    assert set(catalogue()) == {
        f"{unit}{chr(ord('a') + index)}"
        for unit, outcomes in enumerate(counts, start=1)
        for index in range(outcomes)
    }


def test_numeric_token_in_legacy_prompt_is_not_a_syllabus_outcome():
    assert requested_skill("Explain why F = 2a for a cart of mass 2 kg.") is None
    assert requested_skill("Write a 9478 16(A) recognition question.") == "16a"
    assert requested_skill("Write an H2 Physics question on outcome 3(c).") == "3c"


def test_exact_outcome_keeps_ten_of_thirteen_and_rejects_another_outcome():
    request = PhysicsTemplateRequest(
        prompt="H2 Physics 9478 outcome 16(a): recognise circuit symbols.",
        difficulty="medium",
        num_distractors=10,
    )
    option_masks = list(range(1, 14))
    proposal = H2StatementProposal(skill_id="16a", key=0, distractors=option_masks)
    candidate = build_statement_candidate(request, proposal)
    spec = candidate.item
    assert isinstance(spec, H2StatementSpec)
    assert spec.body.distractors == option_masks[:10]
    question = roll_question(
        spec, template_id=candidate.template_id, artifact_id=None, seed=31
    )
    assert len(set(question.choices)) == 11
    assert question.stimulus and question.stimulus.kind == "diagram"

    with pytest.raises(DistractorPoolError, match="requested 9478 skill 16a"):
        build_statement_candidate(
            request, proposal.model_copy(update={"skill_id": "16b"})
        )
    with pytest.raises(ValueError, match="no longer matches"):
        roll_question(
            spec.model_copy(update={"family_sha256": "0" * 64}),
            template_id=candidate.template_id,
            artifact_id=None,
            seed=31,
        )


def test_statement_key_is_preserved_under_ordering_and_false_question():
    truth = [True, False, True, False]
    assert key_mask(truth, (2, 3, 1, 0), ask_false=False) == 9
    assert key_mask(truth, (2, 3, 1, 0), ask_false=True) == 6
    assert labelled_mask(9) == "A and D only"
    assert labelled_mask(6) == "B and C only"


def test_checked_masks_cannot_repeat_or_equal_the_key(monkeypatch):
    family = ChoiceFamily.model_validate(
        {
            "skill": "Recognise base units.",
            "cases": [
                {
                    "context": "Consider SI quantities.",
                    "statements": [
                        {
                            "text": "The metre measures length.",
                            "valid": True,
                            "reason": "Length uses metre.",
                        },
                        {
                            "text": "The second measures mass.",
                            "valid": False,
                            "reason": "Mass uses kilogram.",
                        },
                        {
                            "text": "The kelvin measures temperature.",
                            "valid": True,
                            "reason": "Kelvin is a base unit.",
                        },
                        {
                            "text": "The ampere measures time.",
                            "valid": False,
                            "reason": "Ampere measures current.",
                        },
                    ],
                }
            ],
        }
    )
    monkeypatch.setattr(
        "edcraft_validator.domains.physics.h2_statements.catalogue",
        lambda: {"1a": family},
    )
    spec = H2StatementSpec.model_validate(
        {
            "schema_version": "physics-h2-statements/1.0",
            "skill_id": "1a",
            "family_sha256": family.fingerprint,
            "body": {"key": 0, "distractors": [1, 2, 4]},
        }
    )
    q = roll_question(spec, template_id="physics.test", artifact_id=None, seed=2)
    assert len(set(q.choices)) == 4
    assert q == roll_question(
        spec, template_id="physics.test", artifact_id=None, seed=2
    )

    for masks in ([0, 2, 4], [1, 1, 4]):
        broken = spec.model_copy(
            update={"body": spec.body.model_copy(update={"distractors": masks})}
        )
        with pytest.raises(ValueError, match="distinct nonzero"):
            roll_question(broken, template_id="physics.test", artifact_id=None, seed=2)
