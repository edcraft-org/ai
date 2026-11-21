"""Independent worked examples for the 2026 H2 syllabus families."""

import pytest

from edcraft_validator.domains.h2.catalogue import family_for
from edcraft_validator.domains.h2.domain import H2Domain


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
def test_legacy_check_reload_and_expand(subject, number, answer):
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
    result = app.author_template(request, domain=H2Domain(subject), provider=Provider())
    assert result.status == "checked", (result.reason, result.attempts, result.failure)
    saved = load_artifact(domain, result.artifact.model_dump_json())
    assert (
        domain.for_saved_format(saved.format_version).review_view(saved).language
        is None
    )
    previews = (
        domain.for_saved_format(saved.format_version).review_view(saved).case_previews
    )
    assert {preview.seed for preview in previews} == {0, 31, 847}
    for preview in previews:
        variant = app.generate_question(saved, domain=domain, seed=preview.seed)
        assert (preview.question, preview.choices, preview.answer) == (
            variant.question,
            variant.choices,
            variant.answer,
        )
    q = app.generate_question(saved, domain=domain, seed=19)
    assert q == app.generate_question(saved, domain=domain, seed=19)
    assert len(set(q.choices)) == 4 and q.choices[q.correct_index] == q.answer

    changed = saved.model_copy(update={"family_sha256": "0" * 64})
    with pytest.raises(ValueError, match="checked catalogue revision"):
        app.generate_question(changed, domain=domain, seed=19)


def test_named_skills_narrow_the_author_schema_and_preserve_teacher_choice():
    from pydantic import ValidationError

    from edcraft_validator.domains.h2.selection import offered_families, proposal_type

    offered = offered_families("code", "H2 skill 1.3.linked-insert. Use a free node.")
    assert offered == ("1.3.linked-insert",)
    with pytest.raises(ValidationError):
        proposal_type(offered)(family="1.3.preorder", example_answer="wrong skill")
    assert family_for("code", "1.3.inorder").render(0).answer == "(2, 3, 4, 5, 6)"
    assert family_for("code", "1.3.preorder").render(0).answer == "(4, 2, 3, 6, 5)"
    assert family_for("code", "1.3.postorder").render(0).answer == "(3, 2, 5, 6, 4)"


def test_declared_unsupported_objective_is_terminal():
    from edcraft_validator.application.template_workflow import TemplateApplication
    from edcraft_validator.domains.domain_registry import create_domain
    from edcraft_validator.domains.h2.checks import CHECK_NAME
    from edcraft_validator.mcp.client import FastMcpToolClient
    from edcraft_validator.mcp.server import create_validation_server

    class DeclinesOralAssessment:
        provider = "stub"
        model = "out-of-format"
        calls = 0

        def generate(self, request):
            self.calls += 1
            return request.response_model.model_validate(
                {
                    "proposal": {
                        "family": "unsupported",
                        "example_answer": "Oral response is outside the catalogue.",
                    },
                    "checks": [{"name": CHECK_NAME, "arguments": {}}],
                }
            )

    domain = create_domain("code")
    author = DeclinesOralAssessment()
    result = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server())
    ).author_template(
        domain.request_model(
            prompt="H2 Assess a student's oral presentation of a database design.",
            difficulty="medium",
        ),
        domain=H2Domain("code"),
        provider=author,
    )
    assert author.calls == 1
    assert (
        result.status == "needs_review" and result.failure.code == "UNSUPPORTED_REQUEST"
    )
    assert result.artifact is None


def test_program_output_preserves_leading_zeroes():
    from edcraft_validator.domains.h2.checks import verify
    from edcraft_validator.domains.h2.schemas import Candidate

    candidate = Candidate(
        subject="code",
        family="2.2.library-io",
        template_id="print",
        difficulty="medium",
        required=3,
        example_answer="008",
    )
    assert verify(candidate).status == "passed"
    assert (
        verify(candidate.model_copy(update={"example_answer": "8"})).status == "failed"
    )


def test_reviewed_subset_qualifies_and_replays_only_its_two_requested_cases():
    from edcraft_validator.application.template_workflow import TemplateApplication
    from edcraft_validator.domains.domain_modes import load_artifact
    from edcraft_validator.domains.domain_registry import create_domain
    from edcraft_validator.domains.h2.checks import CHECK_NAME, verify
    from edcraft_validator.domains.h2.schemas import Candidate
    from edcraft_validator.mcp.client import FastMcpToolClient
    from edcraft_validator.mcp.server import create_validation_server

    family = family_for("math", "6.4.unbiased-estimates")
    selected = [1, 2]  # zero-based immutable catalogue positions; no case zero
    answer = family.render(1).answer
    domain = create_domain("math")

    class SummaryCases:
        provider = "stub"
        model = "worked-example"

        def generate(self, request):
            return request.response_model.model_validate(
                {
                    "proposal": {
                        "family": family.number,
                        "example_answer": answer,
                        "allowed_cases": selected,
                    },
                    "checks": [{"name": CHECK_NAME, "arguments": {}}],
                }
            )

    app = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server()),
        max_correction_attempts=0,
    )
    result = app.author_template(
        domain.request_model(prompt=f"H2 skill {family.number}.", difficulty="hard"),
        domain=H2Domain("math"),
        provider=SummaryCases(),
    )
    assert result.status == "checked", result.reason
    saved = load_artifact(domain, result.artifact.model_dump_json())
    cases = (
        domain.for_saved_format(saved.format_version).review_view(saved).case_previews
    )
    assert [(case.question, case.answer) for case in cases] == [
        (family.render(i).stem, family.render(i).answer) for i in selected
    ]
    for preview, index in zip(cases, selected, strict=True):
        item = family.render(index)
        assert preview.choices == [
            item.answer,
            *(item.distractors[i] for i in saved.selected_slots),
        ]
        assert preview.seed is None
    assert saved.validation.declared_domain_size == 2
    assert {
        app.generate_question(saved, domain=domain, seed=n).parameters["case"]
        for n in range(24)
    } == set(selected)
    defaults = dict(
        subject="math",
        family=family.number,
        template_id="invalid",
        difficulty="hard",
        required=3,
        example_answer=answer,
    )
    for invalid in ([1], [1, 1], [2, 1], [1, 40], []):
        candidate = Candidate(**defaults, allowed_cases=invalid)
        assert verify(candidate).status == "failed"
    native = Candidate(**(defaults | {"family": "6.4"}), allowed_cases=selected)
    assert verify(native).status == "failed"


def test_advisory_uses_qualified_choices():
    import json

    from edcraft_validator.domains.h2.checks import verify
    from edcraft_validator.domains.h2.domain import H2Domain
    from edcraft_validator.domains.h2.schemas import Candidate
    from edcraft_validator.validation.check_names import TEMPLATE_DIFFICULTY_CHECK

    domain = H2Domain("code")
    request = domain.request_model(prompt="H2 skill 1.3.", difficulty="easy")
    candidate = Candidate(
        subject="code",
        family="1.3",
        required=3,
        difficulty="easy",
        template_id="test",
        example_answer=family_for("code", "1.3").render(0).answer,
    )
    evidence = [verify(candidate)]
    checked = domain.finalize_checked_template(
        candidate, evidence, advisory_checks=frozenset()
    )
    payload = json.loads(
        domain.checked_tool_bindings(
            request, candidate, TEMPLATE_DIFFICULTY_CHECK, evidence
        )["question_payload"]
    )
    for seed in (0, 31, 847):
        sample = domain.generate_question(checked, seed=seed)
        assert {"question": sample.question, "choices": sample.choices} in payload


def test_syllabus_reference_within_a_teacher_request():
    from edcraft_validator.domains.domain_registry import create_domain
    from edcraft_validator.domains.h2.domain import H2Domain

    domain = create_domain("code")

    def route(prompt):
        return domain.for_authoring(
            domain.request_model(prompt=prompt, difficulty="easy")
        )

    assert not isinstance(
        route("Please make an H2 Computing question on stacks."), H2Domain
    )
    assert not isinstance(route("Create H2 MCQs about queues."), H2Domain)
    assert route("Trace the value of a Python variable named h2.") is domain


def test_archived_h2_previews_replay_with_their_released_choices():
    import json
    from pathlib import Path

    from edcraft_validator.domains.domain_modes import for_artifact, load_artifact
    from edcraft_validator.domains.domain_registry import create_domain
    from edcraft_validator.domains.h2.catalogue import family_digest

    path = Path(__file__).parent / "fixtures/h2-saved-previews.json"
    # These two families were also released through the Python 3.12 backend.
    # Its default AST dump included empty lists, unlike the study's Python 3.14.
    backend_digests = {
        "1.2.transformations": (
            "79caea80c00666ecba529237cebb6d3f83aab3a171662b3f889ed11b79bd086f"
        ),
        "1.3": "1afda554d4a03fc028ea8d46101a39bf427ffd25cb1385e4bea367382424434e",
    }
    for record in json.loads(path.read_text()):
        domain = create_domain(record["subject"])
        artifact = load_artifact(domain, json.dumps(record["artifact"]))
        expected = record["expected"]
        family = expected["family"]
        assert family_digest(record["subject"], family) == artifact.family_sha256
        mode = for_artifact(domain, artifact)
        for digest in (artifact.family_sha256, backend_digests[family]):
            saved = record["artifact"] | {"family_sha256": digest}
            sample = mode.generate_question(
                load_artifact(domain, json.dumps(saved)), seed=expected["seed"]
            )
            assert sample.model_dump(mode="json") == expected
        tampered = record["artifact"] | {"family_sha256": "0" * 64}
        with pytest.raises(ValueError, match="Restore the checked catalogue revision"):
            mode.generate_question(
                load_artifact(domain, json.dumps(tampered)), seed=expected["seed"]
            )
