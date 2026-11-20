"""Build the frozen biology difficulty reference set.

The script constructs each monohybrid template in code, runs the production
cross, option and text-fidelity checks, renders the seed-0 instance with the
production generator and writes the dataset plus a human review sheet. It never
overwrites owner ratings that are already filled in.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateCandidate,
    BiologyValidationSummary,
    MonohybridTemplateSpec,
    ValidatedBiologyTemplate,
)
from edcraft_validator.domains.biology.biology_types import BIOLOGY_CROSS_TOOL
from edcraft_validator.domains.biology.checking import (
    check_template as check_biology_template,
)
from edcraft_validator.domains.biology.fidelity import (
    BiologyFidelitySubject,
    biology_fidelity_plugin,
    identity_reconstruction,
    representative_variants,
)
from edcraft_validator.domains.biology.question_generator import (
    generate_biology_question,
    render_text,
)
from edcraft_validator.validation.property_summary import property_details
from edcraft_validator.validation.validation_contracts import ValidationEvidence

ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "reference_sets" / "biology_templates"
DATASET_PATH = DATASET_DIR / "dataset.json"
REVIEW_PATH = DATASET_DIR / "review-sheet.md"
SECOND_RATER_PATH = DATASET_DIR / "astra-ratings.json"
RUBRIC_VERSION = "bio-mono-v0.1"
ASSESSMENT_CONDITIONS = (
    "Assessment conditions: paper-no-calculator-v0.1. Untimed paper "
    "practice without calculator or AI assistant, for a learner who knows "
    "Mendelian segregation, complete dominance and how to draw a Punnett "
    "square. Difficulty is assessed on the typical concrete expansion of the "
    "declared parameter family under these conditions."
)

DIMENSION_NAMES = (
    "cross_complexity",
    "mapping_steps",
    "conceptual_demand",
    "answer_discrimination",
)

INTRO = (
    "In {organism}, {dominant_phenotype} {trait} is completely dominant over "
    "{recessive_phenotype}."
)
CROSS = " One {parent1} individual is crossed with one {parent2} individual."
SELF_CROSS = " One {parent} individual is self-crossed."
GENOTYPE_PROBABILITY = (
    " What is the probability that an offspring has genotype {target}?"
)
PHENOTYPE_PROBABILITY = (
    " What is the probability that an offspring shows {target} {trait}?"
)
CONDITIONAL_PROBABILITY = (
    " Of the offspring that show {given_phenotype} {trait}, what is the "
    "probability that an offspring has genotype {target}?"
)
GENOTYPE_COUNT = " Of {n} offspring, how many are expected to have genotype {target}?"
PHENOTYPE_COUNT = " Of {n} offspring, how many are expected to show {target} {trait}?"
CONDITIONAL_COUNT = (
    " Of {n} offspring that show {given_phenotype} {trait}, how many are "
    "expected to have genotype {target}?"
)
GENOTYPE_RATIO = " What is the expected genotype ratio of the offspring?"
PHENOTYPE_RATIO = " What is the expected phenotype ratio of the offspring?"


def parameter(name: str, kind: str, values: list[str]) -> dict[str, Any]:
    return {"name": name, "kind": kind, "values": values}


def distractor(
    rule: str,
    misconception: str,
    reason: str,
    value: str | None = None,
) -> dict[str, Any]:
    return {
        "rule": rule,
        "misconception": misconception,
        "reason": reason,
        "value": value,
    }


def claimed(parameters: dict[str, str], answer: str) -> dict[str, Any]:
    return {"parameters": parameters, "answer": answer}


def dims(
    cross_complexity: str,
    mapping_steps: str,
    conceptual_demand: str,
    answer_discrimination: str,
) -> dict[str, str]:
    return {
        "cross_complexity": cross_complexity,
        "mapping_steps": mapping_steps,
        "conceptual_demand": conceptual_demand,
        "answer_discrimination": answer_discrimination,
    }


def template(
    *,
    topic: str,
    organism: str,
    trait: str,
    symbol: str,
    dominant: str,
    recessive: str,
    parameters: list[dict[str, Any]],
    parent1: str,
    parent2: str,
    question: dict[str, Any],
    text: str,
    examples: list[dict[str, Any]],
    distractors: list[dict[str, Any]],
) -> MonohybridTemplateSpec:
    return MonohybridTemplateSpec.model_validate(
        {
            "schema_version": "bio-mono/0.1",
            "topic": topic,
            "organism": organism,
            "trait": trait,
            "gene": {
                "symbol": symbol,
                "dominant_phenotype": dominant,
                "recessive_phenotype": recessive,
            },
            "assumptions": {
                "inheritance": "autosomal",
                "dominance": "complete",
                "segregation": "mendelian",
                "allele_count": 2,
            },
            "parameters": parameters,
            "cross": {"parent1": parent1, "parent2": parent2},
            "question": question,
            "text": {"template": text},
            "answer_recipe": {"rule": "exact", "claimed_examples": examples},
            "distractors": distractors,
        }
    )


@dataclass(frozen=True)
class Item:
    family: str
    number: int
    split: str
    level: str
    template: MonohybridTemplateSpec
    dimensions: dict[str, str] = field(default_factory=dict)
    reason: str = ""

    @property
    def question_id(self) -> str:
        return f"{self.family}-{self.number:02d}"


def question(
    *,
    quantity: str,
    target_kind: str | None = None,
    target_param: str | None = None,
    given: str | None = None,
    count_param: str | None = None,
    ratio_kind: str | None = None,
) -> dict[str, Any]:
    payload: dict[str, Any] = {"quantity": quantity}
    if target_kind is not None and target_param is not None:
        payload["target"] = {"kind": target_kind, "param": target_param}
    if given is not None:
        payload["given"] = {"phenotype": given}
    if count_param is not None:
        payload["offspring_count"] = count_param
    if ratio_kind is not None:
        payload["ratio_kind"] = ratio_kind
    return payload


def genotype_probability_items() -> list[Item]:
    family = "genotype-probability"
    split = "development"
    topic = "genetics.monohybrid.genotype_probability"

    first = template(
        topic=topic,
        organism="a hypothetical flowering plant called the glimmerwort",
        trait="petal colour",
        symbol="P",
        dominant="purple",
        recessive="white",
        parameters=[
            parameter("parent1", "genotype", ["PP"]),
            parameter("parent2", "genotype", ["PP", "pp"]),
            parameter("target", "genotype", ["PP", "Pp"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="genotype", target_param="target"
        ),
        text=INTRO + CROSS + GENOTYPE_PROBABILITY,
        examples=[claimed({"parent1": "PP", "parent2": "pp", "target": "Pp"}, "1")],
        distractors=[
            distractor(
                "complement",
                "reads the complement of the requested class",
                "Reports the chance of the other genotype class.",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses one quarter from a cross of two heterozygotes.",
                "1/4",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses one half from a cross of a heterozygote with a recessive.",
                "1/2",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical beetle called the dusk-shell",
        trait="wing colour",
        symbol="W",
        dominant="copper",
        recessive="slate",
        parameters=[
            parameter("parent1", "genotype", ["WW"]),
            parameter("parent2", "genotype", ["Ww"]),
            parameter("target", "genotype", ["WW", "Ww"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="genotype", target_param="target"
        ),
        text=INTRO + CROSS + GENOTYPE_PROBABILITY,
        examples=[claimed({"parent1": "WW", "parent2": "Ww", "target": "WW"}, "1/2")],
        distractors=[
            distractor(
                "phenotype_for_genotype",
                "reports the phenotype probability",
                "Uses every offspring with the dominant wing colour.",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses one quarter from a cross of two heterozygotes.",
                "1/4",
            ),
            distractor(
                "fixed_value",
                "reports the dominant share",
                "Uses three quarters for a dominant class.",
                "3/4",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical fern called the mistfern",
        trait="frond shape",
        symbol="F",
        dominant="curled",
        recessive="straight",
        parameters=[
            parameter("parent1", "genotype", ["Ff"]),
            parameter("parent2", "genotype", ["Ff"]),
            parameter("target", "genotype", ["FF", "Ff"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="genotype", target_param="target"
        ),
        text=INTRO + CROSS + GENOTYPE_PROBABILITY,
        examples=[claimed({"parent1": "Ff", "parent2": "Ff", "target": "Ff"}, "1/2")],
        distractors=[
            distractor(
                "phenotype_for_genotype",
                "reports the phenotype probability",
                "Uses the dominant frond shape instead of the genotype.",
            ),
            distractor(
                "uniform_genotype_classes",
                "treats the genotype classes as equally likely",
                "Gives each of the three classes one third.",
            ),
            distractor(
                "fixed_value",
                "assumes the requested genotype is certain",
                "Uses one for the requested class.",
                "1",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross. One parent "
                "is recessive homozygous and the other is dominant homozygous, so "
                "the cross has one outcome class and the probability is read "
                "directly. Every option fails a simple outcome check."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="easy",
            template=second,
            dimensions=dims("low", "low", "low", "moderate"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross. One parent "
                "is dominant homozygous, so half the offspring carry the requested "
                "genotype. The phenotype option is removed by the dominance rule "
                "and the other options by the square."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="medium",
            template=third,
            dimensions=dims("high", "low", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability, because both "
                "parents are heterozygous. The learner reads one genotype cell from "
                "an unequal square and must separate the requested class from the "
                "dominant phenotype. The uniform option is removed by the square "
                "proportions."
            ),
        ),
    ]


def phenotype_probability_items() -> list[Item]:
    family = "phenotype-probability"
    split = "development"
    topic = "genetics.monohybrid.phenotype_probability"

    first = template(
        topic=topic,
        organism="a hypothetical grass called the quillgrass",
        trait="seed coat",
        symbol="S",
        dominant="smooth",
        recessive="wrinkled",
        parameters=[
            parameter("parent1", "genotype", ["SS"]),
            parameter("parent2", "genotype", ["ss"]),
            parameter("target", "phenotype", ["dominant"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="phenotype", target_param="target"
        ),
        text=INTRO + CROSS + PHENOTYPE_PROBABILITY,
        examples=[
            claimed({"parent1": "SS", "parent2": "ss", "target": "dominant"}, "1")
        ],
        distractors=[
            distractor(
                "complement",
                "reads the complement of the requested phenotype",
                "Reports the chance of the other seed coat.",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses one half from a cross of a heterozygote with a recessive.",
                "1/2",
            ),
            distractor(
                "fixed_value",
                "reports the dominant share",
                "Uses three quarters for a dominant class.",
                "3/4",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical fly called the amberwing",
        trait="eye colour",
        symbol="E",
        dominant="crimson",
        recessive="pale",
        parameters=[
            parameter("parent1", "genotype", ["Ee"]),
            parameter("parent2", "genotype", ["Ee"]),
            parameter("target", "phenotype", ["dominant", "recessive"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="phenotype", target_param="target"
        ),
        text=INTRO + CROSS + PHENOTYPE_PROBABILITY,
        examples=[
            claimed({"parent1": "Ee", "parent2": "Ee", "target": "dominant"}, "3/4")
        ],
        distractors=[
            distractor(
                "forget_heterozygote",
                "treats heterozygotes as recessive",
                "Counts only the dominant homozygote.",
            ),
            distractor(
                "uniform_genotype_classes",
                "treats the genotype classes as equally likely",
                "Gives the phenotype classes one third.",
            ),
            distractor(
                "fixed_value",
                "recalls the test cross result",
                "Uses one half from a cross with a recessive.",
                "1/2",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical moth called the thornback",
        trait="wing pattern",
        symbol="T",
        dominant="banded",
        recessive="plain",
        parameters=[
            parameter("parent1", "genotype", ["Tt"]),
            parameter("parent2", "genotype", ["tt"]),
            parameter("target", "phenotype", ["dominant", "recessive"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="phenotype", target_param="target"
        ),
        text=INTRO + CROSS + PHENOTYPE_PROBABILITY,
        examples=[
            claimed({"parent1": "Tt", "parent2": "tt", "target": "dominant"}, "1/2")
        ],
        distractors=[
            distractor(
                "forget_heterozygote",
                "treats heterozygotes as recessive",
                "Maps the two offspring classes differently.",
            ),
            distractor(
                "swap_dominance",
                "treats the recessive allele as dominant",
                "Reverses the phenotype mapping.",
            ),
            distractor(
                "fixed_value",
                "reports the dominant share of a heterozygous cross",
                "Uses three quarters for a dominant class.",
                "3/4",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross. Both parents "
                "are homozygous, so every offspring has the dominant seed coat. The "
                "answer follows from the single outcome class and the options fail "
                "a basic check."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="medium",
            template=second,
            dimensions=dims("high", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability. Two "
                "heterozygous parents give an unequal square and the learner must "
                "group the heterozygote with the dominant homozygote. The "
                "heterozygote option is removed only by the dominance rule."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="medium",
            template=third,
            dimensions=dims("moderate", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability, reduced to one "
                "heterozygous parent and one recessive homozygote. The learner maps "
                "both square classes to phenotypes. The reversed-dominance option "
                "is removed by the stated dominance relation."
            ),
        ),
    ]


def test_cross_probability_items() -> list[Item]:
    family = "test-cross-probability"
    split = "development"
    topic = "genetics.monohybrid.test_cross_probability"

    first = template(
        topic=topic,
        organism="a hypothetical snail called the marshbell",
        trait="shell colour",
        symbol="M",
        dominant="olive",
        recessive="sand",
        parameters=[
            parameter("parent1", "genotype", ["Mm"]),
            parameter("parent2", "genotype", ["mm"]),
            parameter("target", "genotype", ["mm"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="genotype", target_param="target"
        ),
        text=INTRO + CROSS + GENOTYPE_PROBABILITY,
        examples=[claimed({"parent1": "Mm", "parent2": "mm", "target": "mm"}, "1/2")],
        distractors=[
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses one quarter from a cross of two heterozygotes.",
                "1/4",
            ),
            distractor(
                "fixed_value",
                "reports the dominant share",
                "Uses three quarters for a dominant class.",
                "3/4",
            ),
            distractor(
                "fixed_value",
                "ignores segregation",
                "Treats the requested genotype as certain.",
                "1",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical lizard called the sunshade",
        trait="scale colour",
        symbol="L",
        dominant="gold",
        recessive="dull",
        parameters=[
            parameter("parent1", "genotype", ["Ll"]),
            parameter("parent2", "genotype", ["ll"]),
            parameter("target", "phenotype", ["dominant"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="phenotype", target_param="target"
        ),
        text=INTRO + CROSS + PHENOTYPE_PROBABILITY,
        examples=[
            claimed({"parent1": "Ll", "parent2": "ll", "target": "dominant"}, "1/2")
        ],
        distractors=[
            distractor(
                "forget_heterozygote",
                "treats heterozygotes as recessive",
                "Leaves the dominant class empty.",
            ),
            distractor(
                "swap_dominance",
                "treats the recessive allele as dominant",
                "Makes the dominant class certain.",
            ),
            distractor(
                "fixed_value",
                "reports the dominant share of a heterozygous cross",
                "Uses three quarters for a dominant class.",
                "3/4",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical moss called the embercap",
        trait="cap shape",
        symbol="C",
        dominant="rounded",
        recessive="pointed",
        parameters=[
            parameter("parent1", "genotype", ["Cc"]),
            parameter("parent2", "genotype", ["cc"]),
            parameter("target", "phenotype", ["recessive"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability", target_kind="phenotype", target_param="target"
        ),
        text=INTRO + CROSS + PHENOTYPE_PROBABILITY,
        examples=[
            claimed({"parent1": "Cc", "parent2": "cc", "target": "recessive"}, "1/2")
        ],
        distractors=[
            distractor(
                "forget_heterozygote",
                "treats heterozygotes as recessive",
                "Makes the recessive class certain.",
            ),
            distractor(
                "swap_dominance",
                "treats the recessive allele as dominant",
                "Leaves the recessive class empty.",
            ),
            distractor(
                "fixed_value",
                "reports the recessive share of a heterozygous cross",
                "Uses one quarter for a recessive class.",
                "1/4",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("moderate", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross. One parent "
                "is recessive homozygous and one is heterozygous, so half the square "
                "carries the requested genotype. The options fall to a direct square "
                "check."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="medium",
            template=second,
            dimensions=dims("moderate", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability. The cross is a "
                "test cross and the learner maps the two square classes to the two "
                "phenotypes. The phenotype model options separate only after that "
                "mapping is applied."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="medium",
            template=third,
            dimensions=dims("moderate", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability, asking for the "
                "recessive class of a test cross. The learner must map both square "
                "classes and keep the recessive allele model straight. The swapped "
                "dominance option is the specific distractor."
            ),
        ),
    ]


def self_cross_probability_items() -> list[Item]:
    family = "self-cross-probability"
    split = "held_out"
    topic = "genetics.monohybrid.self_cross_probability"

    first = template(
        topic=topic,
        organism="a hypothetical reed called the nightreed",
        trait="stem colour",
        symbol="R",
        dominant="red",
        recessive="buff",
        parameters=[
            parameter("parent", "genotype", ["RR"]),
            parameter("target", "genotype", ["RR"]),
        ],
        parent1="parent",
        parent2="parent",
        question=question(
            quantity="probability", target_kind="genotype", target_param="target"
        ),
        text=INTRO + SELF_CROSS + GENOTYPE_PROBABILITY,
        examples=[claimed({"parent": "RR", "target": "RR"}, "1")],
        distractors=[
            distractor(
                "complement",
                "reads the complement of the requested class",
                "Reports the chance of any other genotype.",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses one half from a cross of two heterozygotes.",
                "1/2",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses one quarter from a cross of two heterozygotes.",
                "1/4",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical newt called the reedswimmer",
        trait="belly colour",
        symbol="B",
        dominant="russet",
        recessive="cream",
        parameters=[
            parameter("parent", "genotype", ["Bb"]),
            parameter("target", "genotype", ["BB"]),
        ],
        parent1="parent",
        parent2="parent",
        question=question(
            quantity="probability",
            target_kind="genotype",
            target_param="target",
            given="dominant",
        ),
        text=INTRO + SELF_CROSS + CONDITIONAL_PROBABILITY,
        examples=[claimed({"parent": "Bb", "target": "BB"}, "1/3")],
        distractors=[
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "reverse_condition",
                "reverses the condition",
                "Conditions the phenotype on the genotype instead.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the rest of the conditioned sample space.",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical cricket called the duskbell",
        trait="leg colour",
        symbol="D",
        dominant="ochre",
        recessive="ash",
        parameters=[
            parameter("parent", "genotype", ["Dd"]),
            parameter("target", "genotype", ["Dd"]),
        ],
        parent1="parent",
        parent2="parent",
        question=question(
            quantity="probability",
            target_kind="genotype",
            target_param="target",
            given="dominant",
        ),
        text=INTRO + SELF_CROSS + CONDITIONAL_PROBABILITY,
        examples=[claimed({"parent": "Dd", "target": "Dd"}, "2/3")],
        distractors=[
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "reverse_condition",
                "reverses the condition",
                "Conditions the phenotype on the genotype instead.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the rest of the conditioned sample space.",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross. The parent "
                "is dominant homozygous, so every offspring has the requested "
                "genotype. The options fall to a direct outcome check."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="hard",
            template=second,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "Nearest anchor is the hard conditional genotype. A heterozygous "
                "self-cross is restricted to the dominant offspring and the learner "
                "must take one part of the three dominant outcomes. The options "
                "encode the unconditioned share and the reversed condition."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="hard",
            template=third,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "Nearest anchor is the hard conditional genotype, asking for the "
                "heterozygote within the dominant offspring of a self-cross. The "
                "learner restricts the square, then reads the larger of the two "
                "dominant genotypes. The options encode competing condition errors."
            ),
        ),
    ]


def expected_genotype_count_items() -> list[Item]:
    family = "expected-genotype-count"
    split = "development"
    topic = "genetics.monohybrid.expected_genotype_count"

    first = template(
        topic=topic,
        organism="a hypothetical beetle called the copperback",
        trait="wing colour",
        symbol="K",
        dominant="rust",
        recessive="grey",
        parameters=[
            parameter("parent1", "genotype", ["KK"]),
            parameter("parent2", "genotype", ["kk"]),
            parameter("target", "genotype", ["Kk"]),
            parameter("n", "count", ["8"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="genotype",
            target_param="target",
            count_param="n",
        ),
        text=INTRO + CROSS + GENOTYPE_COUNT,
        examples=[
            claimed({"parent1": "KK", "parent2": "kk", "target": "Kk", "n": "8"}, "8")
        ],
        distractors=[
            distractor(
                "complement",
                "reads the complement of the requested class",
                "Reports the rest of the offspring.",
            ),
            distractor(
                "fixed_value",
                "halves the requested class",
                "Uses half of the offspring.",
                "4",
            ),
            distractor(
                "fixed_value",
                "quarters the requested class",
                "Uses one quarter of the offspring.",
                "2",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical fly called the glasswing",
        trait="wing pattern",
        symbol="G",
        dominant="striped",
        recessive="plain",
        parameters=[
            parameter("parent1", "genotype", ["Gg"]),
            parameter("parent2", "genotype", ["gg"]),
            parameter("target", "genotype", ["Gg"]),
            parameter("n", "count", ["8"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="genotype",
            target_param="target",
            count_param="n",
        ),
        text=INTRO + CROSS + GENOTYPE_COUNT,
        examples=[
            claimed({"parent1": "Gg", "parent2": "gg", "target": "Gg", "n": "8"}, "4")
        ],
        distractors=[
            distractor(
                "fixed_value",
                "reports the phenotype count",
                "Uses every offspring with the dominant wing pattern.",
                "8",
            ),
            distractor(
                "fixed_value",
                "quarters the requested class",
                "Uses one quarter of the offspring.",
                "2",
            ),
            distractor(
                "fixed_value",
                "reports the dominant share",
                "Uses three quarters of the offspring.",
                "6",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical snail called the rainbell",
        trait="shell colour",
        symbol="Q",
        dominant="violet",
        recessive="cream",
        parameters=[
            parameter("parent1", "genotype", ["Qq"]),
            parameter("parent2", "genotype", ["Qq"]),
            parameter("target", "genotype", ["QQ", "Qq"]),
            parameter("n", "count", ["12", "24"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="genotype",
            target_param="target",
            count_param="n",
        ),
        text=INTRO + CROSS + GENOTYPE_COUNT,
        examples=[
            claimed({"parent1": "Qq", "parent2": "Qq", "target": "QQ", "n": "12"}, "3")
        ],
        distractors=[
            distractor(
                "phenotype_for_genotype",
                "reports the phenotype count",
                "Uses the dominant phenotype count instead of the genotype.",
            ),
            distractor(
                "uniform_genotype_classes",
                "treats the genotype classes as equally likely",
                "Gives each of the three classes one third.",
            ),
            distractor(
                "fixed_value",
                "does not scale the ratio to the offspring",
                "Uses a fixed small count instead of the scaled share.",
                "2",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross, scaled to a "
                "count. Every offspring has the requested genotype, so the answer is "
                "the declared offspring count. The options fall to a basic count "
                "check."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="medium",
            template=second,
            dimensions=dims("moderate", "moderate", "low", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability, scaled to a "
                "count. Half the square carries the requested genotype and the "
                "learner must multiply that share by the offspring count. The "
                "phenotype count is removed by the genotype mapping."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="medium",
            template=third,
            dimensions=dims("high", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability with two linked "
                "steps. The learner reads an unequal genotype share, scales it to the "
                "declared count and keeps the requested class apart from the dominant "
                "phenotype. The uniform option is removed by the square."
            ),
        ),
    ]


def expected_phenotype_count_items() -> list[Item]:
    family = "expected-phenotype-count"
    split = "development"
    topic = "genetics.monohybrid.expected_phenotype_count"

    first = template(
        topic=topic,
        organism="a hypothetical skink called the dunrock",
        trait="scale colour",
        symbol="H",
        dominant="sand",
        recessive="charcoal",
        parameters=[
            parameter("parent1", "genotype", ["HH"]),
            parameter("parent2", "genotype", ["hh"]),
            parameter("target", "phenotype", ["dominant"]),
            parameter("n", "count", ["12"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="phenotype",
            target_param="target",
            count_param="n",
        ),
        text=INTRO + CROSS + PHENOTYPE_COUNT,
        examples=[
            claimed(
                {"parent1": "HH", "parent2": "hh", "target": "dominant", "n": "12"},
                "12",
            )
        ],
        distractors=[
            distractor(
                "complement",
                "reads the complement of the requested phenotype",
                "Reports the rest of the offspring.",
            ),
            distractor(
                "fixed_value",
                "halves the requested class",
                "Uses half of the offspring.",
                "6",
            ),
            distractor(
                "fixed_value",
                "quarters the requested class",
                "Uses one quarter of the offspring.",
                "3",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical plant called the fogreed",
        trait="stem colour",
        symbol="J",
        dominant="silver",
        recessive="bronze",
        parameters=[
            parameter("parent1", "genotype", ["Jj"]),
            parameter("parent2", "genotype", ["jj"]),
            parameter("target", "phenotype", ["recessive"]),
            parameter("n", "count", ["8"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="phenotype",
            target_param="target",
            count_param="n",
        ),
        text=INTRO + CROSS + PHENOTYPE_COUNT,
        examples=[
            claimed(
                {"parent1": "Jj", "parent2": "jj", "target": "recessive", "n": "8"},
                "4",
            )
        ],
        distractors=[
            distractor(
                "forget_heterozygote",
                "treats heterozygotes as recessive",
                "Makes the recessive class certain.",
            ),
            distractor(
                "swap_dominance",
                "treats the recessive allele as dominant",
                "Leaves the recessive class empty.",
            ),
            distractor(
                "fixed_value",
                "quarters the requested class",
                "Uses one quarter of the offspring.",
                "2",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical fungus called the duskcap",
        trait="cap shape",
        symbol="N",
        dominant="domed",
        recessive="flat",
        parameters=[
            parameter("parent1", "genotype", ["Nn"]),
            parameter("parent2", "genotype", ["Nn"]),
            parameter("target", "phenotype", ["dominant", "recessive"]),
            parameter("n", "count", ["12", "24"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="phenotype",
            target_param="target",
            count_param="n",
        ),
        text=INTRO + CROSS + PHENOTYPE_COUNT,
        examples=[
            claimed(
                {"parent1": "Nn", "parent2": "Nn", "target": "dominant", "n": "12"},
                "9",
            )
        ],
        distractors=[
            distractor(
                "forget_heterozygote",
                "treats heterozygotes as recessive",
                "Counts only the dominant homozygote.",
            ),
            distractor(
                "uniform_genotype_classes",
                "treats the genotype classes as equally likely",
                "Gives the dominant class two thirds.",
            ),
            distractor(
                "fixed_value",
                "does not scale the ratio to the offspring",
                "Uses a fixed small count instead of the scaled share.",
                "2",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("low", "low", "low", "low"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross, scaled to a "
                "count. Both parents are homozygous and every offspring shows the "
                "dominant scale colour. The options fall to a basic count check."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="medium",
            template=second,
            dimensions=dims("moderate", "moderate", "low", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability, scaled to a "
                "count. One parent is heterozygous and half the offspring show the "
                "recessive stem. The learner scales that share and discards the "
                "wrong phenotype model."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="medium",
            template=third,
            dimensions=dims("high", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability with a scaled "
                "count. The learner groups the dominant genotypes, scales the share "
                "and keeps the phenotype mapping straight. The heterozygote and "
                "uniform options separate only after both steps."
            ),
        ),
    ]


def conditional_genotype_probability_items() -> list[Item]:
    family = "conditional-genotype-probability"
    split = "development"
    topic = "genetics.monohybrid.conditional_probability"

    first = template(
        topic=topic,
        organism="a hypothetical finch called the thornquill",
        trait="beak colour",
        symbol="A",
        dominant="amber",
        recessive="ivory",
        parameters=[
            parameter("parent1", "genotype", ["Aa"]),
            parameter("parent2", "genotype", ["Aa"]),
            parameter("target", "genotype", ["AA"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability",
            target_kind="genotype",
            target_param="target",
            given="dominant",
        ),
        text=INTRO + CROSS + CONDITIONAL_PROBABILITY,
        examples=[claimed({"parent1": "Aa", "parent2": "Aa", "target": "AA"}, "1/3")],
        distractors=[
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "reverse_condition",
                "reverses the condition",
                "Conditions the phenotype on the genotype instead.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the rest of the conditioned sample space.",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical vine called the mistbell",
        trait="leaf shape",
        symbol="V",
        dominant="lobed",
        recessive="oval",
        parameters=[
            parameter("parent1", "genotype", ["Vv"]),
            parameter("parent2", "genotype", ["Vv"]),
            parameter("target", "genotype", ["Vv"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability",
            target_kind="genotype",
            target_param="target",
            given="dominant",
        ),
        text=INTRO + CROSS + CONDITIONAL_PROBABILITY,
        examples=[claimed({"parent1": "Vv", "parent2": "Vv", "target": "Vv"}, "2/3")],
        distractors=[
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "reverse_condition",
                "reverses the condition",
                "Conditions the phenotype on the genotype instead.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the other dominant genotype instead.",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical moth called the palehook",
        trait="wing colour",
        symbol="Z",
        dominant="pale",
        recessive="dark",
        parameters=[
            parameter("parent1", "genotype", ["Zz"]),
            parameter("parent2", "genotype", ["Zz"]),
            parameter("target", "genotype", ["ZZ", "Zz"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="probability",
            target_kind="genotype",
            target_param="target",
            given="dominant",
        ),
        text=INTRO + CROSS + CONDITIONAL_PROBABILITY,
        examples=[claimed({"parent1": "Zz", "parent2": "Zz", "target": "ZZ"}, "1/3")],
        distractors=[
            distractor(
                "forget_heterozygote",
                "treats heterozygotes as recessive",
                "Drops the heterozygote from the conditioned sample space.",
            ),
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the rest of the conditioned sample space.",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="hard",
            template=first,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "This matches the worked hard conditional genotype anchor. The "
                "learner restricts the square to the dominant offspring and then "
                "reads the homozygous class from the restricted sample. The options "
                "encode the unconditioned share and the reversed condition."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="hard",
            template=second,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "Nearest anchor is the hard conditional genotype, asking for the "
                "heterozygote among the dominant offspring. The conditioned sample "
                "space has two classes in the ratio one to two. The options encode "
                "the unconditioned share and the complement."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="hard",
            template=third,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "Nearest anchor is the hard conditional genotype with a reusable "
                "target parameter. The learner conditions on the dominant phenotype "
                "and then distinguishes the two dominant genotypes. The "
                "heterozygote option encodes a competing phenotype model."
            ),
        ),
    ]


def conditional_genotype_count_items() -> list[Item]:
    family = "conditional-genotype-count"
    split = "held_out"
    topic = "genetics.monohybrid.conditional_count"

    first = template(
        topic=topic,
        organism="a hypothetical sedge called the marshquill",
        trait="seed colour",
        symbol="Y",
        dominant="olive",
        recessive="white",
        parameters=[
            parameter("parent1", "genotype", ["Yy"]),
            parameter("parent2", "genotype", ["Yy"]),
            parameter("target", "genotype", ["YY"]),
            parameter("n", "count", ["24"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="genotype",
            target_param="target",
            given="dominant",
            count_param="n",
        ),
        text=INTRO + CROSS + CONDITIONAL_COUNT,
        examples=[
            claimed({"parent1": "Yy", "parent2": "Yy", "target": "YY", "n": "24"}, "8")
        ],
        distractors=[
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "reverse_condition",
                "reverses the condition",
                "Conditions the phenotype on the genotype instead.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the rest of the conditioned sample space.",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical frog called the fenjump",
        trait="belly colour",
        symbol="X",
        dominant="yellow",
        recessive="green",
        parameters=[
            parameter("parent1", "genotype", ["Xx"]),
            parameter("parent2", "genotype", ["Xx"]),
            parameter("target", "genotype", ["Xx"]),
            parameter("n", "count", ["36"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="genotype",
            target_param="target",
            given="dominant",
            count_param="n",
        ),
        text=INTRO + CROSS + CONDITIONAL_COUNT,
        examples=[
            claimed({"parent1": "Xx", "parent2": "Xx", "target": "Xx", "n": "36"}, "24")
        ],
        distractors=[
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "reverse_condition",
                "reverses the condition",
                "Conditions the phenotype on the genotype instead.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the other dominant genotype instead.",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical bee called the goldthorn",
        trait="wing colour",
        symbol="U",
        dominant="gold",
        recessive="brown",
        parameters=[
            parameter("parent1", "genotype", ["Uu"]),
            parameter("parent2", "genotype", ["Uu"]),
            parameter("target", "genotype", ["UU", "Uu"]),
            parameter("n", "count", ["12", "24"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(
            quantity="expected_count",
            target_kind="genotype",
            target_param="target",
            given="dominant",
            count_param="n",
        ),
        text=INTRO + CROSS + CONDITIONAL_COUNT,
        examples=[
            claimed({"parent1": "Uu", "parent2": "Uu", "target": "Uu", "n": "24"}, "16")
        ],
        distractors=[
            distractor(
                "unconditioned",
                "ignores the phenotype condition",
                "Uses the share of all offspring rather than the conditioned share.",
            ),
            distractor(
                "reverse_condition",
                "reverses the condition",
                "Conditions the phenotype on the genotype instead.",
            ),
            distractor(
                "complement",
                "reads the complement of the conditioned class",
                "Reports the other dominant genotype instead.",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="hard",
            template=first,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "This matches the worked hard conditional count case. The learner "
                "restricts the offspring to the dominant seed colour, reads one "
                "third of that restricted sample and scales it to the declared "
                "count. The options encode the unconditioned and reversed shares."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="hard",
            template=second,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "Nearest anchor is the hard conditional count, asking for the "
                "heterozygote among the dominant offspring. Two thirds of the "
                "restricted sample carry the heterozygote and that share is scaled "
                "to the count. The options repeat the unconditioned and complement "
                "errors."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="hard",
            template=third,
            dimensions=dims("high", "high", "high", "high"),
            reason=(
                "Nearest anchor is the hard conditional count with a reusable target "
                "parameter and two declared counts. The learner conditions on the "
                "dominant phenotype before scaling to the sample. Every option "
                "encodes a different conditioning or scaling error."
            ),
        ),
    ]


def genotype_ratio_items() -> list[Item]:
    family = "genotype-ratio"
    split = "development"
    topic = "genetics.monohybrid.genotype_ratio"

    first = template(
        topic=topic,
        organism="a hypothetical vine called the threadbean",
        trait="flower colour",
        symbol="O",
        dominant="scarlet",
        recessive="cream",
        parameters=[
            parameter("parent1", "genotype", ["Oo"]),
            parameter("parent2", "genotype", ["oo"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(quantity="ratio", ratio_kind="genotype"),
        text=INTRO + CROSS + GENOTYPE_RATIO,
        examples=[claimed({"parent1": "Oo", "parent2": "oo"}, "1 Oo : 1 oo")],
        distractors=[
            distractor(
                "phenotype_ratio_for_genotype",
                "reports the phenotype ratio instead",
                "Uses the two visible flower colours.",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses the ratio from a cross of two heterozygotes.",
                "1 OO : 2 Oo : 1 oo",
            ),
            distractor(
                "fixed_value",
                "drops one genotype class",
                "Pairs the two homozygotes and omits the heterozygote.",
                "1 OO : 1 oo",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical ant called the sunspur",
        trait="body colour",
        symbol="I",
        dominant="black",
        recessive="tan",
        parameters=[
            parameter("parent1", "genotype", ["II"]),
            parameter("parent2", "genotype", ["Ii"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(quantity="ratio", ratio_kind="genotype"),
        text=INTRO + CROSS + GENOTYPE_RATIO,
        examples=[claimed({"parent1": "II", "parent2": "Ii"}, "1 II : 1 Ii")],
        distractors=[
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses the ratio from a cross of two heterozygotes.",
                "1 II : 2 Ii : 1 ii",
            ),
            distractor(
                "fixed_value",
                "drops one genotype class",
                "Uses the two classes of a test cross instead.",
                "1 Ii : 1 ii",
            ),
            distractor(
                "fixed_value",
                "triples the homozygous class",
                "Gives the homozygous class an extra share.",
                "3 II : 1 Ii",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical plant called the dewbell",
        trait="petal colour",
        symbol="P",
        dominant="purple",
        recessive="white",
        parameters=[
            parameter("parent1", "genotype", ["Pp"]),
            parameter("parent2", "genotype", ["Pp"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(quantity="ratio", ratio_kind="genotype"),
        text=INTRO + CROSS + GENOTYPE_RATIO,
        examples=[claimed({"parent1": "Pp", "parent2": "Pp"}, "1 PP : 2 Pp : 1 pp")],
        distractors=[
            distractor(
                "phenotype_ratio_for_genotype",
                "reports the phenotype ratio instead",
                "Uses the visible petal colours.",
            ),
            distractor(
                "fixed_value",
                "treats the genotype classes as equally likely",
                "Gives every genotype class the same share.",
                "1 PP : 1 Pp : 1 pp",
            ),
            distractor(
                "fixed_value",
                "drops the heterozygote",
                "Pairs the two homozygotes and omits the heterozygote.",
                "1 PP : 2 pp",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("moderate", "low", "low", "moderate"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross, expressed as "
                "a ratio. One parent is recessive homozygous, so the square gives two "
                "genotype classes in equal parts. The phenotype ratio is the one rule "
                "that removes the first option."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="easy",
            template=second,
            dimensions=dims("moderate", "low", "low", "moderate"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross, here with one "
                "dominant homozygous parent. The square has two genotype classes in "
                "equal parts and the ratio is read directly. The options fail a "
                "class count check."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="medium",
            template=third,
            dimensions=dims("high", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability, expressed as a "
                "genotype ratio. Two heterozygous parents give three unequal classes "
                "and the learner must keep them apart from the phenotype ratio. The "
                "uniform option is removed by the square proportions."
            ),
        ),
    ]


def phenotype_ratio_items() -> list[Item]:
    family = "phenotype-ratio"
    split = "held_out"
    topic = "genetics.monohybrid.phenotype_ratio"

    first = template(
        topic=topic,
        organism="a hypothetical gecko called the duskvane",
        trait="scale colour",
        symbol="C",
        dominant="orange",
        recessive="grey",
        parameters=[
            parameter("parent1", "genotype", ["Cc"]),
            parameter("parent2", "genotype", ["cc"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(quantity="ratio", ratio_kind="phenotype"),
        text=INTRO + CROSS + PHENOTYPE_RATIO,
        examples=[claimed({"parent1": "Cc", "parent2": "cc"}, "1 orange : 1 grey")],
        distractors=[
            distractor(
                "genotype_ratio_for_phenotype",
                "reports the genotype ratio instead",
                "Uses the two genotype classes.",
            ),
            distractor(
                "fixed_value",
                "recalls the heterozygous cross result",
                "Uses the ratio from a cross of two heterozygotes.",
                "3 orange : 1 grey",
            ),
            distractor(
                "fixed_value",
                "reverses the phenotype proportions",
                "Gives the recessive class the larger share.",
                "1 orange : 3 grey",
            ),
        ],
    )
    second = template(
        topic=topic,
        organism="a hypothetical orchid called the moonbell",
        trait="petal colour",
        symbol="P",
        dominant="purple",
        recessive="white",
        parameters=[
            parameter("parent1", "genotype", ["Pp"]),
            parameter("parent2", "genotype", ["Pp"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(quantity="ratio", ratio_kind="phenotype"),
        text=INTRO + CROSS + PHENOTYPE_RATIO,
        examples=[claimed({"parent1": "Pp", "parent2": "Pp"}, "3 purple : 1 white")],
        distractors=[
            distractor(
                "genotype_ratio_for_phenotype",
                "reports the genotype ratio instead",
                "Uses the three genotype classes.",
            ),
            distractor(
                "fixed_value",
                "recalls the test cross result",
                "Uses equal phenotype classes.",
                "1 purple : 1 white",
            ),
            distractor(
                "fixed_value",
                "reverses the phenotype proportions",
                "Gives the recessive class the larger share.",
                "1 purple : 3 white",
            ),
        ],
    )
    third = template(
        topic=topic,
        organism="a hypothetical wasp called the ashwing",
        trait="wing colour",
        symbol="W",
        dominant="silver",
        recessive="black",
        parameters=[
            parameter("parent1", "genotype", ["Ww"]),
            parameter("parent2", "genotype", ["Ww"]),
        ],
        parent1="parent1",
        parent2="parent2",
        question=question(quantity="ratio", ratio_kind="phenotype"),
        text=INTRO + CROSS + PHENOTYPE_RATIO,
        examples=[claimed({"parent1": "Ww", "parent2": "Ww"}, "3 silver : 1 black")],
        distractors=[
            distractor(
                "genotype_ratio_for_phenotype",
                "reports the genotype ratio instead",
                "Uses the three genotype classes.",
            ),
            distractor(
                "fixed_value",
                "doubles the recessive class",
                "Gives the recessive class two parts.",
                "1 silver : 2 black",
            ),
            distractor(
                "fixed_value",
                "gives the dominant class two parts",
                "Uses two dominant parts against one recessive part.",
                "2 silver : 1 black",
            ),
        ],
    )

    return [
        Item(
            family=family,
            number=1,
            split=split,
            level="easy",
            template=first,
            dimensions=dims("moderate", "low", "low", "moderate"),
            reason=(
                "Nearest anchor is the easy single heterozygote cross, expressed as "
                "a phenotype ratio. One parent is recessive homozygous, so the two "
                "visible classes are equal. The genotype ratio is the one rule that "
                "removes the first option."
            ),
        ),
        Item(
            family=family,
            number=2,
            split=split,
            level="medium",
            template=second,
            dimensions=dims("high", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability, expressed as a "
                "ratio. Both parents are heterozygous, so the learner groups two "
                "genotypes into the dominant class before writing the ratio. The "
                "genotype ratio is the specific distractor."
            ),
        ),
        Item(
            family=family,
            number=3,
            split=split,
            level="medium",
            template=third,
            dimensions=dims("high", "moderate", "moderate", "moderate"),
            reason=(
                "Nearest anchor is the medium phenotype probability with an unequal "
                "square. The learner groups the two dominant genotypes and keeps the "
                "three to one proportion. The genotype ratio and the halved ratios "
                "are removed by that grouping."
            ),
        ),
    ]


def all_items() -> list[Item]:
    builders = (
        genotype_probability_items,
        phenotype_probability_items,
        test_cross_probability_items,
        self_cross_probability_items,
        expected_genotype_count_items,
        expected_phenotype_count_items,
        conditional_genotype_probability_items,
        conditional_genotype_count_items,
        genotype_ratio_items,
        phenotype_ratio_items,
    )
    items: list[Item] = []
    for builder in builders:
        items.extend(builder())
    return items


def candidate_for(item: Item) -> BiologyTemplateCandidate:
    return BiologyTemplateCandidate(
        template_id=f"biology.reference.{item.question_id}",
        difficulty=item.level,
        item=item.template,
    )


def check_template(item: Item) -> list[str]:
    failures: list[str] = []
    for aspect in ("cross", "options"):
        report = check_biology_template(item.template, aspect=aspect)
        if report.status != "passed":
            findings = "; ".join(
                f"{finding.code}: {finding.message}" for finding in report.findings
            )
            failures.append(f"{aspect}: {findings}")

    plugin = biology_fidelity_plugin()
    for values in representative_variants(item.template):
        subject = BiologyFidelitySubject(template=item.template, parameters=values)
        text = render_text(item.template, values)
        anchors = plugin.check_anchors(subject, text)
        if anchors.status != "passed":
            failures.append("anchors: " + "; ".join(anchors.reasons))
        identity = plugin.equivalent(subject, identity_reconstruction(subject))
        if identity.status != "passed":
            failures.append("identity: " + "; ".join(identity.reasons))
    return failures


def validated_item(item: Item) -> ValidatedBiologyTemplate:
    report = check_biology_template(item.template, aspect="cross")
    if report.status != "passed":
        raise ValueError(
            f"{item.question_id} failed the cross check: "
            + "; ".join(finding.message for finding in report.findings)
        )
    payload = property_details(report.details) | {
        "evidence": [ValidationEvidence(check=BIOLOGY_CROSS_TOOL, status="passed")]
    }
    return ValidatedBiologyTemplate(
        artifact_id=f"biology-reference-{item.question_id}",
        template=candidate_for(item),
        validation=BiologyValidationSummary.model_validate(payload),
    )


def seed_zero_instance(item: Item) -> dict[str, Any]:
    instance = generate_biology_question(validated_item(item), 0)
    return instance.model_dump(mode="json")


def load_owner_fields() -> dict[str, dict[str, Any]]:
    if not DATASET_PATH.exists():
        return {}
    previous = json.loads(DATASET_PATH.read_text())
    return {
        entry["question_id"]: {
            "owner_difficulty": entry.get("owner_difficulty"),
            "owner_dimensions": entry.get("owner_dimensions"),
            "owner_notes": entry.get("owner_notes"),
        }
        for entry in previous.get("questions", [])
    }


def build_dataset(items: list[Item]) -> dict[str, Any]:
    owners = load_owner_fields()
    questions = []
    for entry in items:
        owner = owners.get(entry.question_id, {})
        questions.append(
            {
                "question_id": entry.question_id,
                "family": entry.family,
                "question_kind": entry.template.question.quantity,
                "split": entry.split,
                "template": entry.template.model_dump(mode="json"),
                "instance": seed_zero_instance(entry),
                "proposed_difficulty": entry.level,
                "proposed_dimensions": entry.dimensions,
                "proposed_reason": entry.reason,
                "owner_difficulty": owner.get("owner_difficulty"),
                "owner_dimensions": owner.get("owner_dimensions"),
                "owner_notes": owner.get("owner_notes"),
            }
        )
    return {
        "dataset_id": "biology-template-difficulty-2026-11-19-bio-mono-v0.1",
        "rubric_version": RUBRIC_VERSION,
        "assessment_conditions": ASSESSMENT_CONDITIONS,
        "review_metadata": {
            "status": "proposed, awaiting owner review",
            "reviewer_count": 1,
            "reviewer": "project owner",
            "independent_second_rater": False,
            "second_ai_rater": (
                "astra-ratings.json: blind Codex gpt-6-astra ratings, AI not human"
            ),
            "note": (
                "Proposed ratings are AI drafted. They become reference labels only "
                "after the project owner reviews and fills the owner fields."
            ),
        },
        "questions": questions,
    }


def load_second_ratings(path: Path = SECOND_RATER_PATH) -> dict[str, Any]:
    """Blind rater B by question id, or nothing before the rating exists."""
    if not path.exists():
        return {}
    return {
        rating["question_id"]: rating
        for rating in json.loads(path.read_text())["ratings"]
    }


def render_review_sheet(
    dataset: dict[str, Any], second_ratings: dict[str, Any] | None = None
) -> str:
    second = load_second_ratings() if second_ratings is None else second_ratings
    lines = [
        "# Biology difficulty review sheet",
        "",
        f"Rubric version: `{RUBRIC_VERSION}`.",
        "",
        "Proposed ratings are AI drafted and become reference labels only after",
        "owner review. For each item, read the question and options first, then",
        "compare your own rating with the ratings below it.",
        "",
    ]
    current_family: str | None = None
    for entry in dataset["questions"]:
        if entry["family"] != current_family:
            current_family = entry["family"]
            lines.extend([f"## `{current_family}`", ""])
        instance = entry["instance"]
        correct_option = "ABCD"[instance["correct_index"]]
        lines.extend(
            [
                f"### {entry['question_id']}",
                "",
                f"Family: `{entry['family']}`  ",
                f"Question kind: `{entry['question_kind']}`  ",
                f"Split: `{entry['split']}`",
                "",
                f"**Question.** {instance['question']}",
                "",
            ]
        )
        for letter, choice in zip("ABCD", instance["choices"], strict=True):
            marker = " (correct)" if letter == correct_option else ""
            lines.append(f"- {letter}. {choice}{marker}")
        lines.extend(
            [
                "",
                f"Correct option: **{correct_option}** (`{instance['answer']}`)",
                "",
                f"Proposed level: **{entry['proposed_difficulty']}**  ",
                "Proposed dimensions: "
                + ", ".join(
                    f"{name}={value}"
                    for name, value in entry["proposed_dimensions"].items()
                ),
                "",
                f"Proposed reason: {entry['proposed_reason']}",
                "",
                *_second_rater_lines(second.get(entry["question_id"])),
                "Your level:",
                "",
                "Your dimensions:",
                "",
                "Notes:",
                "",
                "---",
                "",
            ]
        )
    return "\n".join(lines)


def _second_rater_lines(rating: dict[str, Any] | None) -> list[str]:
    """Rater B (blind Codex) beside the proposal, so the owner can compare."""
    if rating is None:
        return []
    dimensions = ", ".join(
        f"{name}={value}" for name, value in rating["dimensions"].items()
    )
    return [
        f"Rater B (blind Codex) level: **{rating['difficulty']}** "
        f"(confidence {rating['confidence']:.2f})  ",
        f"Rater B dimensions: {dimensions}",
        "",
        f"Rater B reason: {rating['reason']}",
        "",
    ]


def main() -> None:
    items = all_items()
    failures: list[str] = []
    for entry in items:
        problems = check_template(entry)
        if problems:
            failures.append(f"{entry.question_id}: " + " | ".join(problems))
    if failures:
        raise SystemExit("template checks failed:\n" + "\n".join(failures))

    dataset = build_dataset(items)
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    DATASET_PATH.write_text(json.dumps(dataset, indent=2) + "\n")
    REVIEW_PATH.write_text(render_review_sheet(dataset))
    print(f"wrote {len(dataset['questions'])} questions to {DATASET_PATH}")
    print(f"wrote review sheet to {REVIEW_PATH}")


if __name__ == "__main__":
    main()
