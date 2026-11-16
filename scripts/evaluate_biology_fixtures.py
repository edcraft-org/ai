"""Run the frozen biology fixtures through the production checks offline.

Every fixture is a complete ``bio-mono/0.1`` monohybrid template plus a small
header that declares its category, the aspects to check and the expected
outcome. The runner applies the same deterministic checks the application uses:
the cross engine, the option checks and, for passing fixtures, the text-fidelity
anchors and an identity parse-back on the two contrasting variants that the
fidelity tool reads. Neither makes a model call.

No model, MCP server or network call is made. The runner prints a table and a
summary and exits non-zero when any fixture differs from its expectation.
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from edcraft_validator.domains.biology.biology_schemas import (
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.biology.checking import check_template
from edcraft_validator.domains.biology.fidelity import (
    BiologyFidelitySubject,
    biology_fidelity_plugin,
    identity_reconstruction,
    representative_variants,
)
from edcraft_validator.domains.biology.question_generator import render_text

FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "biology_eval"
)

HEADER_FIELDS = ("id", "category", "expected", "expected_code", "note", "aspect")
CATEGORIES = ("correct", "incorrect", "equivalent", "unsupported", "edge")
EXPECTATIONS = ("pass", "fail")
ASPECTS = ("cross", "options", "both")

Category = Literal["correct", "incorrect", "equivalent", "unsupported", "edge"]
Expectation = Literal["pass", "fail"]
Aspect = Literal["cross", "options", "both"]


@dataclass(frozen=True)
class Fixture:
    """One frozen template plus the header that states its expectation."""

    path: Path
    id: str
    category: Category
    expected: Expectation
    expected_code: str | None
    note: str
    aspect: Aspect
    template: MonohybridTemplateSpec | None
    schema_error: str | None = None


@dataclass
class FixtureResult:
    """One fixture's observed outcome and the checks that produced it."""

    fixture: Fixture
    actual: Expectation
    first_code: str | None
    codes: list[str]
    checks: dict[str, dict[str, Any]]
    anchor: dict[str, Any] | None
    findings: list[str]
    examples_checked: int
    declared_domain_size: int
    whole_domain: bool | None
    runtime_ms: float
    matched: bool
    mismatch_reasons: list[str] = field(default_factory=list)

    def to_record(self) -> dict[str, Any]:
        return {
            "id": self.fixture.id,
            "category": self.fixture.category,
            "expected": self.fixture.expected,
            "expected_code": self.fixture.expected_code,
            "note": self.fixture.note,
            "aspect": self.fixture.aspect,
            "actual": self.actual,
            "first_code": self.first_code,
            "matched": self.matched,
            "codes": self.codes,
            "checks": self.checks,
            "anchor": self.anchor,
            "findings": self.findings[:20],
            "examples_checked": self.examples_checked,
            "declared_domain_size": self.declared_domain_size,
            "whole_domain": self.whole_domain,
            "runtime_ms": round(self.runtime_ms, 3),
            "mismatch_reasons": self.mismatch_reasons,
        }


def load_fixtures(directory: Path = FIXTURES_DIR) -> list[Fixture]:
    """Load every JSON fixture in declaration order."""
    paths = sorted(Path(directory).glob("*.json"))
    if not paths:
        raise ValueError(f"no biology fixtures found in {directory}")
    return [load_fixture(path) for path in paths]


def load_fixture(path: Path) -> Fixture:
    """Load one fixture and validate its header and template separately."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path.name} must contain a JSON object")

    header = _fixture_header(path, payload)
    body = payload.get("template")
    if not isinstance(body, dict):
        raise ValueError(f"{path.name} requires a template object")

    template: MonohybridTemplateSpec | None = None
    schema_error: str | None = None
    try:
        template = MonohybridTemplateSpec.model_validate(body)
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
    expected = payload["expected"]
    if expected not in EXPECTATIONS:
        raise ValueError(f"{path.name} has unknown expectation {expected!r}")
    aspect = payload["aspect"]
    if aspect not in ASPECTS:
        raise ValueError(f"{path.name} has unknown aspect {aspect!r}")
    expected_code = payload["expected_code"]
    if expected_code is not None and (
        not isinstance(expected_code, str) or not expected_code.strip()
    ):
        raise ValueError(f"{path.name} has an invalid expected_code")
    if expected == "pass" and expected_code is not None:
        raise ValueError(f"{path.name} expects a pass but declares an expected_code")
    if expected == "fail" and expected_code is None:
        raise ValueError(f"{path.name} expects a fail but declares no expected_code")
    note = payload["note"]
    if not isinstance(note, str) or not note.strip():
        raise ValueError(f"{path.name} requires a note")

    return {
        "id": identifier,
        "category": category,
        "expected": expected,
        "expected_code": expected_code,
        "note": note,
        "aspect": aspect,
    }


def evaluate_fixture(fixture: Fixture) -> FixtureResult:
    """Run the requested aspects and the offline identity anchor check."""
    started = time.perf_counter()
    checks: dict[str, dict[str, Any]] = {}
    findings: list[str] = []
    codes: list[str] = []
    examples_checked = 0
    declared_domain_size = 0
    whole_domain: bool | None = None
    anchor: dict[str, Any] | None = None

    if fixture.template is None:
        checks["schema"] = {
            "status": "rejected",
            "codes": ["SCHEMA_INVALID"],
            "findings": [fixture.schema_error or "fixture is not schema valid"],
        }
        findings.extend(checks["schema"]["findings"])
        codes.append("SCHEMA_INVALID")
    else:
        template = fixture.template
        aspects: tuple[str, ...] = (
            ("cross", "options") if fixture.aspect == "both" else (fixture.aspect,)
        )
        for aspect in aspects:
            report = check_template(template, aspect=aspect)
            passed = report.status == "passed"
            check = {
                "status": "passed" if passed else "rejected",
                "codes": [] if passed else [item.code for item in report.findings],
                "findings": [item.message for item in report.findings],
            }
            checks[aspect] = check
            if not passed:
                codes.extend(code for code in check["codes"] if code not in codes)
                findings.extend(f"{aspect}: {finding}" for finding in check["findings"])
            if "examples_checked" in report.details:
                examples_checked = max(
                    examples_checked, report.details["examples_checked"]
                )
                declared_domain_size = max(
                    declared_domain_size,
                    report.details.get("declared_domain_size", 0),
                )
                whole_domain = report.details.get("whole_domain", whole_domain)

        if fixture.expected == "pass":
            anchor = _anchor_check(template)
            checks["identity_anchors"] = {
                "status": "passed" if anchor["status"] == "passed" else "rejected",
                "codes": (
                    [] if anchor["status"] == "passed" else ["FIDELITY_ANCHOR_FAILED"]
                ),
                "findings": list(anchor["reasons"]),
            }
            if anchor["status"] != "passed":
                codes.append("FIDELITY_ANCHOR_FAILED")
                findings.extend(
                    f"identity_anchors: {reason}" for reason in anchor["reasons"]
                )

    actual: Expectation = (
        "pass"
        if all(check["status"] == "passed" for check in checks.values())
        else "fail"
    )
    first_code = _first_code(checks)

    reasons: list[str] = []
    if actual != fixture.expected:
        reasons.append(f"expected {fixture.expected}, observed {actual}")
    if first_code != fixture.expected_code:
        reasons.append(
            f"expected code {fixture.expected_code!r}, observed {first_code!r}"
        )

    return FixtureResult(
        fixture=fixture,
        actual=actual,
        first_code=first_code,
        codes=codes,
        checks=checks,
        anchor=anchor,
        findings=findings,
        examples_checked=examples_checked,
        declared_domain_size=declared_domain_size,
        whole_domain=whole_domain,
        runtime_ms=(time.perf_counter() - started) * 1000,
        matched=not reasons,
        mismatch_reasons=reasons,
    )


def _first_code(checks: dict[str, dict[str, Any]]) -> str | None:
    for check in checks.values():
        if check["status"] == "rejected" and check["codes"]:
            return check["codes"][0]
    return None


def _anchor_check(template: MonohybridTemplateSpec) -> dict[str, Any]:
    """Run the anchors and an identity parse-back on each contrasting variant.

    The identity parse-back compares the item with the reading a perfect blind
    parser would give, so it checks the comparison logic without a model call.
    """
    plugin = biology_fidelity_plugin()
    reasons: list[str] = []
    variants: list[dict[str, Any]] = []
    for parameters in representative_variants(template):
        subject = BiologyFidelitySubject(template=template, parameters=parameters)
        text = render_text(template, parameters)
        anchors = plugin.check_anchors(subject, text)
        identity = plugin.equivalent(subject, identity_reconstruction(subject))
        reasons.extend(anchors.reasons if anchors.status != "passed" else [])
        reasons.extend(identity.reasons if identity.status != "passed" else [])
        variants.append({"parameters": parameters, "text": text})
    return {
        "status": "passed" if not reasons else "failed",
        "reasons": reasons,
        "variants": variants,
        "mode": "anchors and identity parse-back, no model call",
    }


def summarise(results: list[FixtureResult]) -> dict[str, Any]:
    """Count outcomes by category and list every mismatch."""
    categories: dict[str, dict[str, Any]] = {}
    for category in CATEGORIES:
        subset = [result for result in results if result.fixture.category == category]
        expected_counts = Counter(result.fixture.expected for result in subset)
        actual_counts = Counter(result.actual for result in subset)
        categories[category] = {
            "total": len(subset),
            "expected": {
                expectation: expected_counts.get(expectation, 0)
                for expectation in EXPECTATIONS
            },
            "actual": {
                expectation: actual_counts.get(expectation, 0)
                for expectation in EXPECTATIONS
            },
            "matched": sum(result.matched for result in subset),
        }

    mismatches = [
        {
            "id": result.fixture.id,
            "category": result.fixture.category,
            "expected": result.fixture.expected,
            "actual": result.actual,
            "expected_code": result.fixture.expected_code,
            "first_code": result.first_code,
            "codes": result.codes,
            "reasons": result.mismatch_reasons,
        }
        for result in results
        if not result.matched
    ]
    anchors = [result.anchor for result in results if result.anchor is not None]
    return {
        "fixture_count": len(results),
        "matched": sum(result.matched for result in results),
        "mismatched": len(mismatches),
        "categories": categories,
        "identity_anchors": {
            "checked": len(anchors),
            "passed": sum(1 for anchor in anchors if anchor["status"] == "passed"),
        },
        "mismatches": mismatches,
    }


def print_table(results: list[FixtureResult]) -> None:
    """Print one line per fixture plus the category summary."""
    header = (
        f"{'id':38} {'category':12} {'aspect':8} {'expected':9} "
        f"{'actual':7} {'code':32} match"
    )
    print(header)
    print("-" * len(header))
    for result in results:
        fixture = result.fixture
        print(
            f"{fixture.id:38} {fixture.category:12} {fixture.aspect:8} "
            f"{fixture.expected:9} {result.actual:7} "
            f"{result.first_code or '-':32} {'yes' if result.matched else 'NO'}"
        )
    print()
    summary = summarise(results)
    for category, counts in summary["categories"].items():
        print(
            f"{category:12} total={counts['total']:2} "
            f"expected={counts['expected']} actual={counts['actual']} "
            f"matched={counts['matched']}"
        )
    print(
        f"fixtures={summary['fixture_count']} matched={summary['matched']} "
        f"mismatched={summary['mismatched']} "
        f"anchors={summary['identity_anchors']['passed']}/"
        f"{summary['identity_anchors']['checked']}"
    )


def run(fixtures_dir: Path = FIXTURES_DIR) -> list[FixtureResult]:
    """Evaluate every fixture and return its result."""
    return [evaluate_fixture(fixture) for fixture in load_fixtures(fixtures_dir)]


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run the frozen biology fixtures offline."
    )
    parser.add_argument(
        "--fixtures",
        type=Path,
        default=FIXTURES_DIR,
        help="directory holding the frozen fixture JSON files",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="print the machine-readable summary instead of the table",
    )
    args = parser.parse_args(argv)

    results = run(args.fixtures)
    summary = summarise(results)
    if args.json:
        print(json.dumps(summary, indent=2, ensure_ascii=False))
    else:
        print_table(results)
    return 1 if summary["mismatched"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
