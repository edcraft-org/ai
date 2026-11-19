"""Authoring prompt tests for the physics template."""

from __future__ import annotations

import json

from edcraft_validator.domains.physics.checks import (
    validate_options,
    verify_item,
    verify_text,
)
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsTemplateContent,
    PhysicsTemplateRequest,
)
from edcraft_validator.domains.physics.physics_types import (
    PHYSICS_FIDELITY_TOOL,
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
)
from edcraft_validator.domains.physics.prompt_builder import (
    PHYSICS_TEMPLATE_PROMPT_VERSION,
    PHYSICS_TEMPLATE_SYSTEM_PROMPT,
    PHYSICS_WORKED_EXAMPLE,
    build_compact_h2_generation_request,
    build_physics_generation_request,
)


def request() -> PhysicsTemplateRequest:
    return PhysicsTemplateRequest(
        prompt="Author a generic physics multiple-choice template.",
        difficulty="medium",
        num_distractors=4,
    )


def test_prompt_carries_the_version_and_the_four_check_names() -> None:
    generation = build_physics_generation_request(request())
    system = generation.messages[0]["content"]
    user = generation.messages[1]["content"]

    assert PHYSICS_TEMPLATE_PROMPT_VERSION in generation.prompt_version
    assert generation.schema_name == "template_proposal_and_check_plan"
    assert generation.messages[0]["role"] == "system"
    assert generation.messages[1]["role"] == "user"
    assert system == PHYSICS_TEMPLATE_SYSTEM_PROMPT
    assert request().prompt in user
    assert "Required usable distractors: 4" in user
    assert "Candidate distractors to author: exactly 7" in user
    for name in (
        PHYSICS_ITEM_TOOL,
        PHYSICS_OPTIONS_TOOL,
        PHYSICS_TEXT_TOOL,
        PHYSICS_FIDELITY_TOOL,
    ):
        assert name in system
    assert "blind parse-back" in system


def test_the_worked_example_is_valid_and_passes_every_check() -> None:
    content = PhysicsTemplateContent.model_validate(json.loads(PHYSICS_WORKED_EXAMPLE))

    assert content.item.body.target == "acceleration"
    assert len(content.item.body.distractors) == 6
    assert PHYSICS_WORKED_EXAMPLE in PHYSICS_TEMPLATE_SYSTEM_PROMPT
    assert verify_item(content.item).status == "passed"
    assert validate_options(content.item).status == "passed"
    assert verify_text(content.item).status == "passed"


def test_exact_h2_graph_outcome_advertises_a_graph_the_application_provides() -> None:
    graph_request = PhysicsTemplateRequest(
        prompt="H2 Physics 9478 outcome 3(c): infer acceleration from the graph.",
        difficulty="medium",
        num_distractors=3,
    )
    system = build_compact_h2_generation_request(graph_request).messages[0]["content"]
    assert "3c:" in system
    assert "Built-in displayed stimulus: plotted graph" in system
    assert "Select the listed skill in that case" in system
    assert "Use the unsupported proposal" in system

    text_request = graph_request.model_copy(
        update={"prompt": "H2 Physics 9478 outcome 1(b): convert units."}
    )
    text_system = build_compact_h2_generation_request(text_request).messages[0][
        "content"
    ]
    assert "1b:" in text_system
    assert "Built-in displayed stimulus:" not in text_system
