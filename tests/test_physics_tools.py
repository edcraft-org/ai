"""MCP registration and call tests for the physics template tools."""

from __future__ import annotations

from typing import Any

import pytest
from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from physics_helpers import SPEC_BUILDERS

from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from edcraft_validator.domains.physics.physics_types import (
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
    PHYSICS_TOOL_VERSION,
)
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.physics_tools import register_physics_tools
from edcraft_validator.validation.check_contracts import ToolEvidence

_TOOL_TAGS = {
    PHYSICS_ITEM_TOOL: "validation:item",
    PHYSICS_OPTIONS_TOOL: "validation:options",
    PHYSICS_TEXT_TOOL: "validation:text",
}


def physics_server() -> FastMCP:
    server = FastMCP("physics test")
    register_physics_tools(server)
    return server


def load(builder: Any) -> PhysicsTemplateSpec:
    return PhysicsTemplateSpec.model_validate(builder())


async def test_tools_are_registered_with_tags_version_and_annotations() -> None:
    tools = {tool.name: tool for tool in await physics_server().list_tools()}

    assert set(tools) == set(_TOOL_TAGS)
    for name, tag in _TOOL_TAGS.items():
        tool = tools[name]
        assert tool.version == PHYSICS_TOOL_VERSION
        assert {"domain:physics", tag} <= set(tool.tags or ())
        assert tool.description
        annotations = tool.annotations
        assert annotations is not None
        assert annotations.read_only_hint is True
        assert annotations.destructive_hint is False
        assert annotations.idempotent_hint is True
        assert annotations.open_world_hint is False


@pytest.mark.parametrize("builder", SPEC_BUILDERS)
def test_each_tool_returns_passing_evidence(builder: Any) -> None:
    template = load(builder).model_dump(mode="json")
    server = physics_server()

    with FastMcpToolClient(server) as client:
        for name in (PHYSICS_ITEM_TOOL, PHYSICS_OPTIONS_TOOL):
            payload = client.call_tool(name, {"template": template})
            evidence = ToolEvidence.model_validate(payload)
            assert evidence.tool == name
            assert evidence.version == PHYSICS_TOOL_VERSION
            assert evidence.status == "passed"
            assert evidence.details["checking_mode"] == "property_based"

        payload = client.call_tool(PHYSICS_TEXT_TOOL, {"template": template})
        evidence = ToolEvidence.model_validate(payload)
        assert evidence.tool == PHYSICS_TEXT_TOOL
        assert evidence.status == "passed"


def test_a_timeout_at_the_limit_is_accepted() -> None:
    template = load(SPEC_BUILDERS[0]).model_dump(mode="json")

    with FastMcpToolClient(physics_server()) as client:
        payload = client.call_tool(
            PHYSICS_ITEM_TOOL,
            {"template": template, "timeout_seconds": 30},
        )

    assert ToolEvidence.model_validate(payload).status == "passed"


def test_a_timeout_above_the_limit_is_rejected() -> None:
    template = load(SPEC_BUILDERS[0]).model_dump(mode="json")

    with FastMcpToolClient(physics_server()) as client:
        for name in (PHYSICS_ITEM_TOOL, PHYSICS_OPTIONS_TOOL):
            with pytest.raises(ToolError, match="less_than_equal"):
                client.call_tool(
                    name,
                    {"template": template, "timeout_seconds": 31},
                )
