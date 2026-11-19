"""Tests for the deterministic chemistry MCP tools and their error mapping."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

import pytest
from fastmcp import Client, FastMCP

from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_BALANCE_TOOL,
    CHEMISTRY_CONTENT_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
    CHEMISTRY_TOOL_VERSION,
)
from edcraft_validator.domains.chemistry.validation.isolation import (
    ValidationTimeout,
    ValidationWorkerError,
)
from edcraft_validator.mcp import chemistry_tools
from edcraft_validator.mcp.chemistry_tools import (
    ChemistryToolRequest,
    register_chemistry_tools,
    verify_balance,
    verify_options,
)
from tests.chemistry_helpers import build_chemistry_spec

PERTURB = {
    "kind": "perturb_coefficient",
    "slot": "reactant:2",
    "delta": 1,
    "misconception": "unbalanced_element",
}
SCALE = {
    "kind": "scale_balanced",
    "factor": 2,
    "misconception": "non_reduced_coefficients",
}
SWAP_COEFFICIENTS = {
    "kind": "swap_coefficients",
    "slot_a": "reactant:1",
    "slot_b": "reactant:2",
    "misconception": "misassigned_coefficients",
}
SKELETON = {
    "kind": "skeleton_coefficients",
    "misconception": "unbalanced_skeleton",
}
SWAP_SPECIES = {
    "kind": "swap_species",
    "variant": "O2_as_O",
    "misconception": "wrong_species",
}


def template_spec() -> Any:
    return build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane", "comb.ethane"],
        distractors=[PERTURB, SCALE, SWAP_COEFFICIENTS, SKELETON, SWAP_SPECIES],
    )


def request() -> ChemistryToolRequest:
    return ChemistryToolRequest(template=template_spec())


def fake_worker(
    report: dict[str, Any],
) -> Callable[..., dict[str, Any]]:
    def run(payload: dict[str, Any], *, timeout_seconds: float) -> dict[str, Any]:
        return {"report": report}

    return run


def test_passed_report_becomes_passed_evidence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        chemistry_tools,
        "run_isolated",
        fake_worker(
            {
                "status": "passed",
                "findings": [],
                "examples_checked": 2,
                "execution_calls": 2,
                "whole_domain": True,
            }
        ),
    )

    evidence = verify_balance(request())

    assert evidence.status == "passed"
    assert evidence.tool == CHEMISTRY_BALANCE_TOOL
    assert evidence.version == CHEMISTRY_TOOL_VERSION
    assert evidence.findings == []
    assert evidence.details == {
        "examples_checked": 2,
        "execution_calls": 2,
        "whole_domain": True,
    }


def test_failed_report_becomes_failed_evidence(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        chemistry_tools,
        "run_isolated",
        fake_worker(
            {
                "status": "failed",
                "findings": [
                    {
                        "code": "CHEM_DISTRACTOR_CORRECT",
                        "message": "reaction neutral.hcl_naoh option 1: correct",
                    }
                ],
                "rows": [],
            }
        ),
    )

    evidence = verify_options(request())

    assert evidence.status == "failed"
    assert evidence.tool == CHEMISTRY_OPTIONS_TOOL
    assert [finding.code for finding in evidence.findings] == [
        "CHEM_DISTRACTOR_CORRECT"
    ]
    assert evidence.details["rows"] == []


def test_timeout_is_reported_as_an_error(monkeypatch: pytest.MonkeyPatch) -> None:
    def timeout(*args: object, **kwargs: object) -> dict[str, Any]:
        raise ValidationTimeout("chemistry validation exceeded 1s")

    monkeypatch.setattr(chemistry_tools, "run_isolated", timeout)

    evidence = verify_balance(request())

    assert evidence.status == "error"
    assert [finding.code for finding in evidence.findings] == ["VALIDATION_TIMEOUT"]


def test_worker_failure_is_reported_as_an_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def failure(*args: object, **kwargs: object) -> dict[str, Any]:
        raise ValidationWorkerError("ValueError: unknown validation operation")

    monkeypatch.setattr(chemistry_tools, "run_isolated", failure)

    evidence = verify_balance(request())

    assert evidence.status == "error"
    assert [finding.code for finding in evidence.findings] == [
        "VALIDATION_WORKER_ERROR"
    ]
    assert evidence.findings[0].message == "ValueError: unknown validation operation"


@pytest.mark.parametrize(
    "response",
    [{}, {"report": []}, {"report": {"status": "surprising"}}],
)
def test_malformed_worker_reply_is_an_error(
    monkeypatch: pytest.MonkeyPatch, response: dict[str, Any]
) -> None:
    monkeypatch.setattr(
        chemistry_tools, "run_isolated", lambda *args, **kwargs: response
    )

    evidence = verify_options(request())

    assert evidence.status == "error"
    assert [finding.code for finding in evidence.findings] == [
        "VALIDATION_RESPONSE_MALFORMED"
    ]


def test_real_isolated_worker_runs_balance_and_options_end_to_end() -> None:
    balance = verify_balance(request())
    options = verify_options(request())

    assert balance.status == "passed"
    assert balance.findings == []
    assert balance.details["examples_checked"] == 2
    assert balance.details["execution_calls"] == 2
    assert balance.details["whole_domain"] is True
    assert balance.details["catalogue_version"] == "chem-catalogue-2026.11-pilot.2"

    assert options.status == "passed"
    assert options.findings == []
    assert options.details["examples_checked"] == 2
    assert options.details["execution_calls"] == 2


async def test_registration_lists_chemistry_tools() -> None:
    server = FastMCP(name="chemistry tools")
    register_chemistry_tools(server)

    async with Client(server) as client:
        tools = await client.list_tools()

    assert [tool.name for tool in tools] == [
        CHEMISTRY_BALANCE_TOOL,
        CHEMISTRY_CONTENT_TOOL,
        CHEMISTRY_OPTIONS_TOOL,
    ]
    expected_tags = {
        CHEMISTRY_BALANCE_TOOL: {"domain:chemistry", "validation:balance"},
        CHEMISTRY_CONTENT_TOOL: {"domain:chemistry", "validation:content"},
        CHEMISTRY_OPTIONS_TOOL: {"domain:chemistry", "validation:options"},
    }
    for tool in tools:
        assert tool.description
        assert "deterministic" in tool.description.lower()
        assert "never runs model-authored code" in tool.description
        metadata = tool.model_dump(by_alias=True)["_meta"]["fastmcp"]
        assert set(metadata["tags"]) == expected_tags[tool.name]
        assert tool.annotations.read_only_hint is True
        assert tool.annotations.destructive_hint is False
        assert tool.annotations.idempotent_hint is True
        assert tool.annotations.open_world_hint is False
