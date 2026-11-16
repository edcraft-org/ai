"""Biology MCP tools: pass, failure, error and budget evidence."""

from __future__ import annotations

from typing import Any

import pytest
from biology_helpers import (
    conditional_count_item,
    conditional_count_template,
    first_parameters,
    matching_reconstruction,
    simple_probability_item,
    simple_probability_template,
)
from fastmcp import FastMCP

from edcraft_validator.application.fidelity.engine import default_cache
from edcraft_validator.domains.biology.biology_schemas import (
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.biology.biology_types import (
    BIOLOGY_CROSS_TOOL,
    BIOLOGY_FIDELITY_TOOL,
    BIOLOGY_OPTIONS_TOOL,
)
from edcraft_validator.domains.biology.fidelity import BiologyFidelitySubject
from edcraft_validator.domains.biology.question_generator import render_text
from edcraft_validator.llm.llm_contracts import StructuredGenerationRequest
from edcraft_validator.mcp import biology_tools
from edcraft_validator.mcp.biology_tools import register_biology_tools
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.validation.property_checks import PropertyCheckSettings

ITEM = conditional_count_item()
PARAMETERS = first_parameters(ITEM)
SUBJECT = BiologyFidelitySubject(template=ITEM, parameters=PARAMETERS)
TEXT = render_text(ITEM, PARAMETERS)


@pytest.fixture(autouse=True)
def _isolate_fidelity_cache() -> None:
    """Each tool test starts without another test's blind parse."""
    default_cache().clear()


class FakeFidelityProvider:
    provider = "scripted"
    model = "blind-parser"

    def __init__(self, response: Any) -> None:
        self.response = response
        self.calls = 0

    def generation_settings(self) -> dict[str, Any]:
        return {"mode": "scripted"}

    def generate(self, request: StructuredGenerationRequest[Any]) -> Any:
        self.calls += 1
        return request.response_model.model_validate(self.response.model_dump())


def _server(
    *,
    settings: PropertyCheckSettings | None = None,
    reconstruction: Any = None,
) -> FastMCP:
    response = (
        reconstruction
        if reconstruction is not None
        else matching_reconstruction(ITEM, PARAMETERS)
    )
    provider = FakeFidelityProvider(response)
    server = FastMCP(name="biology tools")
    register_biology_tools(
        server,
        property_settings=settings,
        fidelity_provider_factory=lambda: provider,
        fidelity_timeout_seconds=10.0,
    )
    return server


def _call(server: FastMCP, name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    with FastMcpToolClient(server) as client:
        return client.call_tool(name, arguments)


def _template_arguments(item: MonohybridTemplateSpec) -> dict[str, Any]:
    return {"template": item.model_dump(mode="json")}


def _fidelity_arguments() -> dict[str, Any]:
    return {
        "subject": {
            "template": SUBJECT.template.model_dump(mode="json"),
            "parameters": SUBJECT.parameters,
        },
        "text": TEXT,
    }


def test_registered_tools_are_domain_tagged() -> None:
    with FastMcpToolClient(_server()) as client:
        tools = {tool["name"]: tool for tool in client.list_tools()}

    assert {BIOLOGY_CROSS_TOOL, BIOLOGY_OPTIONS_TOOL, BIOLOGY_FIDELITY_TOOL} <= set(
        tools
    )
    for name, validation in (
        (BIOLOGY_CROSS_TOOL, "validation:cross"),
        (BIOLOGY_OPTIONS_TOOL, "validation:options"),
        (BIOLOGY_FIDELITY_TOOL, "validation:fidelity"),
    ):
        tags = tools[name]["_meta"]["fastmcp"]["tags"]
        assert "domain:biology" in tags
        assert validation in tags


def test_cross_tool_passes() -> None:
    evidence = _call(_server(), BIOLOGY_CROSS_TOOL, _template_arguments(ITEM))

    assert evidence["status"] == "passed"
    assert evidence["details"]["checking_mode"] == "property_based"
    assert evidence["details"]["examples_checked"] >= 1
    assert evidence["details"]["variants"]
    assert evidence["details"]["routes_to_review"] is False


def test_options_tool_passes() -> None:
    evidence = _call(_server(), BIOLOGY_OPTIONS_TOOL, _template_arguments(ITEM))

    assert evidence["status"] == "passed"
    assert evidence["details"]["variants"]
    assert evidence["details"]["examples_checked"] >= 1


def test_fidelity_tool_passes() -> None:
    evidence = _call(_server(), BIOLOGY_FIDELITY_TOOL, _fidelity_arguments())

    assert evidence["status"] == "passed"
    assert evidence["details"]["status"] == "passed"
    assert evidence["details"]["routes_to_review"] is False


def test_cross_tool_reports_a_wrong_claim() -> None:
    data = conditional_count_template()
    data["answer_recipe"]["claimed_examples"][0]["answer"] = "999"
    template = MonohybridTemplateSpec.model_validate(data)

    evidence = _call(_server(), BIOLOGY_CROSS_TOOL, _template_arguments(template))

    assert evidence["status"] == "failed"
    assert evidence["findings"][0]["code"] == "CLAIMED_ANSWER_MISMATCH"
    assert evidence["details"]["routes_to_review"] is True


def test_options_tool_reports_a_distractor_that_copies_the_key() -> None:
    data = simple_probability_template()
    data["distractors"][-1]["value"] = "1/2"
    template = MonohybridTemplateSpec.model_validate(data)

    evidence = _call(_server(), BIOLOGY_OPTIONS_TOOL, _template_arguments(template))

    assert evidence["status"] == "failed"
    assert evidence["findings"][0]["code"] == "DISTRACTOR_EQUALS_KEY"


def test_fidelity_tool_reports_a_mismatch() -> None:
    wrong = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"parent1_genotype": "PP"}
    )

    evidence = _call(
        _server(reconstruction=wrong), BIOLOGY_FIDELITY_TOOL, _fidelity_arguments()
    )

    assert evidence["status"] == "failed"
    assert evidence["findings"][0]["code"] == "FIDELITY_MISMATCH"
    assert evidence["details"]["routes_to_review"] is True


@pytest.mark.parametrize("name", [BIOLOGY_CROSS_TOOL, BIOLOGY_OPTIONS_TOOL])
def test_budget_exhaustion_is_an_error(name: str) -> None:
    server = _server(settings=PropertyCheckSettings(max_execution_calls=1))

    evidence = _call(server, name, _template_arguments(ITEM))

    assert evidence["status"] == "error"
    assert evidence["findings"][0]["code"] == "PROPERTY_CHECK_BUDGET_EXCEEDED"


@pytest.mark.parametrize("name", [BIOLOGY_CROSS_TOOL, BIOLOGY_OPTIONS_TOOL])
def test_missing_template_is_an_error(name: str) -> None:
    evidence = _call(_server(), name, {})

    assert evidence["status"] == "error"
    assert evidence["findings"][0]["code"] == "NO_SUBJECT"


def test_missing_fidelity_subject_is_an_error() -> None:
    evidence = _call(_server(), BIOLOGY_FIDELITY_TOOL, {})

    assert evidence["status"] == "error"
    assert evidence["findings"][0]["code"] == "NO_SUBJECT"


def test_internal_check_failure_is_masked(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def fail(*args: object, **kwargs: object) -> Any:
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(biology_tools, "check_template", fail)

    evidence = _call(_server(), BIOLOGY_CROSS_TOOL, _template_arguments(ITEM))

    assert evidence["status"] == "error"
    assert evidence["findings"] == [
        {
            "code": "BIOLOGY_CHECK_ERROR",
            "message": "biology check failed with RuntimeError",
            "field": None,
        }
    ]


def test_fidelity_execution_failure_is_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail(*args: object, **kwargs: object) -> Any:
        raise RuntimeError("secret internal detail")

    monkeypatch.setattr(biology_tools, "verify_text_fidelity", fail)

    evidence = _call(_server(), BIOLOGY_FIDELITY_TOOL, _fidelity_arguments())

    assert evidence["status"] == "error"
    assert evidence["findings"][0]["code"] == "FIDELITY_EXECUTION_ERROR"


def test_simple_probability_template_is_still_a_valid_fixture() -> None:
    """Guard the fixture used by the option failure above."""
    item = simple_probability_item()
    evidence = _call(_server(), BIOLOGY_OPTIONS_TOOL, _template_arguments(item))

    assert evidence["status"] == "passed"
