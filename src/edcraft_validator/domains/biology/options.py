"""Distractor rules for monohybrid biology questions.

Each rule recomputes the key under a changed model of the problem. Applicability
is structural: it depends on the template shape, not on one combination's values.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Literal

from edcraft_validator.domains.biology.biology_schemas import (
    DistractorSpec,
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.biology.cross import (
    BiologyCheckError,
    Finding,
    Value,
    _given_event,
    _integer_counts,
    _offspring_count,
    _probability,
    _reduce_ratio,
    _target_event,
    compute_key,
    format_value,
    genotype_distribution,
    parse_answer,
    parse_genotype,
    phenotype_distribution,
    phenotype_of,
)

Quantity = Literal["probability", "expected_count", "ratio"]


def is_applicable(rule: str, item: MonohybridTemplateSpec) -> bool:
    """Whether a rule can produce a meaningful distractor for this template."""
    question = item.question
    given_set = question.given is not None
    target_kind = question.target.kind if question.target is not None else None

    if rule in ("unconditioned", "reverse_condition"):
        return given_set
    if rule in ("forget_heterozygote", "swap_dominance"):
        return target_kind == "phenotype" or given_set
    if rule == "phenotype_for_genotype":
        return target_kind == "genotype"
    if rule in ("uniform_genotype_classes", "complement"):
        return question.quantity in ("probability", "expected_count")
    if rule == "genotype_ratio_for_phenotype":
        return question.quantity == "ratio" and question.ratio_kind == "phenotype"
    if rule == "phenotype_ratio_for_genotype":
        return question.quantity == "ratio" and question.ratio_kind == "genotype"
    return rule == "fixed_value"


def check_applicability(item: MonohybridTemplateSpec) -> list[Finding]:
    """Report missing options and every structurally inapplicable rule."""
    findings: list[Finding] = []
    if not item.distractors:
        findings.append(Finding("NO_OPTIONS", "the template declares no distractors"))
        return findings
    for index, distractor in enumerate(item.distractors):
        if not is_applicable(distractor.rule, item):
            findings.append(
                Finding(
                    "INAPPLICABLE_DISTRACTOR_RULE",
                    f"distractor {index} rule {distractor.rule!r} does not apply "
                    f"to a {item.question.quantity} question",
                )
            )
    return findings


def _uniform_distribution(
    distribution: dict[str, Fraction],
) -> dict[str, Fraction]:
    present = [genotype for genotype, value in distribution.items() if value > 0]
    share = Fraction(1, len(present))
    return {
        genotype: share if genotype in present else Fraction(0)
        for genotype in distribution
    }


def _remapped_key(
    item: MonohybridTemplateSpec,
    values: dict[str, str],
    model: Literal["forget_heterozygote", "swap_dominance"],
) -> Value:
    parent1 = parse_genotype(values[item.cross.parent1], item.gene.symbol)
    parent2 = parse_genotype(values[item.cross.parent2], item.gene.symbol)
    distribution = genotype_distribution(parent1, parent2)
    target_event = _target_event(item, values, distribution, model)
    given_event = _given_event(item, distribution, model)
    probability = _probability(
        distribution,
        target_event,
        given_event,
        zero_condition_code="DISTRACTOR_UNDEFINED",
    )
    if item.question.quantity == "probability":
        return probability
    return _count(item, values, probability)


def _count(
    item: MonohybridTemplateSpec, values: dict[str, str], probability: Fraction
) -> Fraction:
    count = probability * _offspring_count(item, values)
    if count.denominator != 1:
        raise BiologyCheckError(
            "DISTRACTOR_NOT_INTEGER",
            f"the distractor count {count} is not a whole number",
        )
    return count


def _unconditioned(item: MonohybridTemplateSpec, values: dict[str, str]) -> Value:
    parent1 = parse_genotype(values[item.cross.parent1], item.gene.symbol)
    parent2 = parse_genotype(values[item.cross.parent2], item.gene.symbol)
    distribution = genotype_distribution(parent1, parent2)
    target_event = _target_event(item, values, distribution, "complete")
    probability = _probability(
        distribution,
        target_event,
        None,
        zero_condition_code="DISTRACTOR_UNDEFINED",
    )
    if item.question.quantity == "probability":
        return probability
    return _count(item, values, probability)


def _reverse_condition(item: MonohybridTemplateSpec, values: dict[str, str]) -> Value:
    parent1 = parse_genotype(values[item.cross.parent1], item.gene.symbol)
    parent2 = parse_genotype(values[item.cross.parent2], item.gene.symbol)
    distribution = genotype_distribution(parent1, parent2)
    target_event = _target_event(item, values, distribution, "complete")
    given_event = _given_event(item, distribution, "complete")
    assert given_event is not None
    target_probability = sum((distribution[g] for g in target_event), Fraction(0))
    if target_probability == 0:
        raise BiologyCheckError(
            "DISTRACTOR_UNDEFINED",
            "the target event has probability zero, so the reverse "
            "condition is undefined",
        )
    joint = sum((distribution[g] for g in target_event & given_event), Fraction(0))
    probability = joint / target_probability
    if item.question.quantity == "probability":
        return probability
    return _count(item, values, probability)


def _phenotype_for_genotype(
    item: MonohybridTemplateSpec, values: dict[str, str]
) -> Value:
    target = item.question.target
    assert target is not None
    token = parse_genotype(values[target.param], item.gene.symbol)
    parent1 = parse_genotype(values[item.cross.parent1], item.gene.symbol)
    parent2 = parse_genotype(values[item.cross.parent2], item.gene.symbol)
    distribution = genotype_distribution(parent1, parent2)
    phenotype = phenotype_of(token)
    event = {
        genotype for genotype in distribution if phenotype_of(genotype) == phenotype
    }
    given_event = _given_event(item, distribution, "complete")
    probability = _probability(
        distribution,
        event,
        given_event,
        zero_condition_code="DISTRACTOR_UNDEFINED",
    )
    if item.question.quantity == "probability":
        return probability
    return _count(item, values, probability)


def _uniform_genotype_classes(
    item: MonohybridTemplateSpec, values: dict[str, str]
) -> Value:
    parent1 = parse_genotype(values[item.cross.parent1], item.gene.symbol)
    parent2 = parse_genotype(values[item.cross.parent2], item.gene.symbol)
    distribution = _uniform_distribution(genotype_distribution(parent1, parent2))
    target_event = _target_event(item, values, distribution, "complete")
    given_event = _given_event(item, distribution, "complete")
    probability = _probability(
        distribution,
        target_event,
        given_event,
        zero_condition_code="DISTRACTOR_UNDEFINED",
    )
    if item.question.quantity == "probability":
        return probability
    return _count(item, values, probability)


def _complement(item: MonohybridTemplateSpec, values: dict[str, str]) -> Value:
    key = compute_key(item, values)
    if not isinstance(key, Fraction):
        raise BiologyCheckError(
            "INAPPLICABLE_DISTRACTOR_RULE", "complement needs a numeric key"
        )
    if item.question.quantity == "probability":
        return Fraction(1) - key
    return Fraction(_offspring_count(item, values)) - key


def _ratio_for_other_kind(
    item: MonohybridTemplateSpec, values: dict[str, str]
) -> Value:
    parent1 = parse_genotype(values[item.cross.parent1], item.gene.symbol)
    parent2 = parse_genotype(values[item.cross.parent2], item.gene.symbol)
    if item.question.ratio_kind == "phenotype":
        distribution = genotype_distribution(parent1, parent2)
    else:
        distribution = phenotype_distribution(parent1, parent2, item.gene)
    return _reduce_ratio(list(_integer_counts(distribution).items()))


def distractor_value(
    item: MonohybridTemplateSpec,
    values: dict[str, str],
    distractor: DistractorSpec,
) -> Value:
    """Compute one rule's value for one combination."""
    if not is_applicable(distractor.rule, item):
        raise BiologyCheckError(
            "INAPPLICABLE_DISTRACTOR_RULE",
            f"rule {distractor.rule!r} does not apply to a "
            f"{item.question.quantity} question",
        )

    rule = distractor.rule
    if rule == "unconditioned":
        return _unconditioned(item, values)
    if rule == "reverse_condition":
        return _reverse_condition(item, values)
    if rule in ("forget_heterozygote", "swap_dominance"):
        return _remapped_key(item, values, rule)
    if rule == "phenotype_for_genotype":
        return _phenotype_for_genotype(item, values)
    if rule == "uniform_genotype_classes":
        return _uniform_genotype_classes(item, values)
    if rule == "complement":
        return _complement(item, values)
    if rule in ("genotype_ratio_for_phenotype", "phenotype_ratio_for_genotype"):
        return _ratio_for_other_kind(item, values)
    return parse_answer(distractor.value or "", item)


def validate_option_value(value: Value, quantity: Quantity) -> None:
    """Reject a probability outside [0, 1] or a count that is not a count."""
    if quantity == "probability":
        if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
            raise BiologyCheckError(
                "DISTRACTOR_OUT_OF_RANGE",
                f"probability distractor {value!r} is not in [0, 1]",
            )
        if not Fraction(0) <= Fraction(value) <= Fraction(1):
            raise BiologyCheckError(
                "DISTRACTOR_OUT_OF_RANGE",
                f"probability distractor {value!r} is not in [0, 1]",
            )
    elif quantity == "expected_count":
        if isinstance(value, bool) or not isinstance(value, (int, Fraction)):
            raise BiologyCheckError(
                "DISTRACTOR_NOT_INTEGER",
                f"count distractor {value!r} is not an integer",
            )
        count = Fraction(value)
        if count.denominator != 1:
            raise BiologyCheckError(
                "DISTRACTOR_NOT_INTEGER",
                f"count distractor {value!r} is not an integer",
            )
        if count < 0:
            raise BiologyCheckError(
                "DISTRACTOR_OUT_OF_RANGE",
                f"count distractor {value} is negative",
            )


def distractor_values(
    item: MonohybridTemplateSpec, values: dict[str, str]
) -> list[Value]:
    """Every distractor's exact value, without distinctness validation."""
    return [
        distractor_value(item, values, distractor) for distractor in item.distractors
    ]


def check_options(item: MonohybridTemplateSpec, values: dict[str, str]) -> list[Value]:
    """Validate every distractor for one combination and return their values."""
    findings = check_applicability(item)
    if findings:
        raise BiologyCheckError(findings[0].code, findings[0].message)

    key = compute_key(item, values)
    computed: list[Value] = []
    for index, distractor in enumerate(item.distractors):
        value = distractor_value(item, values, distractor)
        validate_option_value(value, item.question.quantity)
        if value == key:
            raise BiologyCheckError(
                "DISTRACTOR_EQUALS_KEY",
                f"distractor {index} rule {distractor.rule!r} reproduces the key "
                f"({format_value(value, item)})",
            )
        computed.append(value)

    for left in range(len(computed)):
        for right in range(left + 1, len(computed)):
            if computed[left] == computed[right]:
                raise BiologyCheckError(
                    "DISTRACTORS_NOT_DISTINCT",
                    f"distractors {left} and {right} both equal "
                    f"{format_value(computed[left], item)}",
                )
    return computed
