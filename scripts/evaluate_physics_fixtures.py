"""Run the frozen physics fixtures through the production checks offline.

Every fixture is a complete physics template with a header that declares its
category, a description and the expected outcome of schema validation and each
of the four physics tools. The runner applies the same deterministic checks the
application uses, writes one JSONL record per fixture, and refuses to pass when a
fixture differs from its expectation.

No model, MCP server or network call is made. The property checks use the
production budget and seed 0, and the fidelity check runs an identity parse-back
in place of the blind model.
"""

from __future__ import annotations

import argparse
import json
import time
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from edcraft_validator.domains.physics.checks import (
    validate_options,
    verify_item,
    verify_text,
)
from edcraft_validator.domains.physics.fidelity import (
    PhysicsFidelitySubject,
    identity_reconstruction,
    physics_fidelity_plugin,
    representative_variants,
)
from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from edcraft_validator.domains.physics.physics_types import (
    PHYSICS_FIDELITY_TOOL,
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
    PHYSICS_TOOL_VERSION,
)
from edcraft_validator.domains.physics.text import render_question
from edcraft_validator.validation.check_contracts import ToolEvidence, ToolFinding

FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "physics_eval"
)
DEFAULT_OUTPUT = Path(".artifacts/physics-fixtures.jsonl")

HEADER_FIELDS = ("id", "category", "description", "expected")
CATEGORIES = ("correct", "incorrect", "equivalent", "unsupported", "edge")
TOOL_NAMES = (
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
    PHYSICS_FIDELITY_TOOL,
)
TOOL_STATUSES = ("passed", "failed", "error")
SCHEMA_OUTCOMES = ("accepted", "schema_rejected")

Category = Literal["correct", "incorrect", "equivalent", "unsupported", "edge"]
SchemaOutcome = Literal["accepted", "schema_rejected"]
ToolStatus = Literal["passed", "failed", "error"]


@dataclass(frozen=True)
class Fixture:
    """One frozen template plus the header that states its expectation."""

    path: Path
    id: str
    category: Category
    description: str
    expected: dict[str, Any]
    template: PhysicsTemplateSpec | None
    schema_error: str | None = None


@dataclass
class FixtureResult:
    """One fixture's observed outcome and the checks that produced it."""

    fixture: Fixture
    actual: dict[str, Any]
    matched: bool
    codes: dict[str, list[str]]
    findings: list[str]
    details: dict[str, Any]
    runtime_ms: float
    mismatch_reasons: list[str] = field(default_factory=list)

    def to_record(self) -> dict[str, Any]:
        return {
            "id": self.fixture.id,
            "category": self.fixture.category,
            "description": self.fixture.description,
            "expected": self.fixture.expected,
            "actual": self.actual,
            "matched": self.matched,
            "codes": self.codes,
            "findings": self.findings[:20],
            "details": self.details,
            "runtime_ms": round(self.runtime_ms, 3),
            "mismatch_reasons": self.mismatch_reasons,
        }

    def mismatch_record(self) -> dict[str, Any]:
        return {
            "id": self.fixture.id,
            "category": self.fixture.category,
            "expected": self.fixture.expected,
            "actual": self.actual,
            "reasons": self.mismatch_reasons,
        }


def load_fixtures(directory: Path = FIXTURES_DIR) -> list[Fixture]:
    """Load every JSON fixture in declaration order."""
    paths = sorted(Path(directory).glob("*.json"))
    if not paths:
        raise ValueError(f"no physics fixtures found in {directory}")
    return [load_fixture(path) for path in paths]


def load_fixture(path: Path) -> Fixture:
    """Load one fixture and validate its header and template separately."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path.name} must contain a JSON object")

    header = _fixture_header(path, payload)
    if "template" not in payload:
        raise ValueError(f"{path.name} has no template")

    template: PhysicsTemplateSpec | None = None
    schema_error: str | None = None
    try:
        template = PhysicsTemplateSpec.model_validate(payload["template"])
    except (ValidationError, ValueError) as exc:
        schema_error = f"{type(exc).__name__}: {exc}"

    return Fixture(
        path=path,
        template=template,
        schema_error=schema_error,
        **header,
    )


def _fixture_header(path: Path, payload: dict[str, Any]) -> dict[str, Any]:
    missing = [name for name in HEADER_FIELDS if name not in payload]
    if missing:
        raise ValueError(f"{path.name} is missing header fields: {', '.join(missing)}")

    identifier = payload["id"]
    if identifier != path.stem:
        raise ValueError(
            f"{path.name} declares id {identifier!r}, which does not match its name"
        )
    category = payload["category"]
    if category not in CATEGORIES:
        raise ValueError(f"{path.name} has unknown category {category!r}")
    description = payload["description"]
    if not isinstance(description, str) or not description.strip():
        raise ValueError(f"{path.name} requires a description")

    return {
        "id": identifier,
        "category": category,
        "description": description,
        "expected": _expected_outcome(path, payload["expected"]),
    }


def _expected_outcome(path: Path, expected: object) -> dict[str, Any]:
    """Validate one fixture's declared outcomes for schema and each tool."""
    if not isinstance(expected, dict):
        raise ValueError(f"{path.name} expected must be a JSON object")
    outcome = expected.get("schema")
    if outcome not in SCHEMA_OUTCOMES:
        raise ValueError(f"{path.name} has unknown schema outcome {outcome!r}")

    if outcome == "schema_rejected":
        message = expected.get("message_contains")
        if not isinstance(message, str) or not message.strip():
            raise ValueError(
                f"{path.name} is schema rejected but declares no message substring"
            )
        if "tools" in expected:
            raise ValueError(
                f"{path.name} is schema rejected, so it cannot declare tool outcomes"
            )
        extra = set(expected) - {"schema", "message_contains"}
        if extra:
            raise ValueError(f"{path.name} has unknown expected fields: {extra}")
        return dict(expected)

    tools = expected.get("tools")
    if not isinstance(tools, dict) or set(tools) != set(TOOL_NAMES):
        raise ValueError(
            f"{path.name} expected.tools must name exactly {', '.join(TOOL_NAMES)}"
        )
    normalized: dict[str, Any] = {"schema": "accepted", "tools": {}}
    for name in TOOL_NAMES:
        entry = tools[name]
        if not isinstance(entry, dict):
            raise ValueError(f"{path.name} has an invalid outcome for {name}")
        status = entry.get("status")
        if status not in TOOL_STATUSES:
            raise ValueError(f"{path.name} has unknown status {status!r} for {name}")
        codes = entry.get("codes", [])
        if not isinstance(codes, list) or any(
            not isinstance(code, str) or not code.strip() for code in codes
        ):
            raise ValueError(f"{path.name} has invalid codes for {name}")
        if status == "passed" and codes:
            raise ValueError(f"{path.name} passes {name} but declares codes")
        if status != "passed" and not codes:
            raise ValueError(f"{path.name} fails {name} but declares no code")
        extra = set(entry) - {"status", "codes"}
        if extra:
            raise ValueError(f"{path.name} has unknown fields for {name}: {extra}")
        normalized["tools"][name] = {"status": status, "codes": codes}

    if "item_details" in expected:
        details = expected["item_details"]
        if not isinstance(details, dict) or not details:
            raise ValueError(f"{path.name} has invalid item_details")
        normalized["item_details"] = details
    extra = set(expected) - {"schema", "tools", "item_details"}
    if extra:
        raise ValueError(f"{path.name} has unknown expected fields: {extra}")
    return normalized


def evaluate_fixture(fixture: Fixture) -> FixtureResult:
    """Run schema validation and the four production checks for one fixture."""
    started = time.perf_counter()
    codes: dict[str, list[str]] = {}
    findings: list[str] = []
    details: dict[str, Any] = {}
    expected = fixture.expected

    if fixture.template is None:
        actual: dict[str, Any] = {"schema": "schema_rejected"}
        schema_error = fixture.schema_error or "fixture is not schema valid"
        measures: dict[str, dict[str, Any]] = {
            "schema": {
                "status": "schema_rejected",
                "codes": ["SCHEMA_INVALID"],
                "findings": [schema_error],
            }
        }
        codes["schema"] = ["SCHEMA_INVALID"]
        findings.append(schema_error)
    else:
        actual = {"schema": "accepted", "tools": {}}
        measures = {"schema": {"status": "accepted", "codes": [], "findings": []}}
        for name, evidence in (
            (PHYSICS_ITEM_TOOL, verify_item(fixture.template)),
            (PHYSICS_OPTIONS_TOOL, validate_options(fixture.template)),
            (PHYSICS_TEXT_TOOL, verify_text(fixture.template)),
            (PHYSICS_FIDELITY_TOOL, _identity_fidelity(fixture.template)),
        ):
            tool_codes = list(
                dict.fromkeys(finding.code for finding in evidence.findings)
            )
            actual["tools"][name] = {"status": evidence.status, "codes": tool_codes}
            measures[name] = {
                "status": evidence.status,
                "codes": tool_codes,
                "findings": [finding.message for finding in evidence.findings],
            }
            codes[name] = tool_codes
            findings.extend(
                f"{name}: {finding.message}" for finding in evidence.findings
            )
            if name == PHYSICS_ITEM_TOOL:
                measures[name]["details"] = _item_details(evidence.details)
        details = _summarize_details(measures)

    reasons = _mismatch_reasons(expected, actual, measures, details)
    return FixtureResult(
        fixture=fixture,
        actual=actual,
        matched=not reasons,
        codes=codes,
        findings=findings,
        details=details,
        runtime_ms=(time.perf_counter() - started) * 1000,
        mismatch_reasons=reasons,
    )


_ITEM_DETAIL_KEYS = (
    "whole_domain",
    "declared_domain_size",
    "examples_checked",
    "target",
    "unit",
    "answer_form",
    "first_failure",
)


def _identity_fidelity(template: PhysicsTemplateSpec) -> ToolEvidence:
    """Run the anchors and an identity parse-back on each representative variant.

    The identity reading is what a perfect blind parser would return, so this
    checks the anchors and the comparison logic without a model call.
    """
    plugin = physics_fidelity_plugin()
    reasons: list[str] = []
    findings: list[ToolFinding] = []
    variants: list[dict[str, Any]] = []
    for parameters in representative_variants(template):
        subject = PhysicsFidelitySubject(template=template, parameters=parameters)
        text = render_question(template, parameters)
        anchors = plugin.check_anchors(subject, text)
        identity = (
            anchors
            if anchors.status != "passed"
            else plugin.equivalent(subject, identity_reconstruction(subject))
        )
        variants.append(
            {
                "parameters": parameters,
                "status": identity.status,
                "reasons": list(identity.reasons),
            }
        )
        if identity.status != "passed":
            code = (
                "FIDELITY_INCONCLUSIVE"
                if identity.status == "inconclusive"
                else "FIDELITY_MISMATCH"
            )
            reasons.extend(identity.reasons)
            findings.extend(
                ToolFinding(code=code, message=reason)
                for reason in identity.reasons or ["fidelity check did not pass"]
            )
            break

    return ToolEvidence(
        tool=PHYSICS_FIDELITY_TOOL,
        version=PHYSICS_TOOL_VERSION,
        status="passed" if not findings else "failed",
        findings=findings,
        details={
            "mode": "identity parse-back, no model call",
            "variants": variants,
            "routes_to_review": bool(findings),
        },
    )


def _item_details(raw: dict[str, Any]) -> dict[str, Any]:
    """Keep the reported item details small and stable in the JSONL record."""
    return {key: raw[key] for key in _ITEM_DETAIL_KEYS if key in raw}


def _summarize_details(measures: dict[str, dict[str, Any]]) -> dict[str, Any]:
    item = measures.get(PHYSICS_ITEM_TOOL, {})
    return {
        "item": {
            "status": item.get("status"),
            "codes": item.get("codes", []),
            **(item.get("details") or {}),
        }
    }


def _mismatch_reasons(
    expected: dict[str, Any],
    actual: dict[str, Any],
    measures: dict[str, dict[str, Any]],
    details: dict[str, Any],
) -> list[str]:
    reasons: list[str] = []
    if expected["schema"] != actual["schema"]:
        reasons.append(
            f"expected schema {expected['schema']}, observed {actual['schema']}"
        )
        if actual["schema"] == "schema_rejected":
            reasons.append(f"schema error: {measures['schema']['findings'][0]}")
        return reasons

    if expected["schema"] == "schema_rejected":
        message = expected["message_contains"]
        schema_error = " ".join(measures["schema"]["findings"])
        if message not in schema_error:
            reasons.append(
                f"expected schema message containing {message!r}, observed "
                f"{schema_error!r}"
            )
        return reasons

    for name, wanted in expected["tools"].items():
        observed = measures[name]
        if observed["status"] != wanted["status"]:
            reasons.append(
                f"expected {name} {wanted['status']}, observed {observed['status']}"
            )
        missing = sorted(set(wanted["codes"]) - set(observed["codes"]))
        if missing:
            reasons.append(
                f"expected {name} codes {missing}, observed {observed['codes']}"
            )

    for key, value in expected.get("item_details", {}).items():
        observed_value = details["item"].get(key)
        if observed_value != value:
            reasons.append(
                f"expected item detail {key}={value!r}, observed {observed_value!r}"
            )
    return reasons


def summarise(results: list[FixtureResult]) -> dict[str, Any]:
    """Count outcomes by category and list every mismatch."""
    categories: dict[str, dict[str, Any]] = {}
    for category in CATEGORIES:
        subset = [result for result in results if result.fixture.category == category]
        categories[category] = {
            "total": len(subset),
            "matched": sum(result.matched for result in subset),
            "schema_rejected": sum(
                result.actual["schema"] == "schema_rejected" for result in subset
            ),
            "all_tools_passed": sum(
                result.actual["schema"] == "accepted"
                and all(
                    entry["status"] == "passed"
                    for entry in result.actual["tools"].values()
                )
                for result in subset
            ),
            "rejected_by_a_tool": sum(
                result.actual["schema"] == "accepted"
                and any(
                    entry["status"] != "passed"
                    for entry in result.actual["tools"].values()
                )
                for result in subset
            ),
        }

    mismatches = [result.mismatch_record() for result in results if not result.matched]
    return {
        "fixture_count": len(results),
        "matched": sum(result.matched for result in results),
        "mismatched": len(mismatches),
        "categories": categories,
        "mismatches": mismatches,
    }


def write_results(
    results: list[FixtureResult], output: Path = DEFAULT_OUTPUT
) -> dict[str, Any]:
    """Write the JSONL records and the JSON summary beside them."""
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", encoding="utf-8") as stream:
        for result in results:
            stream.write(json.dumps(result.to_record(), ensure_ascii=False) + "\n")

    summary = summarise(results)
    summary_path = output.with_suffix(".summary.json")
    summary_path.write_text(
        json.dumps(summary, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return summary


def run(
    fixtures_dir: Path = FIXTURES_DIR, output: Path = DEFAULT_OUTPUT
) -> dict[str, Any]:
    """Evaluate every fixture and return the summary."""
    results = [evaluate_fixture(fixture) for fixture in load_fixtures(fixtures_dir)]
    return write_results(results, output)


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the frozen physics fixtures offline."
    )
    parser.add_argument(
        "--output",
        type=Path,
        default=DEFAULT_OUTPUT,
        help="JSONL path for per fixture records",
    )
    parser.add_argument(
        "--fixtures",
        type=Path,
        default=FIXTURES_DIR,
        help="directory holding the frozen fixture JSON files",
    )
    args = parser.parse_args(argv)

    summary = run(args.fixtures, args.output)
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 1 if summary["mismatched"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
