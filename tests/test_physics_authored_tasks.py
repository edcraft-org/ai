from copy import deepcopy

import pytest

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.domain_modes import load_artifact
from edcraft_validator.domains.physics.authored_tasks import PhysicsTaskDomain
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
    assert "Step 1" in question.question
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
