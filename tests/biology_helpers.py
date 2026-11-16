"""Shared valid biology-domain fixtures for the first slice's tests."""

from __future__ import annotations

from typing import Any

from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateCandidate,
    MonohybridTemplateSpec,
)

ORGANISM = "a hypothetical flowering plant called the glimmerwort"
TRAIT = "petal colour"
GENE = {
    "symbol": "P",
    "dominant_phenotype": "purple",
    "recessive_phenotype": "white",
}
ASSUMPTIONS = {
    "inheritance": "autosomal",
    "dominance": "complete",
    "segregation": "mendelian",
    "allele_count": 2,
}


def conditional_count_template() -> dict[str, Any]:
    """The spec's worked example: P(Pp | dominant) of N, with three rules."""
    return {
        "schema_version": "bio-mono/0.1",
        "topic": "genetics.monohybrid.conditional_count",
        "organism": ORGANISM,
        "trait": TRAIT,
        "gene": dict(GENE),
        "assumptions": dict(ASSUMPTIONS),
        "parameters": [
            {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
            {"name": "target", "kind": "genotype", "values": ["Pp"]},
            {"name": "n", "kind": "count", "values": ["30", "60", "90", "120"]},
        ],
        "cross": {"parent1": "parent1", "parent2": "parent2"},
        "question": {
            "quantity": "expected_count",
            "target": {"kind": "genotype", "param": "target"},
            "given": {"phenotype": "dominant"},
            "offspring_count": "n",
        },
        "text": {
            "template": (
                "In {organism}, {dominant_phenotype} {trait} is completely "
                "dominant over {recessive_phenotype}. A {parent1} plant is "
                "crossed with a {parent2} plant. Of {n} offspring with "
                "{given_phenotype} petals, how many are expected to have "
                "genotype {target}?"
            )
        },
        "answer_recipe": {
            "rule": "exact",
            "claimed_examples": [
                {
                    "parameters": {
                        "parent1": "Pp",
                        "parent2": "Pp",
                        "target": "Pp",
                        "n": "90",
                    },
                    "answer": "60",
                }
            ],
        },
        "distractors": [
            {
                "rule": "unconditioned",
                "misconception": "unconditioned instead of conditioned probability",
                "reason": "uses 1/2 of all offspring",
            },
            {
                "rule": "complement",
                "misconception": "counts homozygous dominant instead",
                "reason": "1/3 of N",
            },
            {
                "rule": "reverse_condition",
                "misconception": "confuses P(dominant | Pp) with P(Pp | dominant)",
                "reason": "every Pp plant is purple",
            },
        ],
    }


def simple_probability_template() -> dict[str, Any]:
    """An unconditioned genotype probability over one Pp x Pp cross."""
    return {
        "schema_version": "bio-mono/0.1",
        "topic": "genetics.monohybrid.probability",
        "organism": ORGANISM,
        "trait": TRAIT,
        "gene": dict(GENE),
        "assumptions": dict(ASSUMPTIONS),
        "parameters": [
            {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
            {"name": "target", "kind": "genotype", "values": ["Pp"]},
        ],
        "cross": {"parent1": "parent1", "parent2": "parent2"},
        "question": {
            "quantity": "probability",
            "target": {"kind": "genotype", "param": "target"},
        },
        "text": {
            "template": (
                "In {organism}, {dominant_phenotype} {trait} is dominant over "
                "{recessive_phenotype}. Two {parent1} plants are crossed. "
                "What is the probability that an offspring has genotype "
                "{target}?"
            )
        },
        "answer_recipe": {
            "rule": "exact",
            "claimed_examples": [
                {
                    "parameters": {
                        "parent1": "Pp",
                        "parent2": "Pp",
                        "target": "Pp",
                    },
                    "answer": "1/2",
                }
            ],
        },
        "distractors": [
            {
                "rule": "uniform_genotype_classes",
                "misconception": "treats the three genotype classes as equally likely",
                "reason": "1/3",
            },
            {
                "rule": "phenotype_for_genotype",
                "misconception": "reports the phenotype probability",
                "reason": "3/4",
            },
            {
                "rule": "fixed_value",
                "misconception": "counts only homozygous outcomes",
                "reason": "1/4",
                "value": "1/4",
            },
        ],
    }


def ratio_template() -> dict[str, Any]:
    """A genotype ratio over one Pp x Pp cross."""
    return {
        "schema_version": "bio-mono/0.1",
        "topic": "genetics.monohybrid.genotype_ratio",
        "organism": ORGANISM,
        "trait": TRAIT,
        "gene": dict(GENE),
        "assumptions": dict(ASSUMPTIONS),
        "parameters": [
            {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
        ],
        "cross": {"parent1": "parent1", "parent2": "parent2"},
        "question": {"quantity": "ratio", "ratio_kind": "genotype"},
        "text": {
            "template": (
                "In {organism}, {dominant_phenotype} {trait} is dominant over "
                "{recessive_phenotype}. Two {parent1} plants are crossed. "
                "What is the expected genotype ratio of the offspring?"
            )
        },
        "answer_recipe": {
            "rule": "exact",
            "claimed_examples": [
                {
                    "parameters": {"parent1": "Pp", "parent2": "Pp"},
                    "answer": "2 PP : 4 Pp : 2 pp",
                }
            ],
        },
        "distractors": [
            {
                "rule": "phenotype_ratio_for_genotype",
                "misconception": "reports the phenotype ratio instead",
                "reason": "3 purple : 1 white",
            },
            {
                "rule": "fixed_value",
                "misconception": "doubles the middle class",
                "reason": "1 PP : 1 Pp : 2 pp",
                "value": "1 PP : 1 Pp : 2 pp",
            },
        ],
    }


def conditional_count_item() -> MonohybridTemplateSpec:
    return MonohybridTemplateSpec.model_validate(conditional_count_template())


def simple_probability_item() -> MonohybridTemplateSpec:
    return MonohybridTemplateSpec.model_validate(simple_probability_template())


def ratio_item() -> MonohybridTemplateSpec:
    return MonohybridTemplateSpec.model_validate(ratio_template())


def biology_candidate(
    template: dict[str, Any] | MonohybridTemplateSpec,
) -> BiologyTemplateCandidate:
    """Wrap a valid template as the candidate the authoring loop consumes."""
    item = (
        template
        if isinstance(template, MonohybridTemplateSpec)
        else MonohybridTemplateSpec.model_validate(template)
    )
    return BiologyTemplateCandidate(
        item=item,
        template_id="biology.easy.abc123def456",
        difficulty="easy",
    )
