"""Chemistry generation prompt tests."""

from __future__ import annotations

from edcraft_validator.domains.chemistry.catalogue import load_catalogue
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateRequest,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_BALANCE_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
    STEM_INSTRUCTION,
)
from edcraft_validator.domains.chemistry.prompt_builder import (
    CHEMISTRY_TEMPLATE_PROMPT_VERSION,
    CHEMISTRY_TEMPLATE_SYSTEM_PROMPT,
    build_chemistry_generation_request,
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
