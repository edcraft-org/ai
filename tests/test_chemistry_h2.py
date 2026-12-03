import json

import pytest
from authoring_helpers import CandidateProposalProvider
from pydantic import ValidationError

from edcraft_validator.application.authoring_api import summarize_authoring
from edcraft_validator.application.template_difficulty import (
    build_template_decision_request,
)
from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.chemistry.chemistry_domain import LegacyChemistryDomain
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateContent,
    ChemistryTemplateRequest,
    ConceptCatalogueSnapshot,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_CONTENT_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
)
from edcraft_validator.domains.chemistry.concept_catalogue import (
    SKILL_CATALOGUE_VERSION,
)
from edcraft_validator.domains.chemistry.difficulty import (
    h2_chemistry_difficulty_rubric,
)
from edcraft_validator.mcp.chemistry_tools import (
    ChemistryToolRequest,
    verify_balance,
    verify_content,
    verify_options,
)
from edcraft_validator.validation.check_names import TEMPLATE_DIFFICULTY_CHECK
from edcraft_validator.validation.distractor_pool import DistractorPoolError


def test_limiting_reactant_yield_checks_saves_and_generates():
    item = {
        "schema_version": "chem-yield/0.1",
        "family": "neutralisation",
        "parameters": [
            {"name": "reaction", "values": ["neutral.h3po4_koh"]},
            {"name": "reactant_1_mmol", "values": [5]},
            {"name": "reactant_2_mmol", "values": [2]},
        ],
        "target": {"kind": "theoretical_yield", "product": "product:1"},
        "answer_recipe": {"kind": "limiting_extent"},
        "distractors": [
            {"kind": "yield_alternative", "method": method}
            for method in (
                "second_extent",
                "sum_extents",
                "multiply_by_1000",
                "divide_by_1000",
                "first_extent",
                "larger_extent",
            )
        ],
    }
    domain = LegacyChemistryDomain()
    request = ChemistryTemplateRequest(
        prompt="Calculate salt yield in mmol", difficulty="medium"
    )
    candidate = domain.build_candidate(
        request, ChemistryTemplateContent.model_validate({"item": item})
    )
    difficulty = domain.tool_bindings(request, candidate, TEMPLATE_DIFFICULTY_CHECK)
    assert difficulty["rubric_id"] == "chemistry-h2"
    assert difficulty["distractor_count"] == 3
    binding = ChemistryToolRequest(template=candidate.template_spec())
    evidence = [verify_balance(binding), verify_options(binding)]
    artifact = domain.finalize_checked_template(
        candidate, evidence, advisory_checks=frozenset()
    )
    loaded = domain.validated_model.model_validate_json(artifact.model_dump_json())
    question = domain.generate_question(loaded, seed=123)
    assert question.answer == "0.67 mmol"
    assert "5 mmol" in question.question and "2 mmol" in question.question
    assert len(set(question.choices)) == 4


def test_concept_catalogue_variants_verify_and_forged_key_fails():
    domain = LegacyChemistryDomain()
    request = ChemistryTemplateRequest(
        prompt="Practise H2 chemical bonding", difficulty="medium"
    )
    proposal = ChemistryTemplateContent.model_validate(
        {
            "item": {
                "schema_version": "chem-concept/0.1",
                "family": "chemical_bonding",
                "parameters": [
                    {
                        "name": "context",
                        "values": ["bond-ammonia", "bond-carbon-dioxide"],
                    }
                ],
                "target": {"kind": "concept"},
                "answer_recipe": {"kind": "concept_key"},
                "distractors": [
                    {"kind": "concept_alternative", "index": index}
                    for index in (4, 2, 3, 1, 5, 6)
                ],
            }
        }
    )
    candidate = domain.build_candidate(request, proposal)
    assert domain.required_checks(candidate) == {
        CHEMISTRY_CONTENT_TOOL,
        CHEMISTRY_OPTIONS_TOOL,
    }
    spec = candidate.template_spec()
    binding = ChemistryToolRequest(template=spec)
    artifact = domain.finalize_checked_template(
        candidate,
        [verify_content(binding), verify_options(binding)],
        advisory_checks=frozenset(),
    )
    loaded = domain.validated_model.model_validate_json(artifact.model_dump_json())
    review = domain.review_view(loaded)
    assert review is not None
    assert review.case_previews is not None
    assert [
        (case.case_id, case.question, case.answer) for case in review.case_previews
    ] == [
        (context.id, context.question, context.answer)
        for context in loaded.template.catalogue.contexts
    ]
    assert [recipe.index for recipe in loaded.template.item.distractors] == [4, 2, 3]
    for case, context in zip(
        review.case_previews, loaded.template.catalogue.contexts, strict=True
    ):
        assert case.key_source == "catalogue"
        assert case.key_evidence is None
        assert case.choices is not None
        assert case.choices.count(case.answer) == 1
        assert [choice for choice in case.choices if choice != case.answer] == [
            context.alternatives[index - 1] for index in (4, 2, 3)
        ]

    first_question = domain.generate_question(loaded, seed=0)
    first_case = next(
        case
        for case in review.case_previews
        if case.case_id == first_question.reaction_id
    )
    assert first_case.choices == first_question.choices
    variants = [domain.generate_question(loaded, seed=seed) for seed in range(16)]
    assert {question.answer for question in variants} == {
        "Trigonal pyramidal",
        "Linear",
    }
    assert all(len(set(question.choices)) == 4 for question in variants)
    difficulty = domain.tool_bindings(request, candidate, TEMPLATE_DIFFICULTY_CHECK)
    assert difficulty["rubric_id"] == "chemistry-h2"
    sample = variants[0]
    guidance = build_template_decision_request(
        rubric=h2_chemistry_difficulty_rubric(),
        question_payload=json.dumps(
            {"question": sample.question, "choices": sample.choices}
        ),
    )
    assert guidance.schema_name == "chemistry_h2_difficulty_decision"
    assert "ordinary calculator" in guidance.messages[0]["content"]
    assert json.loads(guidance.messages[1]["content"])["question"] == sample.question

    assert isinstance(spec.catalogue, ConceptCatalogueSnapshot)
    first, second = spec.catalogue.contexts
    forged = first.model_copy(update={"answer": "Octahedral"})
    tampered = spec.model_copy(
        update={
            "catalogue": spec.catalogue.model_copy(
                update={"contexts": [forged, second]}
            )
        }
    )
    report = verify_content(ChemistryToolRequest(template=tampered))
    assert report.status == "failed"
    assert report.findings[0].code == "CHEM_CONCEPT_MISMATCH"


def test_explicit_unsupported_format_cannot_form_candidate():
    domain = LegacyChemistryDomain()
    request = ChemistryTemplateRequest(prompt="Mark a drawing", difficulty="medium")
    proposal = ChemistryTemplateContent.model_validate(
        {
            "item": {
                "schema_version": "chem-unsupported/0.1",
                "reason": "Requires marking a drawing",
            }
        }
    )
    with pytest.raises(ValueError, match="Unsupported chemistry request"):
        domain.build_candidate(request, proposal)


def test_explicit_unknown_h2_skill_cannot_route_to_another_valid_context():
    request = ChemistryTemplateRequest(
        prompt="H2 skill 99.a-1 practise this exact skill", difficulty="medium"
    )
    with pytest.raises(ValueError, match="Unknown 9476 skill"):
        LegacyChemistryDomain().generation_request(request)


def test_explicit_h2_skill_saves_and_regenerates_only_vetted_contexts():
    domain = LegacyChemistryDomain()
    request = ChemistryTemplateRequest(
        prompt="H2 skill 1.d-1. Use both vetted variants.", difficulty="medium"
    )
    offered = domain.generation_request(request).messages[-1]["content"]
    assert "skill-1-d-1-a" in offered and "skill-1-d-1-b" in offered
    assert "skill-1-a-1-b" not in offered
    item = {
        "schema_version": "chem-concept/0.1",
        "family": "atomic_structure",
        "parameters": [
            {"name": "context", "values": ["skill-1-a-1-a", "skill-1-d-1-b"]}
        ],
        "target": {"kind": "concept"},
        "answer_recipe": {"kind": "concept_key"},
        "distractors": [
            {"kind": "concept_alternative", "index": index} for index in range(1, 7)
        ],
    }
    with pytest.raises(DistractorPoolError, match="requested 9476 skill 1.d-1"):
        domain.build_candidate(
            request, ChemistryTemplateContent.model_validate({"item": item})
        )

    item["parameters"] = [
        {"name": "context", "values": ["skill-1-d-1-a", "skill-1-d-1-b"]}
    ]
    proposal = ChemistryTemplateContent.model_validate({"item": item})
    candidate = domain.build_candidate(request, proposal)
    spec = candidate.template_spec()
    assert spec.catalogue.catalogue_version == SKILL_CATALOGUE_VERSION
    assert len(proposal.item.distractors) == 6
    assert len(candidate.item.distractors) == 3
    binding = ChemistryToolRequest(template=spec)
    artifact = domain.finalize_checked_template(
        candidate,
        [verify_content(binding), verify_options(binding)],
        advisory_checks=frozenset(),
    )
    loaded = domain.validated_model.model_validate_json(artifact.model_dump_json())
    view = domain.review_view(loaded)
    assert view is not None and view.case_previews is not None
    assert all(
        case.key_evidence == ["separate_reference"] for case in view.case_previews
    )

    # An older snapshot can use the same context ID with different content.
    older = loaded.model_dump(mode="json")
    older["template"]["catalogue"]["contexts"][0]["question"] += " Select one option."
    older_view = domain.review_view(domain.validated_model.model_validate(older))
    assert older_view is not None and older_view.case_previews is not None
    assert older_view.case_previews[0].key_evidence is None
    assert older_view.case_previews[1].key_evidence == ["separate_reference"]
    variants = [domain.generate_question(loaded, seed=seed) for seed in range(16)]
    assert {variant.answer for variant in variants} == {
        "12, 13, 12",
        "17 protons, 20 neutrons, 18 electrons",
    }
    assert all(len(set(variant.choices)) == 4 for variant in variants)


def test_unspecified_h2_skill_practice_keeps_normal_catalogue_route():
    domain = LegacyChemistryDomain()
    request = ChemistryTemplateRequest(
        prompt="H2 skill practice in chemistry", difficulty="medium"
    )
    offered = domain.generation_request(request).messages[-1]["content"]
    assert "atomic_structure" in offered


def test_skill_search_previews_molar_mass_cases_and_real_family():
    request = ChemistryTemplateRequest(
        prompt="Calculate molar mass from gas mass, volume, pressure and temperature.",
        difficulty="medium",
    )
    messages = LegacyChemistryDomain().generation_request(request).messages
    assert "numeric answers in curated calculation contexts" in messages[0]["content"]
    offered = messages[-1]["content"]
    preview = offered.split("Syllabus skill index", 1)[0]
    assert "3.c-2 | family gaseous_state" in preview
    assert "skill-3-c-2-a | A gas sample of mass" in preview


def ionisation_proposal(family, contexts):
    return ChemistryTemplateContent.model_validate_json(
        json.dumps(
            {
                "item": {
                    "schema_version": "chem-concept/0.1",
                    "family": family,
                    "parameters": [{"name": "context", "values": contexts}],
                    "target": {"kind": "concept"},
                    "answer_recipe": {"kind": "concept_key"},
                    "distractors": [
                        {"kind": "concept_alternative", "index": index}
                        for index in range(1, 7)
                    ],
                }
            }
        )
    )


def test_skill_id_alias_is_canonicalised_only_for_new_proposals():
    domain = LegacyChemistryDomain()
    contexts = ["skill-1-j-1-a", "skill-1-j-1-b"]
    request = ChemistryTemplateRequest(
        prompt="H2 skill 1.j-1. Use both successive ionisation cases.",
        difficulty="hard",
    )
    proposal = ionisation_proposal("1.j-1", contexts)
    assert proposal == ionisation_proposal("atomic_structure", contexts)
    candidate = domain.build_candidate(request, proposal)
    binding = ChemistryToolRequest(template=candidate.template_spec())
    artefact = domain.finalize_checked_template(
        candidate,
        [verify_content(binding), verify_options(binding)],
        advisory_checks=frozenset(),
    )
    saved = artefact.model_dump(mode="json")
    assert saved["template"]["item"]["family"] == "atomic_structure"
    assert saved["template"]["catalogue"]["family"]["id"] == "atomic_structure"
    domain.validated_model.model_validate(saved)

    saved["template"]["item"]["family"] = "1.j-1"
    with pytest.raises(ValidationError, match="does not match item family"):
        domain.validated_model.model_validate(saved)
    saved["template"]["catalogue"]["family"]["id"] = "1.j-1"
    with pytest.raises(ValidationError, match="belong to the declared topic"):
        domain.validated_model.model_validate(saved)


@pytest.mark.parametrize(
    ("family", "second_context"),
    [
        ("99.j-1", "skill-1-j-1-b"),
        ("1.J-1", "skill-1-j-1-b"),
        ("periodic_table", "skill-1-j-1-b"),
        ("1.j-1", "skill-1-d-1-b"),
        ("1.j-1", "skill-3-c-2-a"),
        ("1.j-1", "unknown-context"),
        ("1.e-1", "skill-1-j-1-b"),
    ],
)
def test_skill_alias_rejects_wrong_family_or_context(family, second_context):
    with pytest.raises(ValidationError):
        ionisation_proposal(family, ["skill-1-j-1-a", second_context])


def test_direct_practical_performance_has_no_mcq_proposal():
    request = ChemistryTemplateRequest(
        prompt="H2 skill 6.practical-data-9. Assess practical handling.",
        difficulty="medium",
    )
    with pytest.raises(ValueError, match="needs assessment beyond this MCQ"):
        LegacyChemistryDomain().generation_request(request)


@pytest.mark.parametrize(
    ("prompt", "status", "code", "attempts"),
    [
        (
            "Grade the actual pipette technique.",
            "needs_review",
            "UNSUPPORTED_REQUEST",
            1,
        ),
        (
            "H2 skill 6.practical-data-9. Assess practical handling.",
            "needs_review",
            "UNSUPPORTED_REQUEST",
            0,
        ),
        ("H2 skill 99.a-1. Generate practice.", "error", "ValueError", 0),
    ],
)
def test_workflow_distinguishes_intentional_declines_from_invalid_requests(
    prompt, status, code, attempts
):
    decline = ChemistryTemplateContent.model_validate(
        {
            "item": {
                "schema_version": "chem-unsupported/0.1",
                "reason": "Requires observation of equipment handling",
            }
        }
    )
    provider = CandidateProposalProvider(decline, checks=(CHEMISTRY_CONTENT_TOOL,))
    request = ChemistryTemplateRequest(prompt=prompt, difficulty="medium")
    report = TemplateApplication(max_correction_attempts=2).author_template(
        request, domain=LegacyChemistryDomain(), provider=provider
    )
    assert report.status == status
    assert report.failure is not None and report.failure.code == code
    assert report.artifact is None
    assert len(report.attempts) == attempts
    assert len(report.model_calls) == attempts
    assert all(not attempt.executions for attempt in report.attempts)
    public = summarize_authoring(report)
    assert public.error is not None
    if code == "UNSUPPORTED_REQUEST":
        assert public.error.code == code
        assert public.error.message == report.reason
