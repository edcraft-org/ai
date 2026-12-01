from types import SimpleNamespace

import pytest
from pydantic import ValidationError

from edcraft_validator.application.material_variants import check_material_variants
from edcraft_validator.domains.domain_support import TemplateRequest
from edcraft_validator.validation.validation_contracts import (
    GenerationWorkerUnavailable,
)


def test_material_sources_preserve_page_and_role_and_reject_empty_passages():
    request = {"prompt": "Trace a Python loop.", "difficulty": "easy"}
    plain = TemplateRequest.model_validate(request)
    assert "materials" not in plain.model_dump()
    passage = {"document": "lecture.pdf", "pages": [2], "text": "    return x \n"}
    sourced = TemplateRequest.model_validate(
        {**request, "materials": {"lecture": [passage]}}
    )
    assert sourced.materials.lecture[0].pages == [2]
    assert sourced.materials.lecture[0].text == passage["text"]
    for change in ({"text": " "}, {"pages": []}, {"pages": [0]}):
        with pytest.raises(ValidationError):
            TemplateRequest.model_validate(
                {**request, "materials": {"lecture": [passage | change]}}
            )


def test_upload_option_shuffle_alone_does_not_establish_new_practice():
    class Domain:
        def generate_question(self, artifact, *, seed):
            return SimpleNamespace(question="Find 2 + 2.", choices=[str(seed), "4"])

    evidence = check_material_variants(Domain(), object())
    assert evidence.status == "failed"
    assert evidence.findings[0].code == "MATERIAL_VARIANTS_REQUIRED"


def test_worker_outage_during_variation_check_stops_authoring():
    class Domain:
        def generate_question(self, artifact, *, seed):
            raise GenerationWorkerUnavailable("Checker is offline")

    with pytest.raises(GenerationWorkerUnavailable, match="offline"):
        check_material_variants(Domain(), object())


def test_upload_accepts_python_variation_in_displayed_function_inputs():
    class Domain:
        def generate_question(self, artifact, *, seed):
            return SimpleNamespace(
                question=SimpleNamespace(
                    question="What does the call return?",
                    code="def f(n): return n+1",
                    inputs={"n": seed},
                )
            )

    evidence = check_material_variants(Domain(), object())
    assert evidence.status == "passed"
    assert evidence.details["seeds"] == [0, 1]


def test_upload_can_revise_a_fixed_problem_and_save_variation_evidence():
    from test_physics_authored_tasks import ScriptedPhysicsAuthor, force_and_motion

    from edcraft_validator.application.template_workflow import TemplateApplication
    from edcraft_validator.domains.physics.physics_domain import PhysicsDomain

    class Author(ScriptedPhysicsAuthor):
        def generate(self, request):
            if request.schema_name == "template_revision":
                assert "MATERIAL_VARIANTS_REQUIRED" in str(request.messages)
                return request.response_model.model_validate(
                    {"item": force_and_motion()}
                )
            return super().generate(request)

    fixed = force_and_motion()
    for parameter in fixed["parameters"]:
        parameter["values"] = parameter["values"][:1]
    domain = PhysicsDomain()
    request = domain.request_model(
        prompt="Ask for final velocity given force, mass, initial speed and time.",
        difficulty="medium",
        num_distractors=2,
        materials={
            "lecture": [
                {
                    "document": "Mechanics",
                    "pages": [2],
                    "text": "Use constant acceleration to find final velocity.",
                }
            ]
        },
    )
    result = TemplateApplication(max_correction_attempts=1).author_template(
        request, domain=domain, provider=Author(fixed)
    )
    assert result.status == "checked", result.reason
    assert [attempt.passed for attempt in result.attempts] == [False, True]
    assert result.artifact is not None
    assert "application_material_variants" in {
        evidence.check for evidence in result.artifact.validation.evidence
    }
    source = result.artifact.authoring.sources[0]
    assert (source.role, source.document, source.pages) == ("lecture", "Mechanics", [2])
    assert len(source.text_sha256) == 64


@pytest.mark.parametrize(
    ("domain", "operation", "source", "expected"),
    [
        (
            "physics",
            "current magnitude",
            "Hooke’s law relates spring force to extension.",
            False,
        ),
        (
            "physics",
            "force magnitude",
            "Hooke’s law relates spring force to extension.",
            True,
        ),
        (
            "chemistry",
            "atom counting",
            "To balance a chemical equation, conserve each element.",
            False,
        ),
        (
            "chemistry",
            "equation balancing",
            "To balance a chemical equation, conserve each element.",
            True,
        ),
        ("math", "evaluate", "Integration by substitution. Let u = 2x + 1.", False),
        ("math", "limit", "Change the limits of integration with the variable.", False),
        ("math", "sample variance", "Write a complex number in polar form.", False),
        (
            "math",
            "differentiation",
            "Use the power rule. Then find a determinant.",
            True,
        ),
    ],
)
def test_the_lecture_itself_must_identify_the_authored_operation(
    domain, operation, source, expected
):
    from edcraft_validator.domains.chemistry.authored_tasks import (
        _SOURCE_CUES as chemistry,
    )
    from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
    from edcraft_validator.domains.math.h2_authoring import _SOURCE_CUES as math
    from edcraft_validator.domains.operation_intent import require_lecture_support
    from edcraft_validator.domains.physics.authored_tasks import _SOURCE_CUES as physics

    request = TemplateRequest(
        prompt="Create a practice question.",
        difficulty="medium",
        materials={
            "lecture": [{"document": "Lecture", "pages": [3], "text": source}],
            "exam": {"document": "Paper", "pages": [1], "text": operation},
        },
    )
    cues = {"physics": physics, "chemistry": chemistry, "math": math}[domain]
    if expected:
        require_lecture_support(request, operation, cues)
    else:
        with pytest.raises(UnsupportedAuthoringRequest, match="Select a passage"):
            require_lecture_support(request, operation, cues)
