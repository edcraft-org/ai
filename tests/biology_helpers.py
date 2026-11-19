"""Shared valid biology-domain fixtures for the first slice's tests."""

from __future__ import annotations

from typing import Any

from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateCandidate,
    MonohybridTemplateSpec,
)
from edcraft_validator.domains.biology.cross import parse_genotype
from edcraft_validator.domains.biology.fidelity import MonohybridReconstruction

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


def conditional_count_pool_template() -> dict[str, Any]:
    """The worked example with surplus recipes and an early key collision."""
    payload = conditional_count_template()
    original = payload["distractors"]
    payload["distractors"] = [
        {"rule": "fixed_value", "value": "60", "misconception": "fixed count"},
        {"rule": "uniform_genotype_classes", "misconception": "uniform classes"},
        *original,
        {"rule": "forget_heterozygote", "misconception": "wrong phenotype mapping"},
    ]
    return payload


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
                "{recessive_phenotype}. A {parent1} plant is crossed with a {parent2} "
                "plant. "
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
                "{recessive_phenotype}. A {parent1} plant is crossed with a {parent2} "
                "plant. "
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


def first_parameters(item: MonohybridTemplateSpec) -> dict[str, str]:
    """The first declared combination, in declaration order."""
    return {parameter.name: parameter.values[0] for parameter in item.parameters}


def matching_reconstruction(
    item: MonohybridTemplateSpec,
    parameters: dict[str, str] | None = None,
) -> MonohybridReconstruction:
    """A blind parse that agrees exactly with one concrete variant."""
    values = parameters if parameters is not None else first_parameters(item)
    target = item.question.target
    given = item.question.given
    count_name = item.question.offspring_count

    if target is None:
        target_kind = None
        target_value = None
    elif target.kind == "genotype":
        target_kind = "genotype"
        target_value = parse_genotype(values[target.param], item.gene.symbol)
    else:
        target_kind = "phenotype"
        target_value = (
            item.gene.dominant_phenotype
            if values[target.param] == "dominant"
            else item.gene.recessive_phenotype
        )

    return MonohybridReconstruction(
        parent1_genotype=parse_genotype(values[item.cross.parent1], item.gene.symbol),
        parent2_genotype=parse_genotype(values[item.cross.parent2], item.gene.symbol),
        quantity=item.question.quantity,
        target_kind=target_kind,
        target_value=target_value,
        given_phenotype=(
            None
            if given is None
            else (
                item.gene.dominant_phenotype
                if given.phenotype == "dominant"
                else item.gene.recessive_phenotype
            )
        ),
        offspring_count=(None if count_name is None else int(values[count_name])),
        ratio_kind=item.question.ratio_kind,
        dominant_phenotype=item.gene.dominant_phenotype,
        recessive_phenotype=item.gene.recessive_phenotype,
        dominance="complete",
        inheritance="autosomal",
        gene_count=1,
        organism_kind="hypothetical",
        segregation="mendelian",
        additional_rules=[],
        sampled_population="offspring",
        ambiguous=False,
        ambiguities=[],
    )


class TextKeyedBlindParser:
    """A scripted blind parser that reads each representative variant correctly.

    Parse-back reads several rendered variants, so the scripted answer is looked
    up by the rendered text the request carries. Unknown text raises, which the
    fidelity tool reports as an error.
    """

    provider, model = "scripted", "blind-parser"

    def __init__(
        self,
        item: MonohybridTemplateSpec,
        overrides: dict[str, object] | None = None,
    ) -> None:
        from edcraft_validator.domains.biology.fidelity import (
            representative_variants,
        )
        from edcraft_validator.domains.biology.question_generator import (
            render_text,
        )

        self.readings = {
            render_text(item, values): matching_reconstruction(item, values).model_copy(
                update=overrides or {}
            )
            for values in representative_variants(item)
        }
        self.calls = 0

    def generation_settings(self) -> dict[str, object]:
        return {"mode": "scripted"}

    def generate(self, request):
        from edcraft_validator.llm.usage import TokenUsage

        self.calls += 1
        self.last_usage = TokenUsage(input_tokens=11, output_tokens=3)
        text = request.messages[-1]["content"]
        reading = self.readings[text]
        return request.response_model.model_validate(reading.model_dump())
