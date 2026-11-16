"""Frozen code-domain edge fixtures and the offline runner that checks them.

Each file in ``tests/fixtures/code_eval`` is a complete code-template candidate
with a small header that declares its expected outcome and the features and
distractor count the check should require. The runner drives the production
structure, feature, answer and distractor tools through an in-memory MCP server
and the local Python worker. Feature checks run when a fixture declares required
features. No model, network call or external service is used.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

import pytest
from code_validation_helpers import validate_code
from fastmcp import Client
from pydantic import ValidationError

from edcraft_validator.domains.code.code_schemas import CodeTemplateCandidate
from edcraft_validator.domains.code.code_types import (
    AnswerTarget,
    ParameterKind,
)
from edcraft_validator.domains.code.question_generator import generate_code_question
from edcraft_validator.domains.code.text_rendering import render_template
from edcraft_validator.mcp.server import create_validation_server
from edcraft_validator.tools.python_execution import LocalPythonTool

FIXTURES_DIR = Path(__file__).parent / "fixtures" / "code_eval"
HEADER_FIELDS = frozenset(
    {
        "id",
        "category",
        "expected",
        "expected_code",
        "note",
        "required_features",
        "required_distractors",
    }
)
ALL_ANSWER_TARGETS: frozenset[str] = frozenset(
    {
        "return_value",
        "loop_iterations",
        "loop_executions",
        "branch_executions",
        "function_calls",
    }
)
ALL_PARAMETER_KINDS: frozenset[str] = frozenset(
    {"integer", "boolean", "string", "integer_list"}
)
# The runner labels a candidate that the production schema rejects before any
# tool call, because the schema raises ValidationError rather than a finding.
SCHEMA_CODE = "SCHEMA_INVALID"

Expectation = Literal["pass", "reject"]


@dataclass(frozen=True)
class CodeFixture:
    """One frozen candidate plus the header that states its expectation."""

    path: Path
    id: str
    category: str
    expected: Expectation
    expected_code: str | None
    note: str
    required_features: tuple[str, ...]
    required_distractors: int
    candidate: CodeTemplateCandidate | None
    schema_error: str | None = None


@dataclass(frozen=True)
class FixtureResult:
    """One fixture's observed outcome and the findings that produced it."""

    actual: Expectation
    codes: list[str]
    statuses: dict[str, str]
    messages: list[str]

    @property
    def producing_status(self) -> str:
        for status in self.statuses.values():
            if status != "passed":
                return status
        return "passed"


def load_fixtures() -> list[CodeFixture]:
    fixtures = []
    for path in sorted(FIXTURES_DIR.glob("*.json")):
        data = json.loads(path.read_text())
        header = {key: data[key] for key in HEADER_FIELDS}
        payload = {
            key: value for key, value in data.items() if key not in HEADER_FIELDS
        }
        try:
            candidate = CodeTemplateCandidate.model_validate(payload)
        except ValidationError as exc:
            candidate = None
            schema_error = str(exc)
        else:
            schema_error = None

        fixtures.append(
            CodeFixture(
                path=path,
                id=header["id"],
                category=header["category"],
                expected=header["expected"],
                expected_code=header["expected_code"],
                note=header["note"],
                required_features=tuple(header["required_features"]),
                required_distractors=header["required_distractors"],
                candidate=candidate,
                schema_error=schema_error,
            )
        )
    return fixtures


FIXTURES = load_fixtures()
FIXTURE_IDS = [fixture.id for fixture in FIXTURES]


def _record(
    result: FixtureResult,
    *,
    name: str,
    evidence: dict[str, Any],
) -> FixtureResult:
    findings = evidence["findings"]
    actual: Expectation = "pass" if evidence["status"] == "passed" else "reject"
    return FixtureResult(
        actual=actual,
        codes=[*result.codes, *(finding["code"] for finding in findings)],
        statuses={**result.statuses, name: evidence["status"]},
        messages=[*result.messages, *(finding["message"] for finding in findings)],
    )


async def evaluate_fixture(fixture: CodeFixture) -> FixtureResult:
    if fixture.candidate is None:
        return FixtureResult(
            actual="reject",
            codes=[SCHEMA_CODE],
            statuses={"schema": "failed"},
            messages=[fixture.schema_error or "candidate did not match the schema"],
        )

    payload = fixture.candidate.model_dump(mode="json")
    server = create_validation_server(
        code_execution_tool=LocalPythonTool(),
        code_execution_timeout_seconds=5.0,
    )
    result = FixtureResult(actual="pass", codes=[], statuses={}, messages=[])

    async with Client(server) as client:
        structure = await client.call_tool(
            "code_verify_template_structure", {"candidate": payload}
        )
        result = _record(
            result,
            name="structure",
            evidence=structure.structured_content,
        )
        if result.actual == "reject":
            return result

        if fixture.required_features:
            features = await client.call_tool(
                "code_require_features",
                {
                    "candidate": payload,
                    "required": list(fixture.required_features),
                },
            )
            result = _record(
                result,
                name="features",
                evidence=features.structured_content,
            )
            if result.actual == "reject":
                return result

        answers = await client.call_tool(
            "code_validate_answers_and_distractors",
            {
                "candidate": payload,
                "required_distractors": fixture.required_distractors,
            },
        )
        result = _record(
            result,
            name="answers",
            evidence=answers.structured_content,
        )

    return result


@pytest.mark.parametrize("fixture", FIXTURES, ids=FIXTURE_IDS)
async def test_fixture_matches_its_expectation(fixture: CodeFixture) -> None:
    result = await evaluate_fixture(fixture)

    assert result.actual == fixture.expected, (result.codes, result.messages)
    if fixture.expected_code is not None:
        assert fixture.expected_code in result.codes, result.codes
    if fixture.expected == "reject":
        # Rejections are validation failures with a finding, never a skipped
        # check or an unexpected infrastructure error.
        assert result.producing_status == "failed", result.statuses
    else:
        assert set(result.statuses.values()) == {"passed"}, result.statuses


def test_fixture_set_is_frozen_and_covers_the_declared_edge_cases() -> None:
    assert len(FIXTURES) >= 20
    assert len(set(FIXTURE_IDS)) == len(FIXTURES)
    assert all(fixture.category == "edge" for fixture in FIXTURES)
    assert all(fixture.note for fixture in FIXTURES)

    candidates = [fixture.candidate for fixture in FIXTURES if fixture.candidate]
    targets = Counter(candidate.answer_target for candidate in candidates)
    kinds = Counter(
        parameter.kind for candidate in candidates for parameter in candidate.parameters
    )

    assert set(targets) == ALL_ANSWER_TARGETS
    assert set(kinds) == ALL_PARAMETER_KINDS
    assert targets["return_value"] >= 5
    assert kinds["integer"] >= 10


def test_target_and_kind_names_remain_in_the_protocol_vocabulary() -> None:
    # The declared coverage sets must stay in step with the literal types.
    assert ALL_ANSWER_TARGETS == set(AnswerTarget.__args__)
    assert ALL_PARAMETER_KINDS == set(ParameterKind.__args__)


def test_string_parameter_values_are_quoted_in_question_text() -> None:
    fixture = next(item for item in FIXTURES if item.id == "return-string-quoted")
    assert fixture.candidate is not None

    assert (
        render_template("What does echo({text}) return?", {"text": "hello"})
        == "What does echo('hello') return?"
    )
    assert (
        render_template("Reverses the result for {text}.", {"text": "1"})
        == "Reverses the result for '1'."
    )

    validated = validate_code(fixture.candidate, execution_tool=LocalPythonTool())
    for seed in (0, 1, 2, 42):
        instance = generate_code_question(validated, seed=seed)
        text = instance.parameters["text"]
        assert f"echo({text!r})" in instance.question.question
        assert f"echo({text})" not in instance.question.question
