"""Chemistry generation prompt tests."""

from __future__ import annotations

import json

import pytest
from authoring_helpers import CandidateProposalProvider

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.chemistry.catalogue import load_catalogue
from edcraft_validator.domains.chemistry.chemistry_domain import LegacyChemistryDomain
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateContent,
    ChemistryTemplateRequest,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_BALANCE_TOOL,
    CHEMISTRY_CONTENT_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
    STEM_INSTRUCTION,
)
from edcraft_validator.domains.chemistry.prompt_builder import (
    CHEMISTRY_TEMPLATE_PROMPT_VERSION,
    CHEMISTRY_TEMPLATE_SYSTEM_PROMPT,
    build_chemistry_generation_request,
)
from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
from edcraft_validator.llm.tool_context import constrained_check_plan

_OBTAIN_HALF_LIFE = (
    "Give an H2 first-order concentration and time question and ask "
    "students to obtain the half-life."
)


def request() -> ChemistryTemplateRequest:
    return ChemistryTemplateRequest(
        prompt="Create a balancing question about burning fuels.",
        difficulty="medium",
        num_distractors=3,
    )


def test_prompt_lists_every_family_and_reaction_id():
    generation_request = build_chemistry_generation_request(request())
    user_message = generation_request.messages[1]["content"]
    catalogue = load_catalogue()

    for family in catalogue.families:
        assert family.id in user_message
        assert family.title in user_message
    for reaction in catalogue.reactions:
        assert reaction.id in user_message
    assert catalogue.catalogue_version in user_message


def test_system_prompt_states_the_stem_sentence_and_required_checks():
    assert STEM_INSTRUCTION in CHEMISTRY_TEMPLATE_SYSTEM_PROMPT
    assert CHEMISTRY_BALANCE_TOOL in CHEMISTRY_TEMPLATE_SYSTEM_PROMPT
    assert CHEMISTRY_OPTIONS_TOOL in CHEMISTRY_TEMPLATE_SYSTEM_PROMPT
    assert "advisory" in CHEMISTRY_TEMPLATE_SYSTEM_PROMPT


def test_system_prompt_removes_the_lead_in_and_declares_the_family_context():
    prompt = CHEMISTRY_TEMPLATE_SYSTEM_PROMPT

    assert "LEAD-IN" not in prompt
    assert "lead_in" not in prompt
    assert "family's curated description" in prompt
    assert "You do not write that sentence" in prompt


def test_generation_request_uses_the_chemistry_response_contract():
    generation_request = build_chemistry_generation_request(request())

    assert generation_request.schema_name == "template_proposal_and_check_plan"
    assert generation_request.check_argument_models == ()
    assert generation_request.prompt_version == (
        f"{CHEMISTRY_TEMPLATE_PROMPT_VERSION}+response-v1"
    )
    assert generation_request.messages[0]["role"] == "system"
    assert generation_request.messages[1]["role"] == "user"
    assert "Requested difficulty: medium" in generation_request.messages[1]["content"]
    assert "Required usable distractors: 3" in generation_request.messages[1]["content"]
    assert (
        "Candidate distractor recipes to supply: 6"
        in generation_request.messages[1]["content"]
    )


def test_system_prompt_asks_for_several_reactions_per_template():
    prompt = CHEMISTRY_TEMPLATE_SYSTEM_PROMPT

    assert "repeats the same question for every" in prompt
    assert "at least three where the family" in prompt
    assert "only when\n  the request names one specific reaction" in prompt


def test_obtain_half_life_uses_only_resolved_contexts_and_concept_schema():
    resolved = build_chemistry_generation_request(
        ChemistryTemplateRequest(prompt=_OBTAIN_HALF_LIFE, difficulty="medium")
    )
    user = resolved.messages[1]["content"]
    assert _OBTAIN_HALF_LIFE in user
    assert "calc-half-life-one-interval" in user
    assert "calc-half-life-two-intervals" in user
    assert "Syllabus skill index" not in user
    assert "Families and reactions" not in user
    assert "reactant_1_mmol" not in resolved.messages[0]["content"]
    schema = json.dumps(resolved.response_model.model_json_schema())
    assert "chem-concept/0.1" in schema
    assert "chem-unsupported/0.1" in schema
    assert "chem-balance/0.1" not in schema
    assert "chem-yield/0.1" not in schema


def test_neighbour_requests_keep_the_full_authoring_route():
    for text in (
        "Give a first-order question asking students to obtain concentration at "
        "a given time from a supplied half-life.",
        "Use first-order concentration and time data to obtain the reaction order.",
    ):
        offered = build_chemistry_generation_request(
            ChemistryTemplateRequest(prompt=text, difficulty="medium")
        )
        assert offered.messages[0]["content"] == CHEMISTRY_TEMPLATE_SYSTEM_PROMPT
        assert "Syllabus skill index" in offered.messages[1]["content"]
        schema = json.dumps(offered.response_model.model_json_schema())
        assert "chem-balance/0.1" in schema
        assert "chem-yield/0.1" in schema
        assert "chem-unsupported/0.1" in schema


def test_obtain_half_life_preserves_explicit_measurements():
    text = (
        "Give an H2 first-order concentration and time question using data from "
        "0.75 mol dm⁻³ to 0.375 mol dm⁻³ in 30 s. Ask students to obtain the half-life."
    )
    with pytest.raises(UnsupportedAuthoringRequest, match="supplied measurements"):
        build_chemistry_generation_request(
            ChemistryTemplateRequest(prompt=text, difficulty="medium")
        )


def test_compact_wire_schema_authors_through_the_existing_workflow():
    class WireProvider(CandidateProposalProvider):
        def generate(self, request):
            authored = super().generate(request)
            wire = constrained_check_plan(
                request.response_model,
                request.offered_tool_names,
                request.check_argument_models,
            )
            parsed = wire.model_validate_json(authored.model_dump_json())
            return request.response_model.model_validate_json(parsed.model_dump_json())

    ids = ["calc-half-life-one-interval", "calc-half-life-two-intervals"]
    proposal = ChemistryTemplateContent.model_validate(
        {
            "item": {
                "schema_version": "chem-concept/0.1",
                "family": "reaction_kinetics",
                "parameters": [{"name": "context", "values": ids}],
                "target": {"kind": "concept"},
                "answer_recipe": {"kind": "concept_key"},
                "distractors": [
                    {"kind": "concept_alternative", "index": index}
                    for index in range(1, 7)
                ],
            }
        }
    )
    provider = WireProvider(
        proposal, checks=(CHEMISTRY_CONTENT_TOOL, CHEMISTRY_OPTIONS_TOOL)
    )
    domain = LegacyChemistryDomain()
    result = TemplateApplication(max_correction_attempts=1).author_template(
        ChemistryTemplateRequest(prompt=_OBTAIN_HALF_LIFE, difficulty="medium"),
        domain=domain,
        provider=provider,
    )
    assert result.status == "checked", result.failure
    assert result.artifact is not None
    assert set(result.fixed_plan) == {CHEMISTRY_CONTENT_TOOL, CHEMISTRY_OPTIONS_TOOL}
    preview = domain.generate_question(result.artifact, seed=0)
    assert preview.reaction_id in ids
    assert preview.choices.count(preview.answer) == 1
