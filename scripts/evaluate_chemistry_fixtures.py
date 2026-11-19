"""Run the frozen chemistry fixtures through the production checks offline.

Every fixture is either a chemistry template proposal or a bare equation. A
template fixture carries a small header that declares its category and expected
outcome, plus the item proposal and an optional catalogue snapshot. The runner
applies the same deterministic checks the application uses: the balance check,
the option check, finalisation of a passing template and offline question
generation for seeds 0, 1 and 42. An equation fixture is checked directly with
``balance_equation`` so notation the catalogue can never contain can be tested.

It uses the production sampling budget and seed 0, writes one JSONL record per
fixture, and refuses to pass when a fixture differs from its expectation. No
model, MCP server or network call is made.
"""

from __future__ import annotations

import argparse
import json
import socket
import time
from collections import Counter
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Literal

from pydantic import ValidationError

from edcraft_validator.domains.chemistry.balance import (
    BalanceError,
    balance_equation,
)
from edcraft_validator.domains.chemistry.catalogue import (
    catalogue_sha256,
    load_catalogue,
)
from edcraft_validator.domains.chemistry.checks import check_balance, check_options
from edcraft_validator.domains.chemistry.chemistry_domain import ChemistryDomain
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    CatalogueSnapshot,
    ChemistryItemSpec,
    ChemistryTemplateCandidate,
    ChemistryTemplateSpec,
    reaction_ids,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_BALANCE_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
)
from edcraft_validator.domains.chemistry.formula import FormulaError
from edcraft_validator.mcp import chemistry_tools
from edcraft_validator.tools import isolated_process
from edcraft_validator.validation.check_contracts import ToolEvidence, ToolFinding
from edcraft_validator.validation.property_checks import PropertyCheckSettings

FIXTURES_DIR = (
    Path(__file__).resolve().parent.parent / "tests" / "fixtures" / "chemistry_eval"
)
DEFAULT_OUTPUT = Path("outputs/chemistry-fixtures.jsonl")
DETERMINISM_SEEDS = (0, 1, 42)

HEADER_FIELDS = ("id", "category", "expected", "expected_code", "note")
BODY_FIELDS = ("item", "catalogue_override", "num_distractors", "equation")
CATEGORIES = ("correct", "incorrect", "equivalent", "unsupported", "edge")
EXPECTATIONS = ("pass", "reject")
SETTINGS = PropertyCheckSettings()

Category = Literal["correct", "incorrect", "equivalent", "unsupported", "edge"]
Expectation = Literal["pass", "reject"]
FixtureKind = Literal["template", "equation"]


@dataclass(frozen=True)
class Fixture:
    """One frozen template or equation plus the header that states its expectation."""

    path: Path
    id: str
    category: Category
    expected: Expectation
    expected_code: str | None
    note: str
    kind: FixtureKind
    item: ChemistryItemSpec | None = None
    catalogue_override: CatalogueSnapshot | None = None
    num_distractors: int | None = None
    equation: tuple[list[str], list[str]] | None = None
    spec: ChemistryTemplateSpec | None = None
    schema_error: str | None = None


@dataclass
class FixtureResult:
    """One fixture's observed outcome and the checks that produced it."""

    fixture: Fixture
    actual: Expectation
    matched: bool
    codes: list[str]
    checks: dict[str, dict[str, Any]]
    findings: list[str]
    examples_checked: int
    declared_domain_size: int
    runtime_ms: float
    determinism: dict[str, Any] | None = None
    mismatch_reasons: list[str] = field(default_factory=list)

    def to_record(self) -> dict[str, Any]:
        return {
            "id": self.fixture.id,
            "category": self.fixture.category,
            "kind": self.fixture.kind,
            "expected": self.fixture.expected,
            "expected_code": self.fixture.expected_code,
            "note": self.fixture.note,
            "actual": self.actual,
            "matched": self.matched,
            "codes": self.codes,
            "checks": self.checks,
            "findings": self.findings[:20],
            "examples_checked": self.examples_checked,
            "declared_domain_size": self.declared_domain_size,
            "runtime_ms": round(self.runtime_ms, 3),
            "determinism": self.determinism,
            "mismatch_reasons": self.mismatch_reasons,
        }

    def mismatch_record(self) -> dict[str, Any]:
        return {
            "id": self.fixture.id,
            "category": self.fixture.category,
            "kind": self.fixture.kind,
            "expected": self.fixture.expected,
            "actual": self.actual,
            "expected_code": self.fixture.expected_code,
            "codes": self.codes,
            "reasons": self.mismatch_reasons,
        }


def load_fixtures(directory: Path = FIXTURES_DIR) -> list[Fixture]:
    """Load every JSON fixture in declaration order."""
    paths = sorted(Path(directory).glob("*.json"))
    if not paths:
        raise ValueError(f"no chemistry fixtures found in {directory}")
    return [load_fixture(path) for path in paths]


def load_fixture(path: Path) -> Fixture:
    """Load one fixture and validate its header, item and snapshot separately."""
    payload = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise ValueError(f"{path.name} must contain a JSON object")

    header = _fixture_header(path, payload)
    has_item = "item" in payload
    has_equation = "equation" in payload
    if has_item == has_equation:
        raise ValueError(f"{path.name} must declare exactly one of item or equation")
    if "catalogue_override" in payload and not has_item:
        raise ValueError(f"{path.name} may only override the catalogue for an item")

    if has_equation:
        return _equation_fixture(path, payload, header)
    return _template_fixture(path, payload, header)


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
    expected_code = payload["expected_code"]
    if expected_code is not None and (
        not isinstance(expected_code, str) or not expected_code.strip()
    ):
        raise ValueError(f"{path.name} has an invalid expected_code")
    if expected == "pass" and expected_code is not None:
        raise ValueError(f"{path.name} expects a pass but declares an expected_code")
    note = payload["note"]
    if not isinstance(note, str) or not note.strip():
        raise ValueError(f"{path.name} requires a note")

    return {
        "id": identifier,
        "category": category,
        "expected": expected,
        "expected_code": expected_code,
        "note": note,
    }


def _template_fixture(
    path: Path, payload: dict[str, Any], header: dict[str, Any]
) -> Fixture:
    item: ChemistryItemSpec | None = None
    spec: ChemistryTemplateSpec | None = None
    override: CatalogueSnapshot | None = None
    schema_error: str | None = None
    num_distractors = payload.get("num_distractors")
    if num_distractors is not None and (
        type(num_distractors) is not int or num_distractors < 1
    ):
        raise ValueError(f"{path.name} has an invalid num_distractors")

    try:
        item = ChemistryItemSpec.model_validate(payload["item"])
        if "catalogue_override" in payload:
            override = CatalogueSnapshot.model_validate(payload["catalogue_override"])
            catalogue = override
        else:
            catalogue = CatalogueSnapshot.model_validate(
                _live_snapshot(reaction_ids(item))
            )
        spec = ChemistryTemplateSpec(item=item, catalogue=catalogue)
    except (ValidationError, ValueError) as exc:
        schema_error = f"{type(exc).__name__}: {exc}"

    return Fixture(
        path=path,
        kind="template",
        item=item,
        spec=spec,
        catalogue_override=override,
        num_distractors=num_distractors,
        schema_error=schema_error,
        **header,
    )


def _equation_fixture(
    path: Path, payload: dict[str, Any], header: dict[str, Any]
) -> Fixture:
    raw = payload["equation"]
    if not isinstance(raw, dict) or set(raw) != {"reactants", "products"}:
        raise ValueError(f"{path.name} must declare reactants and products")
    reactants = raw["reactants"]
    products = raw["products"]
    if not isinstance(reactants, list) or not isinstance(products, list):
        raise ValueError(f"{path.name} needs reactant and product lists")
    if not all(isinstance(value, str) and value for value in [*reactants, *products]):
        raise ValueError(f"{path.name} needs non-empty formula strings")

    return Fixture(
        path=path,
        kind="equation",
        equation=(list(reactants), list(products)),
        **header,
    )


def _live_snapshot(reaction_ids_: list[str]) -> dict[str, Any]:
    """Return the live catalogue snapshot payload for the declared reactions."""
    catalogue = load_catalogue()
    family = catalogue.family(catalogue.reaction(reaction_ids_[0]).family)
    return {
        "catalogue_version": catalogue.catalogue_version,
        "catalogue_sha256": catalogue_sha256(),
        "family": {
            "id": family.id,
            "title": family.title,
            "description": family.description,
        },
        "reactions": [
            catalogue.reaction(reaction_id).model_dump()
            for reaction_id in reaction_ids_
        ],
    }


def evaluate_fixture(fixture: Fixture) -> FixtureResult:
    """Run every check the application would require for this fixture."""
    started = time.perf_counter()
    checks: dict[str, dict[str, Any]] = {}
    findings: list[str] = []
    codes: list[str] = []
    examples_checked = 0
    declared_domain_size = 0
    artifact = None

    if fixture.kind == "equation":
        checks["balance_equation"] = _equation_check(fixture)
        if checks["balance_equation"]["status"] != "passed":
            codes.extend(checks["balance_equation"]["codes"])
            findings.extend(checks["balance_equation"]["findings"])
    elif fixture.spec is None:
        checks["schema"] = {
            "status": "rejected",
            "codes": ["SCHEMA_INVALID"],
            "findings": [fixture.schema_error or "fixture is not schema valid"],
        }
        findings.extend(checks["schema"]["findings"])
        codes.append("SCHEMA_INVALID")
    else:
        spec = fixture.spec
        balance = check_balance(spec, SETTINGS)
        options = check_options(spec, SETTINGS)
        checks["balance"] = _check_from_report(balance)
        checks["options"] = _check_from_report(options)
        examples_checked = int(options.get("examples_checked", 0))
        declared_domain_size = int(options.get("declared_domain_size", 0))

        for name in ("balance", "options"):
            check = checks[name]
            if check["status"] != "passed":
                codes.extend(code for code in check["codes"] if code not in codes)
                findings.extend(f"{name}: {item}" for item in check.get("findings", []))

        if checks["balance"]["status"] == "passed" and (
            checks["options"]["status"] == "passed"
        ):
            try:
                artifact = _validated_artifact(fixture, balance, options)
            except Exception as exc:  # noqa: BLE001 - a broken finalise must not pass
                checks["finalise"] = {
                    "status": "rejected",
                    "codes": ["FINALISE_FAILED"],
                    "findings": [f"{type(exc).__name__}: {exc}"],
                }
                codes.append("FINALISE_FAILED")
                findings.append(f"finalise: {type(exc).__name__}: {exc}")

    actual: Expectation = (
        "pass"
        if checks
        and all(check["status"] in {"passed", "skipped"} for check in checks.values())
        else "reject"
    )
    determinism = (
        _determinism_check(artifact)
        if actual == "pass" and artifact is not None
        else None
    )

    reasons: list[str] = []
    if actual != fixture.expected:
        reasons.append(f"expected {fixture.expected}, observed {actual}")
    if fixture.expected_code is not None and fixture.expected_code not in codes:
        reasons.append(
            f"expected code {fixture.expected_code!r}, observed {sorted(set(codes))}"
        )
    if actual == "pass" and not _deterministic(determinism):
        reasons.append("passing fixture did not expand deterministically offline")

    return FixtureResult(
        fixture=fixture,
        actual=actual,
        matched=not reasons,
        codes=codes,
        checks=checks,
        findings=findings,
        examples_checked=examples_checked,
        declared_domain_size=declared_domain_size,
        runtime_ms=(time.perf_counter() - started) * 1000,
        determinism=determinism,
        mismatch_reasons=reasons,
    )


def _equation_check(fixture: Fixture) -> dict[str, Any]:
    assert fixture.equation is not None
    reactants, products = fixture.equation
    try:
        result = balance_equation(reactants, products)
    except (BalanceError, FormulaError) as error:
        return {
            "status": "rejected",
            "codes": [error.code],
            "findings": [error.message],
        }
    return {
        "status": "passed",
        "codes": [],
        "findings": [],
        "coefficients": list(result.coefficients),
        "elements": list(result.elements),
    }


def _check_from_report(report: dict[str, Any]) -> dict[str, Any]:
    passed = report["status"] == "passed"
    return {
        "status": "passed" if passed else "rejected",
        "codes": [] if passed else [item["code"] for item in report["findings"]],
        "findings": [
            f"{item['code']}: {item['message']}" for item in report["findings"]
        ],
        "examples_checked": report.get("examples_checked"),
        "declared_domain_size": report.get("declared_domain_size"),
        "whole_domain": report.get("whole_domain"),
        "seed": report.get("seed"),
    }


def _validated_artifact(
    fixture: Fixture, balance: dict[str, Any], options: dict[str, Any]
) -> Any:
    """Finalise a passing template exactly as the application does."""
    spec = fixture.spec
    assert spec is not None
    candidate = ChemistryTemplateCandidate(
        item=spec.item,
        template_id=f"chemistry.fixture.{fixture.id}",
        difficulty="easy",
        catalogue=spec.catalogue,
    )
    evidence = [
        _report_evidence(CHEMISTRY_BALANCE_TOOL, balance),
        _report_evidence(CHEMISTRY_OPTIONS_TOOL, options),
    ]
    return ChemistryDomain().finalize_checked_template(
        candidate, evidence, advisory_checks=frozenset()
    )


def _report_evidence(tool: str, report: dict[str, Any]) -> ToolEvidence:
    return ToolEvidence(
        tool=tool,
        version="0.1.0",
        status=report["status"],
        findings=[ToolFinding.model_validate(item) for item in report["findings"]],
        details={
            key: value
            for key, value in report.items()
            if key not in {"status", "findings"}
        },
    )


def _determinism_check(artifact: Any) -> dict[str, Any]:
    if artifact is None:
        return {
            "seeds": list(DETERMINISM_SEEDS),
            "identical": False,
            "no_external_calls": False,
            "external_calls": [],
            "expansions": [],
            "error": "no checked template to expand",
        }

    calls: list[str] = []
    expansions: list[dict[str, Any]] = []
    error: str | None = None
    try:
        with _offline_guard(calls):
            for seed in DETERMINISM_SEEDS:
                first = ChemistryDomain().generate_question(artifact, seed=seed)
                second = ChemistryDomain().generate_question(artifact, seed=seed)
                expansions.append(
                    {
                        "seed": seed,
                        "identical": first == second,
                        "question": first.question,
                        "choices": first.choices,
                        "correct_index": first.correct_index,
                    }
                )
    except Exception as exc:  # noqa: BLE001 - failure is recorded, never approved
        error = f"{type(exc).__name__}: {exc}"

    identical = bool(expansions) and all(
        expansion["identical"] for expansion in expansions
    )
    return {
        "seeds": list(DETERMINISM_SEEDS),
        "identical": identical,
        "no_external_calls": not calls,
        "external_calls": calls,
        "expansions": expansions,
        "error": error,
    }


def _deterministic(determinism: dict[str, Any] | None) -> bool:
    return bool(
        determinism
        and determinism["identical"]
        and determinism["no_external_calls"]
        and determinism["error"] is None
    )


@contextmanager
def _offline_guard(calls: list[str]) -> Iterator[None]:
    """Fail if expansion attempts a model, MCP worker or network call."""
    restores: list[tuple[Any, str, Any]] = []

    def replace(module: Any, name: str, label: str) -> None:
        original = getattr(module, name)

        def blocked(*args: Any, **kwargs: Any) -> Any:
            calls.append(label)
            raise AssertionError(f"{label} is not allowed during expansion")

        setattr(module, name, blocked)
        restores.append((module, name, original))

    replace(socket, "create_connection", "socket.create_connection")
    replace(socket, "getaddrinfo", "socket.getaddrinfo")
    replace(socket.socket, "connect", "socket.socket.connect")
    replace(chemistry_tools, "run_isolated", "chemistry_tools.run_isolated")
    replace(isolated_process, "run_json_worker", "isolated_process.run_json_worker")

    try:
        yield
    finally:
        for module, name, original in reversed(restores):
            setattr(module, name, original)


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

    expected_vs_actual = {
        expected: {
            actual: sum(
                1
                for result in results
                if result.fixture.expected == expected and result.actual == actual
            )
            for actual in EXPECTATIONS
        }
        for expected in EXPECTATIONS
    }

    determinism = {
        "checked": sum(1 for result in results if result.determinism is not None),
        "identical": sum(
            1
            for result in results
            if result.determinism is not None and result.determinism["identical"]
        ),
        "no_external_calls": sum(
            1
            for result in results
            if result.determinism is not None
            and result.determinism["no_external_calls"]
        ),
    }

    mismatches = [result.mismatch_record() for result in results if not result.matched]
    return {
        "fixture_count": len(results),
        "matched": sum(result.matched for result in results),
        "mismatched": len(mismatches),
        "categories": categories,
        "expected_vs_actual": expected_vs_actual,
        "determinism": determinism,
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
        description="Run the frozen chemistry fixtures offline."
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
