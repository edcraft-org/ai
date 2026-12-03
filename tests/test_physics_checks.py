"""Unit tests for the physics property-checked template checks."""

from __future__ import annotations

import copy
from typing import Any

import pytest
from physics_helpers import (
    SPEC_BUILDERS,
    acceleration_from_forces_spec,
    mass_spec,
    missing_force_spec,
    net_force_spec,
    op,
    param,
)

from edcraft_validator.domains.physics import correctness
from edcraft_validator.domains.physics.checks import (
    validate_options,
    verify_item,
    verify_text,
)
from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec


def load(data: dict[str, Any]) -> PhysicsTemplateSpec:
    return PhysicsTemplateSpec.model_validate(data)


@pytest.mark.parametrize("builder", SPEC_BUILDERS)
def test_each_target_passes_all_three_checks(builder: Any) -> None:
    spec = load(builder())

    item = verify_item(spec)
    options = validate_options(spec)
    stem = verify_text(spec)

    assert item.status == "passed"
    assert item.findings == []
    assert options.status == "passed"
    assert options.findings == []
    assert stem.status == "passed"
    assert stem.findings == []


def test_item_details_carry_the_target_contract() -> None:
    spec = load(mass_spec())

    details = verify_item(spec).details

    assert details["target"] == "mass"
    assert details["unit"] == "kg"
    assert details["dimension"] == [1, 0, 0]
    assert details["rule"] == "m = F_net / a"
    assert details["answer_form"] == "magnitude"
    assert details["checking_mode"] == "property_based"
    assert details["seed"] == 0
    assert details["max_examples"] == 32
    assert details["max_execution_calls"] == 128
    assert "first_failure" not in details


@pytest.mark.parametrize(
    ("builder", "size"),
    [(mass_spec, 6), (missing_force_spec, 12), (net_force_spec, 9)],
)
def test_a_small_domain_is_covered_completely(builder: Any, size: int) -> None:
    details = verify_item(load(builder())).details

    assert details["whole_domain"] is True
    assert details["declared_domain_size"] == size
    assert details["examples_checked"] == size


def _large_net_force_spec() -> dict[str, Any]:
    data = net_force_spec()
    data["parameters"][0]["values"] = [str(value) for value in range(1, 13)]
    data["parameters"][1]["values"] = [
        f"{(100 + 2 * step) // 100}.{(100 + 2 * step) % 100:02d}" for step in range(16)
    ]
    return data


def test_a_large_domain_is_sampled_within_the_budget() -> None:
    spec = load(_large_net_force_spec())
    details = verify_item(spec).details

    assert details["declared_domain_size"] == 192
    assert details["whole_domain"] is False
    assert details["examples_checked"] >= 32


def test_a_wrong_key_recipe_fails_with_the_first_failure() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["answer_recipe"] = op("div", param("F1"), param("m"))

    evidence = verify_item(load(data))

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "PHYSICS_ANSWER_MISMATCH"
    first = evidence.details["first_failure"]
    assert first["code"] == "PHYSICS_ANSWER_MISMATCH"
    assert first["variant"].startswith("m=")
    assert isinstance(first["canonical"], str)
    assert isinstance(first["recipe_value"], str)
    assert first["canonical"] != first["recipe_value"]


def test_contradictory_assumptions_fail() -> None:
    data = mass_spec()
    data["parameters"][1]["values"] = ["0", "2"]

    evidence = verify_item(load(data))

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "PHYSICS_CONTRADICTORY_ASSUMPTIONS"
    assert evidence.details["first_failure"]["code"] == (
        "PHYSICS_CONTRADICTORY_ASSUMPTIONS"
    )


def test_an_inexact_answer_fails_before_rendering() -> None:
    data = net_force_spec()
    data["parameters"][0]["values"] = ["0.1"]
    data["parameters"][1]["values"] = ["0.05"]

    evidence = verify_item(load(data))

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "PHYSICS_ANSWER_NOT_EXACT"


def test_a_distractor_equal_to_the_key_at_one_combination_is_caught() -> None:
    data = net_force_spec()
    data["parameters"][0]["values"] = ["2"]
    data["parameters"][1]["values"] = ["1", "2", "3"]
    data["body"]["distractors"][0]["recipe"] = op(
        "div", op("mul", param("m"), param("a")), param("a")
    )

    evidence = validate_options(load(data))

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "DISTRACTOR_EQUALS_KEY"
    assert "distractor 1" in evidence.findings[0].message
    first = evidence.details["first_failure"]
    assert first["variant"] == "m=2, a=1"
    assert first["canonical"] == "2"
    assert first["recipe_value"] == "2"
    failed = [
        entry for entry in evidence.details["options"] if entry["status"] == "failed"
    ]
    assert [entry["index"] for entry in failed] == [1]


def test_duplicate_distractors_are_caught() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["distractors"][1]["recipe"] = copy.deepcopy(
        data["body"]["distractors"][0]["recipe"]
    )

    evidence = validate_options(load(data))

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "DISTRACTOR_DUPLICATE"
    assert "distractor 2" in evidence.findings[0].message


def test_inexact_distractors_are_caught() -> None:
    data = acceleration_from_forces_spec()
    data["body"]["distractors"][0]["recipe"] = op("div", param("F1"), {"const": "3"})

    evidence = validate_options(load(data))

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "DISTRACTOR_NOT_EXACT"


def test_negative_magnitude_distractors_are_not_physical() -> None:
    data = mass_spec()
    data["body"]["distractors"][0]["recipe"] = op("neg", param("F"))

    evidence = validate_options(load(data))

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "DISTRACTOR_NOT_PHYSICAL"


def test_a_dimension_inconsistent_distractor_passes_but_is_recorded() -> None:
    evidence = validate_options(load(mass_spec()))

    assert evidence.status == "passed"
    assert evidence.details["whole_domain"] is True
    entries = evidence.details["options"]
    assert [entry["index"] for entry in entries] == [1, 2, 3]
    assert all(entry["status"] == "passed" for entry in entries)
    assert entries[0]["dimension_consistent"] is False


def test_budget_exhaustion_is_an_error() -> None:
    evidence = verify_item(load(mass_spec()), timeout_seconds=1e-9)

    assert evidence.status == "error"
    assert [finding.code for finding in evidence.findings] == [
        "PROPERTY_CHECK_BUDGET_EXCEEDED"
    ]
    assert evidence.details["timeout_seconds"] == 1e-9


def test_an_unexpected_exception_is_reported_without_its_message(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def explode(template: PhysicsTemplateSpec, combination: dict[str, str]) -> None:
        raise RuntimeError("internal detail")

    monkeypatch.setattr(correctness, "check_key", explode)

    evidence = verify_item(load(mass_spec()))

    assert evidence.status == "error"
    assert evidence.findings[0].code == "TOOL_FAILURE"
    assert evidence.findings[0].message == "physics item check failed with RuntimeError"


def test_text_check_reports_the_placeholders() -> None:
    evidence = verify_text(load(acceleration_from_forces_spec()))

    assert evidence.status == "passed"
    assert evidence.details == {"placeholders": ["m", "F1", "F2"]}


@pytest.mark.parametrize(
    ("stem", "expected"),
    [
        (
            "Two forces act on a {m} box: {F1}.",
            "PLACEHOLDER_MISSING",
        ),
        (
            "Two forces act on a {m} box: {F1}, {F2} and {F2}.",
            "PLACEHOLDER_REPEATED",
        ),
        (
            "Two forces act on a {m} box: {F1} and {F3}.",
            "PLACEHOLDER_UNKNOWN",
        ),
        (
            "Two forces act on a {m} box at t = 5 s: {F1} and {F2}.",
            "LITERAL_NUMBER_IN_TEXT",
        ),
        (
            "Two forces act on a {m} box: {F1} and {F2}?",
            "QUESTION_IN_STEM",
        ),
    ],
)
def test_text_check_fails_with_each_text_code(stem: str, expected: str) -> None:
    data = acceleration_from_forces_spec()
    data["body"]["text"] = stem

    evidence = verify_text(load(data))

    assert evidence.status == "failed"
    assert expected in [finding.code for finding in evidence.findings]
    assert evidence.details["placeholders"]
