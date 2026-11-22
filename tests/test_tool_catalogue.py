"""Discover tools by domain tags and retain one catalogue per authoring job."""

import copy
from dataclasses import FrozenInstanceError

import pytest
from pydantic import BaseModel

from edcraft_validator.application.authoring_contracts import AuthoringFailure
from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.llm.llm_contracts import ToolCatalogueSnapshot
from edcraft_validator.mcp.catalogue import (
    resolve_domain_tools,
)
from edcraft_validator.mcp.client import FastMcpToolClient


class RecordingCatalogue:
    def __init__(self, tools):
        self.tools = tools
        self.calls = 0

    def list_tools(self):
        self.calls += 1
        return self.tools


class EmptyRequest(BaseModel):
    pass


def definition(name, domains=("code",)):
    return {
        "name": name,
        "description": f"Check {name}",
        "inputSchema": {"type": "object", "properties": {"candidate": {}}},
        "outputSchema": {"type": "object", "properties": {"status": {}}},
        "_meta": {
            "fastmcp": {
                "version": "1.0",
                "tags": [f"domain:{domain}" for domain in domains],
            }
        },
    }


def capability_definition(name, capability):
    definition_ = definition(name, domains=())
    definition_["_meta"]["fastmcp"]["tags"] = [f"capability:{capability}"]
    return definition_


def test_code_domain_resolves_real_tagged_mcp_definitions():
    from edcraft_validator.domains.code.code_domain import CodeDomain

    with FastMcpToolClient() as client:
        tools = resolve_domain_tools(
            "code", client, capabilities=CodeDomain.capabilities
        )

    assert [tool["name"] for tool in tools] == [
        "assess_template_difficulty",
        "assess_template_relevance",
        "code_require_features",
        "code_validate_answers_and_distractors",
        "code_verify_authored_h2_trace",
        "code_verify_template_structure",
    ]
    assert all(tool["description"] for tool in tools)
    domain_tools = [tool for tool in tools if tool["name"].startswith("code_")]
    assert all(
        "candidate" in tool["inputSchema"]["properties"] for tool in domain_tools
    )
    assert all("status" in tool["outputSchema"]["properties"] for tool in tools)
    assert all(tool["_meta"]["fastmcp"]["version"] for tool in tools)
    assert CodeDomain.capabilities == frozenset({"difficulty", "template-relevance"})


def test_domain_tags_filter_tools_and_allow_shared_tools():
    catalogue = RecordingCatalogue(
        [
            definition("math_only", ("math",)),
            definition("shared", ("code", "math")),
            definition("untagged", ()),
            definition("code_only"),
        ]
    )
    assert [tool["name"] for tool in resolve_domain_tools("code", catalogue)] == [
        "code_only",
        "shared",
    ]
    assert [tool["name"] for tool in resolve_domain_tools("math", catalogue)] == [
        "math_only",
        "shared",
    ]


def test_new_tagged_tool_is_discovered_without_a_domain_tool_list():
    catalogue = RecordingCatalogue([definition("original")])
    assert [tool["name"] for tool in resolve_domain_tools("code", catalogue)] == [
        "original"
    ]
    catalogue.tools.append(definition("new_check"))
    assert [tool["name"] for tool in resolve_domain_tools("code", catalogue)] == [
        "new_check",
        "original",
    ]


def test_capability_tags_are_visible_only_when_the_domain_opts_in():
    catalogue = RecordingCatalogue(
        [
            definition("domain_check"),
            capability_definition("shared_check", "template-relevance"),
            capability_definition("other_shared", "other-capability"),
        ]
    )

    assert [tool["name"] for tool in resolve_domain_tools("code", catalogue)] == [
        "domain_check"
    ]
    assert [
        tool["name"]
        for tool in resolve_domain_tools(
            "code", catalogue, capabilities={"template-relevance"}
        )
    ] == ["domain_check", "shared_check"]


def test_real_math_capabilities_offer_the_shared_relevance_tool():
    from edcraft_validator.domains.math.math_domain import MathDomain

    with FastMcpToolClient() as client:
        tools = resolve_domain_tools(
            "math", client, capabilities=MathDomain.capabilities
        )

    names = [tool["name"] for tool in tools]
    assert "assess_template_relevance" in names
    assert "assess_template_difficulty" in names
    assert "math_assess_template_relevance" not in names
    assert MathDomain.capabilities == frozenset({"difficulty", "template-relevance"})


@pytest.mark.parametrize(
    ("listed", "message"),
    [
        ([], "no MCP tools tagged for domain: code"),
        ([definition("math_only", ("math",))], "no MCP tools tagged for domain: code"),
        ([definition("untagged", ())], "no MCP tools tagged for domain: code"),
        ([definition("check"), definition("check")], "duplicate MCP tools: check"),
    ],
)
def test_bad_catalogue_stops_before_generation(listed, message):
    catalogue = RecordingCatalogue(listed)

    class Domain:
        name = "code"
        capabilities = frozenset()

        def generation_request(self, request):
            pytest.fail("invalid catalogues must stop before prompt construction")

    class Provider:
        provider = "scripted"
        model = "scripted"

        def generate(self, request):
            pytest.fail("invalid catalogues must stop before model generation")

    with pytest.raises(AuthoringFailure, match=message) as failure:
        TemplateApplication(tool_catalogue=catalogue).create_validated_template(
            EmptyRequest(), domain=Domain(), provider=Provider()
        )
    assert catalogue.calls == 1
    assert failure.value.result.failure.stage == "configuration"
    assert failure.value.result.failure.code == "MCP_CATALOGUE_ERROR"
    assert failure.value.result.usage.model_call_count == 0


def test_resolution_reads_once_and_copies_full_definitions():
    original = definition("check")
    catalogue = RecordingCatalogue([original])
    resolved = resolve_domain_tools("code", catalogue)
    expected = copy.deepcopy(original)
    original["description"] = "changed after resolution"
    original["inputSchema"]["properties"].clear()

    assert catalogue.calls == 1
    assert resolved == (expected,)


def test_snapshot_cannot_be_changed_through_its_fields_or_returned_definitions():
    source = definition("check")
    snapshot = ToolCatalogueSnapshot.from_definitions((source,))
    source["description"] = "changed after snapshot"
    copy_of_definitions = snapshot.definitions()
    copy_of_definitions[0]["inputSchema"]["properties"].clear()

    with pytest.raises(FrozenInstanceError):
        snapshot.names = ("other",)
    assert snapshot.names == ("check",)
    assert snapshot.definitions()[0]["description"] == "Check check"
    assert "candidate" in snapshot.definitions()[0]["inputSchema"]["properties"]
