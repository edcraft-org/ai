"""Regression controls for the selected-response H2 skill route."""

import pytest

from edcraft_validator.domains.physics import h2_statements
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
from edcraft_validator.domains.physics.physics_types import (
    PHYSICS_FIDELITY_TOOL,
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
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


def test_saved_statement_skill_projects_only_its_original_pinned_scenario():
    spec = H2StatementSpec.model_validate(
        {
            "schema_version": "physics-h2-statements/1.0",
            "skill_id": "16a",
            "family_sha256": (
                "05b8e4ccf78b831c88ad2d3b98dfc06a9ee5cb2c56c60444fc644ebc721d31f4"
            ),
            "body": {"distractors": [1, 2, 4], "key": 0},
        }
    )
    assert len(catalogue()["16a"].cases) == 2
    previews = h2_statements.statement_case_previews(spec)
    assert [(row.case_id, row.answer) for row in previews] == [
        ("16a-1", "A and B only")
    ]
    assert "labelled A–F" in previews[0].question
    question = roll_question(
        spec, template_id="physics.test", artifact_id=None, seed=31
    )
    assert "labelled A–F" in question.question

    altered = spec.model_copy(update={"skill_id": "16j"})
    with pytest.raises(ValueError, match="no longer matches"):
        h2_statements.statement_case_previews(altered)


def test_review_choices_use_each_case_truth_pattern_and_the_retained_masks():
    spec = H2StatementSpec.model_validate(
        {
            "schema_version": "physics-h2-statements/1.0",
            "skill_id": "3c",
            "family_sha256": catalogue()["3c"].fingerprint,
            "body": {"distractors": [1, 2, 4], "key": 0},
        }
    )
    velocity, position = h2_statements.statement_case_previews(spec)
    assert velocity.answer == "A, B and C only"
    assert velocity.choices == [
        "A, B and C only",
        "B and C only",
        "A and C only",
        "A and B only",
    ]
    assert position.answer == "A and B only"
    assert position.choices == ["A and B only", "B only", "A only", "A, B and C only"]
    negative = position.incorrect_statements_example
    assert negative is not None
    assert negative.question.endswith("Which listed statements are incorrect?")
    assert negative.question.split("\n\n")[1] != position.question.split("\n\n")[1]
    assert negative.answer == "B and C only"
    assert negative.choices == ["B and C only", "A, B and C only", "C only", "B only"]
    assert velocity.incorrect_statements_example is not None
    assert velocity.incorrect_statements_example.answer == "C only"


@pytest.fixture
def circuit_spec():
    return H2StatementSpec.model_validate(
        {
            "schema_version": "physics-h2-statements/1.0",
            "skill_id": "16a",
            "family_sha256": catalogue()["16a"].fingerprint,
            "body": {"distractors": [1, 2, 4], "key": 0},
        }
    )


@pytest.mark.parametrize(
    "tool",
    (PHYSICS_ITEM_TOOL, PHYSICS_OPTIONS_TOOL, PHYSICS_TEXT_TOOL, PHYSICS_FIDELITY_TOOL),
)
def test_statement_checks_sample_all_three_axes_with_honest_counts(
    circuit_spec, monkeypatch, tool
):
    original = h2_statements._options
    observed = []

    def record(case, masks, order, *, ask_false):
        observed.append((case.context, order, ask_false))
        return original(case, masks, order, ask_false=ask_false)

    monkeypatch.setattr(h2_statements, "_options", record)
    result = h2_statements.verify_statement(circuit_spec, tool)
    assert result.status == "passed"
    details = result.details
    assert details["declared_domain_size"] == 96
    assert details["whole_domain"] is False
    assert details["max_examples"] == details["max_execution_calls"] == 12
    assert details["examples_checked"] == details["execution_calls"] == len(observed)
    assert 2 <= len(set(observed)) == len(observed) <= 12
    assert len({row[0] for row in observed}) == 2
    assert len({row[1] for row in observed}) > 1
    assert {row[2] for row in observed} == {False, True}
    first_pass = observed[:]
    observed.clear()
    h2_statements.verify_statement(circuit_spec, tool)
    assert observed == first_pass


def test_statement_selection_needs_one_representative_for_all_keys(monkeypatch):
    request = PhysicsTemplateRequest(
        prompt="H2 Physics 9478 outcome 16(a)", difficulty="medium", num_distractors=3
    )
    proposal = H2StatementProposal(
        skill_id="16a", key=0, distractors=[0, 1, 1, 2, 4, 8]
    )
    original = h2_statements._options
    calls = []

    def record(*args, **kwargs):
        calls.append(1)
        return original(*args, **kwargs)

    monkeypatch.setattr(h2_statements, "_options", record)
    candidate = build_statement_candidate(request, proposal)
    assert isinstance(candidate.item, H2StatementSpec)
    assert candidate.item.body.distractors == [1, 2, 4]
    assert len(calls) == 1


def test_statement_checker_times_out_during_realisation(circuit_spec, monkeypatch):
    moment = 0.0
    original = h2_statements._options

    def slow_options(*args, **kwargs):
        nonlocal moment
        moment += 0.07
        return original(*args, **kwargs)

    monkeypatch.setattr(h2_statements, "_options", slow_options)
    monkeypatch.setattr(h2_statements, "monotonic", lambda: moment)
    result = h2_statements.verify_statement(
        circuit_spec, PHYSICS_OPTIONS_TOOL, timeout_seconds=0.1
    )
    assert result.status == "error"
    assert [finding.code for finding in result.findings] == [
        "PROPERTY_CHECK_BUDGET_EXCEEDED"
    ]
    assert result.details["timeout_seconds"] == 0.1
    assert result.details["whole_domain"] is False
    assert result.details["examples_checked"] == 1
    assert result.details["execution_calls"] == 2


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
