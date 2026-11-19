"""Independent worked examples for the 2026 H2 syllabus families."""

import pytest

from edcraft_validator.domains.h2.catalogue import family_for


@pytest.mark.parametrize(
    "subject,number,answer",
    [
        ("math", "1.1", "7"),
        ("math", "3.3", "4"),
        ("math", "5.4", "4/3"),
        ("code", "1.2", "3"),
        ("code", "3.1", "5"),
    ],
)
def test_worked_examples(subject, number, answer):
    """Each family's first concrete input has a hand-calculated key."""
    item = family_for(subject, number).render(0)
    assert item.answer == answer
    from edcraft_validator.domains.h2.checks import verify
    from edcraft_validator.domains.h2.schemas import Candidate

    candidate = Candidate(
        subject=subject,
        family=number,
        template_id="check",
        difficulty="medium",
        required=3,
        example_answer=answer,
    )
    result = verify(candidate)
    assert result.status == "passed", result.findings
    chosen = [item.distractors[i] for i in result.details["selected_slots"]]
    assert answer not in chosen
    assert len(set(chosen)) == len(chosen) == 3


@pytest.mark.parametrize(
    "subject,number,answer", [("math", "1.1", "7"), ("code", "1.2", "3")]
)
def test_author_check_reload_and_expand(subject, number, answer):
    from edcraft_validator.application.template_workflow import TemplateApplication
    from edcraft_validator.domains.domain_modes import load_artifact
    from edcraft_validator.domains.domain_registry import create_domain
    from edcraft_validator.domains.h2.checks import CHECK_NAME
    from edcraft_validator.mcp.client import FastMcpToolClient
    from edcraft_validator.mcp.server import create_validation_server

    class Provider:
        provider = "stub"
        model = "worked-example"

        def generate(self, request):
            return request.response_model.model_validate(
                {
                    "proposal": {"family": number, "example_answer": answer},
                    "checks": [{"name": CHECK_NAME, "arguments": {}}],
                }
            )

    domain = create_domain(subject)
    request = domain.request_model(prompt=f"H2 topic {number}", difficulty="medium")
    app = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server()),
        max_correction_attempts=0,
    )
    result = app.author_template(request, domain=domain, provider=Provider())
    assert result.status == "checked", (result.reason, result.attempts, result.failure)
    saved = load_artifact(domain, result.artifact.model_dump_json())
    assert (
        domain.for_saved_format(saved.format_version).review_view(saved).language
        is None
    )
    q = app.generate_question(saved, domain=domain, seed=19)
    assert q == app.generate_question(saved, domain=domain, seed=19)
    assert len(set(q.choices)) == 4 and q.choices[q.correct_index] == q.answer

    changed = saved.model_copy(update={"family_sha256": "0" * 64})
    with pytest.raises(ValueError, match="checked catalogue revision"):
        app.generate_question(changed, domain=domain, seed=19)
