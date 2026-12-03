from copy import deepcopy

import pytest
from pydantic import ValidationError

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.domain_modes import load_artifact
from edcraft_validator.domains.domain_support import content_sha256
from edcraft_validator.domains.physics.authored_tasks import (
    PhysicsTaskCandidate,
    PhysicsTaskDomain,
    PhysicsTaskProposal,
)
from edcraft_validator.domains.physics.physics_domain import PhysicsDomain


class ScriptedPhysicsAuthor:
    provider = "test"
    model = "structured-author"

    def __init__(self, item):
        self.item = item

    def generate(self, request):
        assert "physics_verify_authored_task" in request.offered_tool_names
        assert "physics_verify_text_fidelity" not in request.offered_tool_names
        assert {"assess_template_difficulty", "assess_template_relevance"} <= set(
            request.offered_tool_names
        )
        return request.response_model.model_validate(
            {
                "proposal": {"item": self.item},
                "checks": [{"name": "physics_verify_authored_task", "arguments": {}}],
            }
        )


def author(
    item,
    prompt="Ask for the final velocity given initial velocity, force, mass and time.",
):
    domain = PhysicsDomain()
    application = TemplateApplication(max_correction_attempts=0)
    result = application.author_template(
        domain.request_model(prompt=prompt, difficulty="medium", num_distractors=2),
        domain=domain,
        provider=ScriptedPhysicsAuthor(item),
    )
    return application, domain, result


def force_and_motion():
    dv = {
        "op": "mul",
        "args": [
            {"op": "div", "args": [{"param": "F"}, {"param": "m"}]},
            {"param": "t"},
        ],
    }
    proposed = {"op": "add", "args": [{"param": "u"}, dv]}
    return {
        "kind": "quantitative",
        "question_template": (
            "A cart of mass {m} starts at {u}. A constant net force of {F} acts "
            "along its path for {t}. What is its final velocity?"
        ),
        "parameters": [
            {"name": "F", "unit": "N", "values": ["4", "6"]},
            {"name": "m", "unit": "kg", "values": ["2"]},
            {"name": "u", "unit": "m/s", "values": ["2"]},
            {"name": "t", "unit": "s", "values": ["2", "3"]},
        ],
        "steps": [
            {"name": "a", "law": "newton_acceleration", "inputs": ["F", "m"]},
            {"name": "v", "law": "final_velocity", "inputs": ["u", "a", "t"]},
        ],
        "decimals": 0,
        "proposed_answer": proposed,
        "distractors": [
            deepcopy(dv),
            {"op": "sub", "args": [{"param": "u"}, deepcopy(dv)]},
            deepcopy(proposed),
            {"const": "20"},
            {"const": "40"},
        ],
    }


def test_authors_and_composes_newton_and_kinematics_operations():
    app, domain, result = author(force_and_motion())

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    saved = load_artifact(domain, result.artifact.model_dump_json())
    question = app.generate_question(saved, domain=domain, seed=20)
    force = int(question.parameters["F"])
    duration = int(question.parameters["t"])
    assert question.answer == f"{2 + force * duration // 2} m/s"
    assert f"{force} N" in question.question
    assert f"{duration} s" in question.question
    assert question.question.startswith("A cart of mass 2 kg starts at 2 m/s.")
    assert "Step 1" not in question.question
    assert "calculation_review" not in question.model_dump(mode="json")
    preview = PhysicsTaskDomain().preview_question(saved, seed=20)
    assert preview.question == question.question
    assert preview.choices == question.choices
    review = preview.calculation_review
    assert review.target == "signed final velocity (m/s)"
    assert review.answer == question.answer
    assert len(review.givens) == 4
    assert "signed net force" in " ".join(review.givens)
    assert any("constant acceleration" in condition for condition in review.assumptions)
    assert len(review.steps) == 2
    assert f"{2 + force * duration // 2} m/s" in review.steps[-1]
    review_view = domain.review_view(saved)
    assert review_view.limits["validator_version"] == "1.2.0"
    case = review_view.case_previews[0]
    assert (
        case.calculation_review
        == PhysicsTaskDomain().preview_question(saved, seed=0).calculation_review
    )
    assert app.generate_question(saved, domain=domain, seed=20) == question
    assert saved.validation.whole_domain is False
    assert saved.validation.examples_checked == 4


def test_rejects_a_checked_calculation_for_a_different_requested_quantity():
    _, _, result = author(
        force_and_motion(),
        "Use an Ohmic resistor. Find electric current given voltage and resistance.",
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    assert "current" in result.reason


def test_physics_check_cannot_finalise_a_different_draft():
    _, _, result = author(force_and_motion())
    assert result.artifact is not None
    evidence = result.attempts[0].executions[0].evidence
    assert evidence is not None and evidence.status == "passed"
    different_draft = result.artifact.template.model_copy(deep=True)
    different_draft.item.parameters[0].values = ["8", "10"]

    with pytest.raises(ValueError, match="different Physics draft"):
        PhysicsTaskDomain().finalize_checked_template(
            different_draft, [evidence], advisory_checks=frozenset()
        )


def test_spring_force_magnitude_cannot_supply_a_signed_resultant():
    item = force_and_motion()
    item["parameters"][0]["unit"] = "N/m"
    item["parameters"].append({"name": "x", "unit": "m", "values": ["1"]})
    item["question_template"] += " The extension is {x}."
    item["steps"][0]["inputs"][0] = "spring"
    item["steps"].insert(
        0, {"name": "spring", "law": "spring_force", "inputs": ["F", "x"]}
    )

    _, _, result = author(
        item, "Find final velocity using the spring-force calculation."
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    evidence = result.attempts[0].executions[0].evidence
    assert evidence is not None
    assert "signed resultant" in evidence.findings[0].message


def test_physics_reports_unsupported_unit_conversion():
    _, _, result = author(force_and_motion(), "Find the final velocity in km/h.")

    assert result.status == "needs_review"
    assert result.artifact is None
    assert "unit conversion" in result.reason


def test_rejects_when_the_proposed_answer_omits_the_initial_velocity():
    item = force_and_motion()
    item["proposed_answer"] = item["distractors"][0]

    _, _, result = author(item)

    assert result.status == "needs_review"
    assert result.artifact is None
    evidence = result.attempts[0].executions[0].evidence
    assert evidence is not None
    assert evidence.findings[0].code == "PHYSICS_AUTHORED_KEY_MISMATCH"


def test_rejects_nonphysical_parameter_boundaries():
    item = force_and_motion()
    item["parameters"][1]["values"] = ["0", "2"]

    _, _, result = author(item)

    assert result.status == "needs_review"
    assert result.artifact is None
    evidence = result.attempts[0].executions[0].evidence
    assert evidence is not None
    assert evidence.findings[0].code == "PHYSICS_AUTHORED_OUTSIDE_LAW_DOMAIN"
    assert evidence.details["failure_context"]["inputs"]["m"] == "0"


def test_graph_request_can_report_the_missing_independent_check():
    _, _, result = author(
        {"kind": "unsupported", "reason": "No verifier for an original graph sketch."},
        "Assess an original velocity-time graph sketch.",
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    assert result.reason == "No verifier for an original graph sketch."


def test_large_parameter_inputs_are_sampled_and_rounded_collisions_removed():
    item = force_and_motion()
    item["parameters"][0]["values"] = [str(2 * n) for n in range(1, 16)]
    item["parameters"][3]["values"] = [str(n) for n in range(1, 16)]
    proposed = item["proposed_answer"]
    item["distractors"] = [
        {"op": "add", "args": [deepcopy(proposed), {"const": value}]}
        for value in ["0.1", "0.2", "1", "2", "3"]
    ]

    app, domain, result = author(item)

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    artifact = load_artifact(domain, result.artifact.model_dump_json())
    assert artifact.validation.declared_domain_size == 225
    assert artifact.validation.examples_checked <= 32
    for seed in range(10):
        question = app.generate_question(artifact, domain=domain, seed=seed)
        answer = int(question.answer.split()[0])
        assert {int(option.split()[0]) for option in question.choices} == {
            answer,
            answer + 1,
            answer + 2,
        }


@pytest.mark.parametrize(
    "notation", ["F = ma", "p = mv", "speed in ms−1", "speed in ms-1"]
)
def test_physics_equation_symbols_do_not_trigger_a_unit_conversion(notation):
    _, _, result = author(
        force_and_motion(), f"Use {notation} and find the final velocity of the body."
    )
    assert result.status == "checked", result.reason


@pytest.mark.parametrize("change", ["unknown", "missing", "invalid"])
def test_wording_placeholders_must_match_the_declared_givens(change):
    item = force_and_motion()
    replacement = {"unknown": "{unknown}", "missing": "a moment", "invalid": "{t:.1f}"}
    item["question_template"] = item["question_template"].replace(
        "{t}", replacement[change]
    )
    _, _, result = author(item)
    assert result.artifact is None
    assert "placeholder" in str(result).lower()


def test_changing_only_the_wording_invalidates_the_check_evidence():
    _, _, result = author(force_and_motion())
    artifact = result.artifact
    evidence = result.attempts[0].executions[0].evidence
    candidate = artifact.template.model_copy(deep=True)
    candidate.item.question_template += " Explain your reasoning."
    with pytest.raises(ValueError, match="different Physics draft"):
        PhysicsTaskDomain().finalize_checked_template(
            candidate, [evidence], advisory_checks=frozenset()
        )


def test_unavailable_initial_seed_keeps_the_artifact_reviewable(monkeypatch):
    _, domain, result = author(force_and_motion())
    artifact = result.artifact
    assert artifact is not None
    monkeypatch.setattr(
        "edcraft_validator.domains.physics.authored_tasks.MAX_GENERATION_TRIES", 0
    )
    view = domain.review_view(artifact)
    assert view is not None and not view.case_previews
    assert view.candidate["item"]["question_template"]
    assert any("another seed" in warning for warning in view.warnings)


def test_saved_wordless_candidate_keeps_its_digest_but_cannot_be_newly_authored():
    item = force_and_motion()
    del item["question_template"]
    item["distractors"] = item["distractors"][:2]
    saved = PhysicsTaskCandidate(
        template_id="saved-cart", difficulty="medium", item=item
    )
    # Fingerprint from the pre-wording validator for this saved candidate.
    assert content_sha256(saved) == (
        "dc28441858fcce225d2290a2681c4d1d1c16ad445cbfec8acc9bfb26e1a55ced"
    )
    with pytest.raises(ValidationError, match="question_template"):
        PhysicsTaskProposal.model_validate({"item": item})


def test_reference_computation_has_no_access_to_the_authored_options():
    from fractions import Fraction

    from edcraft_validator.domains.execution_engine import ExecutionEngine
    from edcraft_validator.domains.physics import reference as physics
    from edcraft_validator.domains.physics.reference import (
        PhysicsProblem,
        PhysicsQuantity,
        Step,
    )

    engine: ExecutionEngine[
        PhysicsProblem, dict[str, Fraction], PhysicsQuantity, dict[str, Fraction]
    ] = physics

    problem = PhysicsProblem(
        {"V": "V", "R": "Ω"},
        (
            Step(name="I", law="ohmic_current", inputs=["V", "R"]),
            Step(name="P", law="resistive_power", inputs=["I", "R"]),
        ),
    )
    reference = engine.compute(problem, {"V": Fraction(18), "R": Fraction(6)})
    assert reference.answer.value == Fraction(54)
    assert reference.answer.unit == "W"
    assert reference.steps["I"] == Fraction(3)
