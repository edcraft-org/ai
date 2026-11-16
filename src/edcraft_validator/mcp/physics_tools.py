"""Physics-domain template checks for the authoring flow.

The tools re-run the exact per-combination checks that gate a saved physics
template: the answer recipe, the distractors, and the stem. All arithmetic is
exact over finite parameter families, so the work runs in process under the
shared property-check budget.
"""

from __future__ import annotations

from typing import Annotated

from fastmcp import FastMCP
from pydantic import Field

from edcraft_validator.domains.physics.checks import (
    validate_options,
    verify_item,
    verify_text,
)
from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from edcraft_validator.domains.physics.physics_types import (
    MAX_TOOL_TIMEOUT_SECONDS,
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
    PHYSICS_TOOL_VERSION,
)
from edcraft_validator.validation.check_contracts import ToolEvidence

_ANNOTATIONS = {
    "readOnlyHint": True,
    "destructiveHint": False,
    "idempotentHint": True,
    "openWorldHint": False,
}


def register_physics_tools(server: FastMCP) -> None:
    """Register the three physics template checks."""

    @server.tool(
        name=PHYSICS_ITEM_TOOL,
        version=PHYSICS_TOOL_VERSION,
        tags={"domain:physics", "validation:item"},
        annotations=dict(_ANNOTATIONS),
        description=(
            "Check a physics template's answer recipe for every sampled "
            "parameter combination: the template must not be contradictory, the "
            "recipe must evaluate exactly to F_net / m, m a, F_net / a or the "
            "missing force with the target's dimension, and the correct value "
            "must show exactly at the declared decimal places. Small domains are "
            "covered completely and large ones are sampled under a fixed budget."
        ),
    )
    async def physics_verify_item(
        template: PhysicsTemplateSpec,
        timeout_seconds: Annotated[
            float, Field(gt=0, le=MAX_TOOL_TIMEOUT_SECONDS)
        ] = 30.0,
    ) -> ToolEvidence:
        return verify_item(template, timeout_seconds=timeout_seconds)

    @server.tool(
        name=PHYSICS_OPTIONS_TOOL,
        version=PHYSICS_TOOL_VERSION,
        tags={"domain:physics", "validation:options"},
        annotations=dict(_ANNOTATIONS),
        description=(
            "Check a physics template's multiple-choice options over the same "
            "sampled parameter combinations: every distractor recipe must be "
            "defined, differ from the correct answer, repeat no earlier option "
            "after rendering, show exactly at the declared decimals, and stay "
            "physical for magnitude answers. A distractor's dimension is reported "
            "but does not fail it, because unit slips are the misconception."
        ),
    )
    async def physics_validate_options(
        template: PhysicsTemplateSpec,
        timeout_seconds: Annotated[
            float, Field(gt=0, le=MAX_TOOL_TIMEOUT_SECONDS)
        ] = 30.0,
    ) -> ToolEvidence:
        return validate_options(template, timeout_seconds=timeout_seconds)

    @server.tool(
        name=PHYSICS_TEXT_TOOL,
        version=PHYSICS_TOOL_VERSION,
        tags={"domain:physics", "validation:text"},
        annotations=dict(_ANNOTATIONS),
        description=(
            "Check a physics template's stem text: every declared parameter must "
            "appear exactly once as a placeholder, no other placeholder or stray "
            "brace may appear, no digit may sit outside a placeholder, and the "
            "stem must not contain a question mark because the application adds "
            "the question sentence itself."
        ),
    )
    async def physics_verify_text(template: PhysicsTemplateSpec) -> ToolEvidence:
        return verify_text(template)
