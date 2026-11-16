"""Monohybrid schema structure, references, and closed vocabularies."""

from __future__ import annotations

import copy

import pytest
from biology_helpers import (
    biology_candidate,
    conditional_count_template,
    ratio_template,
    simple_probability_template,
)
from pydantic import ValidationError

from edcraft_validator.domains.biology.biology_schemas import (
    BiologyQuestionInstance,
    MonohybridTemplateSpec,
)


def validate(payload: dict) -> MonohybridTemplateSpec:
    return MonohybridTemplateSpec.model_validate(payload)


@pytest.mark.parametrize(
    "factory",
    [conditional_count_template, simple_probability_template, ratio_template],
)
def test_valid_templates_parse(factory) -> None:
    item = validate(factory())
    assert item.schema_version == "bio-mono/0.1"
    assert item.assumptions.inheritance == "autosomal"
    assert item.assumptions.dominance == "complete"
    assert item.assumptions.segregation == "mendelian"
    assert item.assumptions.allele_count == 2


def test_valid_example_keeps_every_declared_field() -> None:
    item = validate(conditional_count_template())
    assert item.topic == "genetics.monohybrid.conditional_count"
    assert item.organism.startswith("a hypothetical")
    assert [parameter.name for parameter in item.parameters] == [
        "parent1",
        "parent2",
        "target",
        "n",
    ]
    assert item.question.quantity == "expected_count"
    assert item.question.given is not None
    assert item.question.given.phenotype == "dominant"
    assert item.answer_recipe.claimed_examples[0].answer == "60"


def test_candidate_wraps_a_valid_template() -> None:
    candidate = biology_candidate(conditional_count_template())
    assert candidate.template_id == "biology.easy.abc123def456"
    assert candidate.difficulty == "easy"
    assert candidate.question_type == "mcq"


def test_unsupported_assumption_values_still_parse() -> None:
    payload = conditional_count_template()
    payload["assumptions"] = {
        "inheritance": "x_linked",
        "dominance": "incomplete",
        "segregation": "non_mendelian",
        "allele_count": 3,
    }
    item = validate(payload)
    assert item.assumptions.inheritance == "x_linked"
    assert item.assumptions.allele_count == 3


@pytest.mark.parametrize(
    "mutate",
    [
        lambda payload: payload["cross"].__setitem__("parent1", "missing"),
        lambda payload: payload.__setitem__("genes", []),
        lambda payload: payload["parameters"][3].__setitem__("values", ["0"]),
        lambda payload: payload["parameters"][2].__setitem__(
            "values", ["PP", "Pp", "pp", "pP"]
        ),
        lambda payload: payload["parameters"][1].__setitem__("name", "parent1"),
        lambda payload: payload["parameters"][2].__setitem__("values", ["Pp", "Pp"]),
        lambda payload: payload["parameters"][1].__setitem__("name", "trait"),
        lambda payload: payload["gene"].__setitem__("symbol", "p"),
        lambda payload: payload["gene"].__setitem__("recessive_phenotype", "purple"),
        lambda payload: payload["gene"].__setitem__("dominant_phenotype", "dominant"),
        lambda payload: payload["answer_recipe"].__setitem__("claimed_examples", []),
        lambda payload: payload["distractors"][0].__setitem__("rule", "fixed_value"),
        lambda payload: payload["distractors"][0].__setitem__("value", "1/2"),
    ],
)
def test_malformed_templates_are_rejected(mutate) -> None:
    payload = copy.deepcopy(conditional_count_template())
    mutate(payload)
    with pytest.raises(ValidationError):
        validate(payload)


def test_probability_rejects_an_offspring_count() -> None:
    payload = copy.deepcopy(simple_probability_template())
    payload["question"]["offspring_count"] = "n"
    with pytest.raises(ValidationError):
        validate(payload)


def test_expected_count_requires_an_offspring_count() -> None:
    payload = copy.deepcopy(conditional_count_template())
    payload["question"].pop("offspring_count")
    with pytest.raises(ValidationError):
        validate(payload)


def test_ratio_rejects_a_target() -> None:
    payload = copy.deepcopy(ratio_template())
    payload["question"]["target"] = {"kind": "genotype", "param": "parent1"}
    with pytest.raises(ValidationError):
        validate(payload)


def test_ratio_requires_a_ratio_kind() -> None:
    payload = copy.deepcopy(ratio_template())
    payload["question"].pop("ratio_kind")
    with pytest.raises(ValidationError):
        validate(payload)


def test_wrong_parameter_kind_is_rejected() -> None:
    payload = copy.deepcopy(simple_probability_template())
    payload["parameters"][2] = {
        "name": "target",
        "kind": "phenotype",
        "values": ["dominant"],
    }
    with pytest.raises(ValidationError):
        validate(payload)


def test_unused_parameter_is_rejected() -> None:
    payload = copy.deepcopy(simple_probability_template())
    payload["parameters"].append(
        {"name": "extra", "kind": "genotype", "values": ["PP"]}
    )
    with pytest.raises(ValidationError):
        validate(payload)


def test_too_many_parameters_are_rejected() -> None:
    payload = copy.deepcopy(conditional_count_template())
    payload["parameters"].append(
        {"name": "extra", "kind": "genotype", "values": ["PP"]}
    )
    with pytest.raises(ValidationError):
        validate(payload)


@pytest.mark.parametrize("value", ["0", "10001", "1.5", "abc", "-1"])
def test_bad_count_values_are_rejected(value: str) -> None:
    payload = copy.deepcopy(conditional_count_template())
    payload["parameters"][3]["values"] = [value]
    with pytest.raises(ValidationError):
        validate(payload)


def test_bad_phenotype_values_are_rejected() -> None:
    payload = copy.deepcopy(simple_probability_template())
    payload["parameters"][2] = {
        "name": "target",
        "kind": "phenotype",
        "values": ["purple"],
    }
    with pytest.raises(ValidationError):
        validate(payload)


def test_question_instance_requires_consistent_choices() -> None:
    instance = BiologyQuestionInstance(
        template_id="biology.easy.abc123def456",
        seed=1,
        parameters={"parent1": "Pp", "parent2": "Pp", "target": "Pp"},
        question="What is the probability?",
        choices=["1/4", "1/2", "3/4"],
        correct_index=1,
        answer="1/2",
        topic="genetics.monohybrid.probability",
        cross={"parent1": "Pp", "parent2": "Pp"},
        gametes={"parent1": ["P", "p"], "parent2": ["P", "p"]},
        punnett=[["PP", "Pp"], ["Pp", "pp"]],
        genotype_distribution={"PP": "1/4", "Pp": "1/2", "pp": "1/4"},
        phenotype_distribution={"purple": "3/4", "white": "1/4"},
    )
    assert instance.requires_manual_review is True
    with pytest.raises(ValidationError):
        BiologyQuestionInstance.model_validate(
            instance.model_dump() | {"choices": ["1/2", "1/2"]}
        )
