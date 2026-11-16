"""The exact monohybrid engine: distributions, keys, answers, and evidence."""

from __future__ import annotations

from fractions import Fraction

import pytest
from biology_helpers import (
    conditional_count_item,
    conditional_count_template,
    ratio_template,
    simple_probability_item,
)

from edcraft_validator.domains.biology.biology_schemas import MonohybridTemplateSpec
from edcraft_validator.domains.biology.cross import (
    BiologyCheckError,
    check_variant,
    compute_key,
    format_value,
    gametes,
    genotype_distribution,
    parse_answer,
    parse_genotype,
    phenotype_distribution,
    punnett,
)

PAIRS = [
    "PP",
    "Pp",
    "pp",
]

# Hand-written counts out of four cells, independent of the engine.
EXPECTED_COUNTS: dict[tuple[str, str], dict[str, int]] = {
    ("PP", "PP"): {"PP": 4, "Pp": 0, "pp": 0},
    ("PP", "Pp"): {"PP": 2, "Pp": 2, "pp": 0},
    ("PP", "pp"): {"PP": 0, "Pp": 4, "pp": 0},
    ("Pp", "PP"): {"PP": 2, "Pp": 2, "pp": 0},
    ("Pp", "Pp"): {"PP": 1, "Pp": 2, "pp": 1},
    ("Pp", "pp"): {"PP": 0, "Pp": 2, "pp": 2},
    ("pp", "PP"): {"PP": 0, "Pp": 4, "pp": 0},
    ("pp", "Pp"): {"PP": 0, "Pp": 2, "pp": 2},
    ("pp", "pp"): {"PP": 0, "Pp": 0, "pp": 4},
}


def brute_force_counts(parent1: str, parent2: str) -> dict[str, int]:
    """Count allele strings with plain integers, as an independent oracle."""
    counts: dict[str, int] = {}
    for left in parent1:
        for right in parent2:
            token = "".join(sorted((left, right)))
            counts[token] = counts.get(token, 0) + 1
    return counts


def phenotype_ratio_item() -> MonohybridTemplateSpec:
    payload = ratio_template()
    payload["question"] = {"quantity": "ratio", "ratio_kind": "phenotype"}
    payload["answer_recipe"]["claimed_examples"][0]["answer"] = "3 purple : 1 white"
    payload["distractors"] = [
        {
            "rule": "genotype_ratio_for_phenotype",
            "misconception": "reports the genotype ratio instead",
            "reason": "1 PP : 2 Pp : 1 pp",
        }
    ]
    return MonohybridTemplateSpec.model_validate(payload)


def error_code(call) -> str:
    with pytest.raises(BiologyCheckError) as caught:
        call()
    return caught.value.code


@pytest.mark.parametrize(("parent1", "parent2"), [(a, b) for a in PAIRS for b in PAIRS])
def test_genotype_distribution_matches_hand_table(parent1: str, parent2: str) -> None:
    distribution = genotype_distribution(parent1, parent2)
    assert list(distribution) == ["PP", "Pp", "pp"]
    scaled = {token: int(value * 4) for token, value in distribution.items()}
    assert scaled == EXPECTED_COUNTS[(parent1, parent2)]
    assert sum(distribution.values()) == Fraction(1)


@pytest.mark.parametrize(("parent1", "parent2"), [(a, b) for a in PAIRS for b in PAIRS])
def test_genotype_distribution_matches_brute_force(parent1: str, parent2: str) -> None:
    distribution = genotype_distribution(parent1, parent2)
    scaled = {token: int(value * 4) for token, value in distribution.items()}
    oracle = brute_force_counts(parent1, parent2)
    assert scaled == {token: oracle.get(token, 0) for token in distribution}


def test_punnett_cells_are_canonical() -> None:
    assert punnett("Pp", "Pp") == [["PP", "Pp"], ["Pp", "pp"]]
    assert punnett("pp", "PP") == [["Pp", "Pp"], ["Pp", "Pp"]]
    assert punnett("Pp", "pp") == [["Pp", "Pp"], ["pp", "pp"]]


def test_gametes_merge_repeated_alleles() -> None:
    assert gametes("PP") == {"P": Fraction(1)}
    assert gametes("Pp") == {"P": Fraction(1, 2), "p": Fraction(1, 2)}
    assert gametes("pp") == {"p": Fraction(1)}


@pytest.mark.parametrize("token", ["pP", "PS", "P", "PPP", "p", "Pp "])
def test_parse_genotype_rejects_non_canonical_tokens(token: str) -> None:
    assert error_code(lambda: parse_genotype(token, "P")) == "MALFORMED_GENOTYPE"


def test_conditioning_uses_the_given_phenotype() -> None:
    item = conditional_count_item()
    values = {"parent1": "Pp", "parent2": "Pp", "target": "PP", "n": "90"}
    assert compute_key(item, values) == Fraction(1, 3) * 90
    assert compute_key(item, values) == 30


def test_conditioning_changes_the_key_for_a_heterozygote_target() -> None:
    item = conditional_count_item()
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp", "n": "90"}
    assert compute_key(item, values) == 60
    assert format_value(compute_key(item, values), item) == "60"


def test_impossible_condition_is_named() -> None:
    item = conditional_count_item()
    values = {"parent1": "pp", "parent2": "pp", "target": "Pp", "n": "90"}
    assert error_code(lambda: compute_key(item, values)) == "CONDITION_IMPOSSIBLE"


def test_expected_count_can_be_non_integer() -> None:
    item = conditional_count_item()
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp", "n": "100"}
    assert error_code(lambda: compute_key(item, values)) == "NON_INTEGER_EXPECTED_COUNT"


def test_genotype_ratio_is_reduced_and_ordered() -> None:
    item = MonohybridTemplateSpec.model_validate(ratio_template())
    values = {"parent1": "Pp", "parent2": "Pp"}
    assert compute_key(item, values) == (("PP", 1), ("Pp", 2), ("pp", 1))
    assert format_value(compute_key(item, values), item) == "1 PP : 2 Pp : 1 pp"


def test_phenotype_ratio_uses_phenotype_words() -> None:
    item = phenotype_ratio_item()
    values = {"parent1": "Pp", "parent2": "Pp"}
    key = compute_key(item, values)
    assert key == (("purple", 3), ("white", 1))
    assert format_value(key, item) == "3 purple : 1 white"


@pytest.mark.parametrize(
    ("parent1", "parent2"), [("PP", "PP"), ("PP", "pp"), ("pp", "pp")]
)
def test_degenerate_genotype_ratios_are_rejected(parent1: str, parent2: str) -> None:
    item = MonohybridTemplateSpec.model_validate(ratio_template())
    values = {"parent1": parent1, "parent2": parent2}
    assert error_code(lambda: compute_key(item, values)) == "DEGENERATE_RATIO"


def test_degenerate_phenotype_ratio_is_rejected() -> None:
    item = phenotype_ratio_item()
    values = {"parent1": "PP", "parent2": "Pp"}
    assert error_code(lambda: compute_key(item, values)) == "DEGENERATE_RATIO"


def test_phenotype_distribution_is_labelled_with_gene_words() -> None:
    item = simple_probability_item()
    distribution = phenotype_distribution("Pp", "Pp", item.gene)
    assert distribution == {
        "purple": Fraction(3, 4),
        "white": Fraction(1, 4),
    }


def test_parse_answer_probability_equivalences() -> None:
    item = simple_probability_item()
    assert parse_answer("2/4", item) == parse_answer("1/2", item) == Fraction(1, 2)
    assert parse_answer(" 0 ", item) == Fraction(0)
    assert parse_answer("1", item) == Fraction(1)


@pytest.mark.parametrize("text", ["75%", "0.5", "3:1", "pP", "2", "1/0", "-1/2"])
def test_parse_answer_rejects_non_fraction_probabilities(text: str) -> None:
    item = simple_probability_item()
    assert error_code(lambda: parse_answer(text, item)) == "MALFORMED_ANSWER"


def test_parse_answer_ratio_equivalences() -> None:
    item = phenotype_ratio_item()
    assert parse_answer("2 purple : 6 white", item) == parse_answer(
        "1 purple : 3 white", item
    )
    assert parse_answer("3 white : 1 purple", item) == (("purple", 1), ("white", 3))


@pytest.mark.parametrize(
    "text",
    [
        "3:1",
        "1 purple",
        "1 purple : 1 purple",
        "1 blue : 1 white",
        "1 purple : 1 white : 1 red",
    ],
)
def test_parse_answer_rejects_unlabelled_or_unknown_ratios(text: str) -> None:
    item = phenotype_ratio_item()
    assert error_code(lambda: parse_answer(text, item)) == "MALFORMED_ANSWER"


def test_parse_answer_rejects_an_all_zero_ratio() -> None:
    item = phenotype_ratio_item()
    assert (
        error_code(lambda: parse_answer("0 purple : 0 white", item))
        == "MALFORMED_ANSWER"
    )


def test_check_variant_reports_evidence_and_distractors() -> None:
    item = conditional_count_item()
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp", "n": "90"}
    variant = check_variant(item, values)
    assert variant.parents == {"parent1": "Pp", "parent2": "Pp"}
    assert variant.gametes["parent1"] == {"P": "1/2", "p": "1/2"}
    assert variant.punnett == [["PP", "Pp"], ["Pp", "pp"]]
    assert variant.genotype_distribution == {
        "PP": "1/4",
        "Pp": "1/2",
        "pp": "1/4",
    }
    assert variant.phenotype_distribution == {"purple": "3/4", "white": "1/4"}
    assert variant.key == "60"
    assert variant.distractor_values == ["45", "30", "90"]


def test_conditional_template_is_the_worked_example() -> None:
    item = MonohybridTemplateSpec.model_validate(conditional_count_template())
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp", "n": "30"}
    assert compute_key(item, values) == 20
