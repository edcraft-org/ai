"""Property-based checking: coverage, claimed answers, budgets, and options."""

from __future__ import annotations

import copy

from biology_helpers import conditional_count_template, simple_probability_template

from edcraft_validator.domains.biology.biology_schemas import MonohybridTemplateSpec
from edcraft_validator.domains.biology.checking import check_template
from edcraft_validator.validation.property_checks import PropertyCheckSettings


def large_domain_item() -> MonohybridTemplateSpec:
    payload = copy.deepcopy(simple_probability_template())
    payload["parameters"] = [
        {"name": "parent1", "kind": "genotype", "values": ["PP", "Pp", "pp"]},
        {"name": "parent2", "kind": "genotype", "values": ["PP", "Pp", "pp"]},
        {"name": "target", "kind": "genotype", "values": ["PP", "Pp", "pp"]},
        {
            "name": "n",
            "kind": "count",
            "values": [
                "4",
                "8",
                "12",
                "16",
                "20",
                "24",
                "28",
                "32",
                "36",
                "40",
                "44",
                "48",
            ],
        },
    ]
    payload["question"] = {
        "quantity": "expected_count",
        "target": {"kind": "genotype", "param": "target"},
        "offspring_count": "n",
    }
    payload["answer_recipe"]["claimed_examples"] = [
        {
            "parameters": {
                "parent1": "Pp",
                "parent2": "Pp",
                "target": "Pp",
                "n": "44",
            },
            "answer": "22",
        }
    ]
    payload["distractors"] = [
        {
            "rule": "complement",
            "misconception": "counts the other genotypes",
            "reason": "N - key",
        }
    ]
    return MonohybridTemplateSpec.model_validate(payload)


def colliding_options_item() -> MonohybridTemplateSpec:
    payload = copy.deepcopy(simple_probability_template())
    payload["parameters"] = [
        {"name": "parent1", "kind": "genotype", "values": ["PP"]},
        {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
        {"name": "target", "kind": "genotype", "values": ["Pp"]},
    ]
    payload["question"]["given"] = {"phenotype": "dominant"}
    payload["answer_recipe"]["claimed_examples"] = [
        {
            "parameters": {
                "parent1": "PP",
                "parent2": "Pp",
                "target": "Pp",
            },
            "answer": "1/2",
        }
    ]
    payload["distractors"] = [
        {
            "rule": "unconditioned",
            "misconception": "ignores conditioning",
            "reason": "1/2 of all offspring",
        }
    ]
    return MonohybridTemplateSpec.model_validate(payload)


def test_valid_example_passes_both_aspects_with_whole_domain() -> None:
    item = MonohybridTemplateSpec.model_validate(conditional_count_template())
    cross = check_template(item, aspect="cross")
    assert cross.status == "passed"
    assert cross.findings == []
    assert cross.details["whole_domain"] is True
    assert cross.details["examples_checked"] == 4
    assert cross.details["declared_domain_size"] == 4
    assert cross.details["variants_truncated"] is False

    options = check_template(item, aspect="options")
    assert options.status == "passed"
    assert options.details["variants"][0]["option_values"] == ["45", "30", "90"]


def test_wrong_claimed_answer_fails_with_mismatch() -> None:
    payload = copy.deepcopy(conditional_count_template())
    payload["answer_recipe"]["claimed_examples"][0]["answer"] = "61"
    item = MonohybridTemplateSpec.model_validate(payload)
    report = check_template(item, aspect="cross")
    assert report.status == "failed"
    assert report.findings[0].code == "CLAIMED_ANSWER_MISMATCH"
    assert report.details["failed_variant"]["parameters"]["n"] == "90"


def test_large_domain_is_sampled_and_passes() -> None:
    item = large_domain_item()
    report = check_template(item, aspect="cross")
    assert report.status == "passed"
    assert report.details["declared_domain_size"] == 3 * 3 * 3 * 12
    assert report.details["whole_domain"] is False
    assert report.details["examples_checked"] <= 32 + 3
    assert len(report.details["variants"]) <= 32


def test_budget_exhaustion_is_an_error_with_the_named_code() -> None:
    item = MonohybridTemplateSpec.model_validate(conditional_count_template())
    report = check_template(
        item,
        PropertyCheckSettings(max_execution_calls=1),
        aspect="cross",
    )
    assert report.status == "error"
    assert report.findings[0].code == "PROPERTY_CHECK_BUDGET_EXCEEDED"


def test_impossible_variant_fails_with_the_named_code() -> None:
    payload = copy.deepcopy(conditional_count_template())
    payload["parameters"] = [
        {"name": "parent1", "kind": "genotype", "values": ["pp"]},
        {"name": "parent2", "kind": "genotype", "values": ["pp"]},
        {"name": "target", "kind": "genotype", "values": ["Pp"]},
        {"name": "n", "kind": "count", "values": ["90"]},
    ]
    payload["answer_recipe"]["claimed_examples"][0]["parameters"] = {
        "parent1": "pp",
        "parent2": "pp",
        "target": "Pp",
        "n": "90",
    }
    payload["answer_recipe"]["claimed_examples"][0]["answer"] = "0"
    item = MonohybridTemplateSpec.model_validate(payload)
    report = check_template(item, aspect="cross")
    assert report.status == "failed"
    assert report.findings[0].code == "CONDITION_IMPOSSIBLE"
    assert report.details["failed_variant"]["parameters"]["parent1"] == "pp"


def test_undeclared_claimed_value_fails() -> None:
    payload = copy.deepcopy(conditional_count_template())
    payload["answer_recipe"]["claimed_examples"][0]["parameters"]["n"] = "95"
    item = MonohybridTemplateSpec.model_validate(payload)
    report = check_template(item, aspect="cross")
    assert report.status == "failed"
    assert report.findings[0].code == "CLAIMED_EXAMPLE_NOT_DECLARED"


def test_colliding_distractor_fails_only_the_options_aspect() -> None:
    item = colliding_options_item()
    cross = check_template(item, aspect="cross")
    assert cross.status == "passed"

    options = check_template(item, aspect="options")
    assert options.status == "failed"
    assert options.findings[0].code == "DISTRACTOR_EQUALS_KEY"
    failed = options.details["failed_variant"]
    assert failed["parameters"] == {
        "parent1": "PP",
        "parent2": "Pp",
        "target": "Pp",
    }
    assert failed["parents"] == {"parent1": "PP", "parent2": "Pp"}
    assert failed["key"] == "1/2"


def test_a_failure_found_before_the_budget_runs_out_is_still_a_failure() -> None:
    # Shrinking replays the failing input and exhausts a one-call budget. The
    # report must keep the real failure instead of an inconclusive error.
    item = colliding_options_item()
    report = check_template(
        item, PropertyCheckSettings(max_execution_calls=1), aspect="options"
    )
    assert report.status == "failed"
    assert report.findings[0].code == "DISTRACTOR_EQUALS_KEY"
