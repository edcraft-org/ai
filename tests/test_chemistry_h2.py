import pytest

from edcraft_validator.domains.chemistry.chemistry_domain import ChemistryDomain
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateContent,
    ChemistryTemplateRequest,
    ConceptCatalogueSnapshot,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_CONTENT_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
)
from edcraft_validator.mcp.chemistry_tools import (
    ChemistryToolRequest,
    verify_balance,
    verify_content,
    verify_options,
)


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
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(
        prompt="Calculate salt yield in mmol", difficulty="medium"
    )
    candidate = domain.build_candidate(
        request, ChemistryTemplateContent.model_validate({"item": item})
    )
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
    domain = ChemistryDomain()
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
                    for index in range(1, 7)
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
    variants = [domain.generate_question(loaded, seed=seed) for seed in range(16)]
    assert {question.answer for question in variants} == {
        "Trigonal pyramidal",
        "Linear",
    }
    assert all(len(set(question.choices)) == 4 for question in variants)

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
    domain = ChemistryDomain()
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
