"""Distractor rules: values, applicability, collisions, and ranges."""

from __future__ import annotations

from fractions import Fraction

import pytest
from biology_helpers import (
    conditional_count_template,
    ratio_template,
    simple_probability_template,
)

from edcraft_validator.domains.biology.biology_schemas import (
    DistractorSpec,
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.biology.cross import BiologyCheckError
from edcraft_validator.domains.biology.options import (
    check_applicability,
    check_options,
    distractor_value,
    is_applicable,
    validate_option_value,
)


def probability_item(
    parent1: str = "Pp",
    parent2: str = "Pp",
    target: str = "Pp",
    given: str = "dominant",
) -> MonohybridTemplateSpec:
    payload = simple_probability_template()
    payload["parameters"] = [
        {"name": "parent1", "kind": "genotype", "values": [parent1]},
        {"name": "parent2", "kind": "genotype", "values": [parent2]},
        {"name": "target", "kind": "genotype", "values": [target]},
    ]
    payload["question"]["given"] = {"phenotype": given}
    payload["answer_recipe"]["claimed_examples"][0]["parameters"] = {
        "parent1": parent1,
        "parent2": parent2,
        "target": target,
    }
    payload["answer_recipe"]["claimed_examples"][0]["answer"] = "1/2"
    payload["distractors"] = []
    return MonohybridTemplateSpec.model_validate(payload)


def count_item() -> MonohybridTemplateSpec:
    payload = conditional_count_template()
    payload["parameters"] = [
        {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
        {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
        {"name": "target", "kind": "genotype", "values": ["Pp"]},
        {"name": "n", "kind": "count", "values": ["90"]},
    ]
    payload["answer_recipe"]["claimed_examples"][0]["parameters"]["n"] = "90"
    payload["answer_recipe"]["claimed_examples"][0]["answer"] = "60"
    payload["distractors"] = []
    return MonohybridTemplateSpec.model_validate(payload)


def phenotype_ratio_item() -> MonohybridTemplateSpec:
    payload = ratio_template()
    payload["question"] = {"quantity": "ratio", "ratio_kind": "phenotype"}
    payload["answer_recipe"]["claimed_examples"][0]["answer"] = "3 purple : 1 white"
    payload["distractors"] = []
    return MonohybridTemplateSpec.model_validate(payload)


def rule(rule_name: str, value: str | None = None) -> DistractorSpec:
    return DistractorSpec(
        rule=rule_name,
        misconception="test misconception",
        value=value,
    )


def error_code(call) -> str:
    with pytest.raises(BiologyCheckError) as caught:
        call()
    return caught.value.code


def test_all_rules_are_applicable_where_the_spec_says_so() -> None:
    probability = probability_item()
    ratio = MonohybridTemplateSpec.model_validate(ratio_template())
    phenotype_ratio = phenotype_ratio_item()

    for name in (
        "unconditioned",
        "reverse_condition",
        "forget_heterozygote",
        "phenotype_for_genotype",
        "uniform_genotype_classes",
        "complement",
        "swap_dominance",
        "fixed_value",
    ):
        assert is_applicable(name, probability), name

    assert is_applicable("phenotype_ratio_for_genotype", ratio)
    assert not is_applicable("genotype_ratio_for_phenotype", ratio)
    assert is_applicable("genotype_ratio_for_phenotype", phenotype_ratio)
    assert not is_applicable("unconditioned", ratio)
    assert not is_applicable("uniform_genotype_classes", ratio)


@pytest.mark.parametrize(
    ("parent1", "parent2", "expected"),
    [
        ("Pp", "Pp", Fraction(1, 2)),
        ("PP", "pp", Fraction(1)),
    ],
)
def test_unconditioned_values(parent1: str, parent2: str, expected: Fraction) -> None:
    item = probability_item(parent1, parent2, "Pp")
    values = {"parent1": parent1, "parent2": parent2, "target": "Pp"}
    assert distractor_value(item, values, rule("unconditioned")) == expected


@pytest.mark.parametrize(
    ("parent1", "parent2", "expected"),
    [
        ("Pp", "Pp", Fraction(1)),
        ("PP", "pp", Fraction(1)),
    ],
)
def test_reverse_condition_values(
    parent1: str, parent2: str, expected: Fraction
) -> None:
    item = probability_item(parent1, parent2, "Pp")
    values = {"parent1": parent1, "parent2": parent2, "target": "Pp"}
    assert distractor_value(item, values, rule("reverse_condition")) == expected


def test_forget_heterozygote_values_and_undefined_condition() -> None:
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp"}
    assert distractor_value(
        probability_item(), values, rule("forget_heterozygote")
    ) == Fraction(0)
    other = probability_item("PP", "pp", "Pp")
    other_values = {"parent1": "PP", "parent2": "pp", "target": "Pp"}
    assert (
        error_code(
            lambda: distractor_value(other, other_values, rule("forget_heterozygote"))
        )
        == "DISTRACTOR_UNDEFINED"
    )


@pytest.mark.parametrize(
    ("parent1", "parent2", "expected"),
    [
        ("Pp", "Pp", Fraction(1)),
        ("PP", "pp", Fraction(1)),
    ],
)
def test_phenotype_for_genotype_values(
    parent1: str, parent2: str, expected: Fraction
) -> None:
    item = probability_item(parent1, parent2, "Pp")
    values = {"parent1": parent1, "parent2": parent2, "target": "Pp"}
    assert distractor_value(item, values, rule("phenotype_for_genotype")) == expected


@pytest.mark.parametrize(
    ("parent1", "parent2", "expected"),
    [
        ("Pp", "Pp", Fraction(1, 2)),
        ("PP", "pp", Fraction(1)),
    ],
)
def test_uniform_genotype_classes_values(
    parent1: str, parent2: str, expected: Fraction
) -> None:
    item = probability_item(parent1, parent2, "Pp")
    values = {"parent1": parent1, "parent2": parent2, "target": "Pp"}
    assert distractor_value(item, values, rule("uniform_genotype_classes")) == expected


@pytest.mark.parametrize(
    ("parent1", "parent2", "expected"),
    [
        ("Pp", "Pp", Fraction(1, 3)),
        ("PP", "pp", Fraction(0)),
    ],
)
def test_complement_values(parent1: str, parent2: str, expected: Fraction) -> None:
    item = probability_item(parent1, parent2, "Pp")
    values = {"parent1": parent1, "parent2": parent2, "target": "Pp"}
    assert distractor_value(item, values, rule("complement")) == expected


@pytest.mark.parametrize(
    ("parent1", "parent2", "expected"),
    [
        ("Pp", "Pp", Fraction(2, 3)),
        ("PP", "pp", Fraction(1)),
    ],
)
def test_swap_dominance_values(parent1: str, parent2: str, expected: Fraction) -> None:
    item = probability_item(parent1, parent2, "Pp")
    values = {"parent1": parent1, "parent2": parent2, "target": "Pp"}
    assert distractor_value(item, values, rule("swap_dominance")) == expected


def test_expected_count_rules_multiply_by_n() -> None:
    item = count_item()
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp", "n": "90"}
    assert distractor_value(item, values, rule("unconditioned")) == 45
    assert distractor_value(item, values, rule("complement")) == 30
    assert distractor_value(item, values, rule("reverse_condition")) == 90
    assert distractor_value(item, values, rule("forget_heterozygote")) == 0
    assert distractor_value(item, values, rule("phenotype_for_genotype")) == 90
    assert distractor_value(item, values, rule("uniform_genotype_classes")) == 45
    assert distractor_value(item, values, rule("swap_dominance")) == 60
    assert distractor_value(item, values, rule("fixed_value", "60")) == 60


def test_ratio_rules_return_the_other_kind() -> None:
    genotype_item = MonohybridTemplateSpec.model_validate(ratio_template())
    genotype_values = {"parent1": "Pp", "parent2": "Pp"}
    assert distractor_value(
        genotype_item,
        genotype_values,
        rule("phenotype_ratio_for_genotype"),
    ) == (("purple", 3), ("white", 1))

    phenotype_item = phenotype_ratio_item()
    phenotype_values = {"parent1": "Pp", "parent2": "Pp"}
    assert distractor_value(
        phenotype_item,
        phenotype_values,
        rule("genotype_ratio_for_phenotype"),
    ) == (("PP", 1), ("Pp", 2), ("pp", 1))


def test_ratio_rules_on_another_cross() -> None:
    genotype_item = MonohybridTemplateSpec.model_validate(ratio_template())
    genotype_values = {"parent1": "Pp", "parent2": "pp"}
    assert distractor_value(
        genotype_item,
        genotype_values,
        rule("phenotype_ratio_for_genotype"),
    ) == (("purple", 1), ("white", 1))

    phenotype_item = phenotype_ratio_item()
    phenotype_values = {"parent1": "Pp", "parent2": "pp"}
    assert distractor_value(
        phenotype_item,
        phenotype_values,
        rule("genotype_ratio_for_phenotype"),
    ) == (("Pp", 1), ("pp", 1))


def test_fixed_value_uses_the_answer_parser() -> None:
    item = probability_item()
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp"}
    assert distractor_value(item, values, rule("fixed_value", "2/4")) == Fraction(1, 2)
    ratio_item = phenotype_ratio_item()
    ratio_values = {"parent1": "Pp", "parent2": "Pp"}
    assert distractor_value(
        ratio_item, ratio_values, rule("fixed_value", "1 purple : 3 white")
    ) == (("purple", 1), ("white", 3))
    assert (
        error_code(lambda: distractor_value(item, values, rule("fixed_value", "0.5")))
        == "MALFORMED_ANSWER"
    )


def test_unconditioned_collides_with_the_key_for_PP_x_Pp() -> None:
    item = probability_item("PP", "Pp", "Pp")
    payload = item.model_dump()
    payload["distractors"] = [
        {
            "rule": "unconditioned",
            "misconception": "ignores the given phenotype",
            "reason": "half of all offspring are Pp",
        }
    ]
    item = MonohybridTemplateSpec.model_validate(payload)
    values = {"parent1": "PP", "parent2": "Pp", "target": "Pp"}
    assert error_code(lambda: check_options(item, values)) == "DISTRACTOR_EQUALS_KEY"


def test_duplicate_rules_are_not_distinct() -> None:
    payload = probability_item().model_dump()
    payload["distractors"] = [
        {
            "rule": "complement",
            "misconception": "first complement",
            "reason": "one third",
        },
        {
            "rule": "complement",
            "misconception": "second complement",
            "reason": "also one third",
        },
    ]
    item = MonohybridTemplateSpec.model_validate(payload)
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp"}
    assert error_code(lambda: check_options(item, values)) == "DISTRACTORS_NOT_DISTINCT"


def test_inapplicable_rules_are_named() -> None:
    payload = probability_item().model_dump()
    payload["distractors"] = [
        {
            "rule": "genotype_ratio_for_phenotype",
            "misconception": "uses a ratio rule",
            "reason": "not a ratio question",
        }
    ]
    item = MonohybridTemplateSpec.model_validate(payload)
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp"}
    assert (
        error_code(lambda: check_options(item, values))
        == "INAPPLICABLE_DISTRACTOR_RULE"
    )
    codes = {finding.code for finding in check_applicability(item)}
    assert codes == {"INAPPLICABLE_DISTRACTOR_RULE"}


def test_no_options_is_named() -> None:
    item = probability_item()
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp"}
    assert error_code(lambda: check_options(item, values)) == "NO_OPTIONS"


def test_option_ranges_are_validated_directly() -> None:
    assert (
        error_code(lambda: validate_option_value(Fraction(3, 2), "probability"))
        == "DISTRACTOR_OUT_OF_RANGE"
    )
    assert (
        error_code(lambda: validate_option_value(-1, "expected_count"))
        == "DISTRACTOR_OUT_OF_RANGE"
    )
    assert (
        error_code(lambda: validate_option_value(Fraction(1, 2), "expected_count"))
        == "DISTRACTOR_NOT_INTEGER"
    )
    validate_option_value(Fraction(1, 2), "probability")
    validate_option_value(0, "expected_count")


def test_non_integer_count_distractor_is_named() -> None:
    payload = simple_probability_template()
    payload["parameters"] = [
        {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
        {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
        {"name": "target", "kind": "phenotype", "values": ["dominant"]},
        {"name": "n", "kind": "count", "values": ["4"]},
    ]
    payload["question"] = {
        "quantity": "expected_count",
        "target": {"kind": "phenotype", "param": "target"},
        "offspring_count": "n",
    }
    payload["answer_recipe"]["claimed_examples"][0] = {
        "parameters": {
            "parent1": "Pp",
            "parent2": "Pp",
            "target": "dominant",
            "n": "4",
        },
        "answer": "3",
    }
    payload["distractors"] = [
        {
            "rule": "uniform_genotype_classes",
            "misconception": "uniform classes",
            "reason": "two thirds of N",
        }
    ]
    item = MonohybridTemplateSpec.model_validate(payload)
    values = {"parent1": "Pp", "parent2": "Pp", "target": "dominant", "n": "4"}
    assert error_code(lambda: check_options(item, values)) == "DISTRACTOR_NOT_INTEGER"
