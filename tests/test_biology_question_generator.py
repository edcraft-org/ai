"""Deterministic question-expansion tests for the biology domain."""

from __future__ import annotations

import socket

import pytest
from biology_helpers import (
    biology_candidate,
    conditional_count_item,
    conditional_count_template,
    simple_probability_item,
)

from edcraft_validator.domains.biology.biology_schemas import (
    BiologyValidationSummary,
    MonohybridTemplateSpec,
    ValidatedBiologyTemplate,
)
from edcraft_validator.domains.biology.biology_types import BIOLOGY_CROSS_TOOL
from edcraft_validator.domains.biology.cross import compute_key, format_value
from edcraft_validator.domains.biology.question_generator import (
    generate_biology_question,
)
from edcraft_validator.validation.validation_contracts import ValidationEvidence


def validated(
    template: MonohybridTemplateSpec, artifact_id: str = "artifact-1"
) -> ValidatedBiologyTemplate:
    return ValidatedBiologyTemplate(
        artifact_id=artifact_id,
        template=biology_candidate(template),
        validation=BiologyValidationSummary(
            examples_checked=4,
            execution_calls=4,
            max_examples=32,
            max_execution_calls=128,
            timeout_seconds=30.0,
            seed=0,
            whole_domain=True,
            declared_domain_size=4,
            evidence=[ValidationEvidence(check=BIOLOGY_CROSS_TOOL, status="passed")],
        ),
    )


def test_same_seed_produces_an_identical_instance() -> None:
    artifact = validated(conditional_count_item())

    first = generate_biology_question(artifact, 7)
    second = generate_biology_question(artifact, 7)

    assert first == second
    assert first.artifact_id == "artifact-1"
    assert first.requires_manual_review is True


def test_different_seeds_can_differ() -> None:
    artifact = validated(conditional_count_item())

    seen = {
        (
            generate_biology_question(artifact, seed).parameters["n"],
            generate_biology_question(artifact, seed).correct_index,
        )
        for seed in range(10)
    }

    assert len(seen) > 1


def test_choices_are_distinct_and_the_answer_is_at_correct_index() -> None:
    instance = generate_biology_question(validated(conditional_count_item()), 3)

    assert len(instance.choices) == len(set(instance.choices)) == 4
    assert instance.choices[instance.correct_index] == instance.answer
    assert instance.question
    assert instance.parameters


def test_answer_matches_the_exact_cross_engine() -> None:
    artifact = validated(conditional_count_item())

    instance = generate_biology_question(artifact, 11)

    item = artifact.template.item
    expected = format_value(compute_key(item, instance.parameters), item)
    assert instance.answer == expected
    assert instance.choices[instance.correct_index] == expected


def test_generation_makes_no_network_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    def refuse(*args: object, **kwargs: object) -> None:
        raise AssertionError("question generation must not open a socket")

    monkeypatch.setattr(socket, "socket", refuse)

    instance = generate_biology_question(validated(conditional_count_item()), 7)

    assert instance.choices[instance.correct_index] == instance.answer


def test_unusable_variants_are_skipped(monkeypatch: pytest.MonkeyPatch) -> None:
    data = conditional_count_template()
    data["parameters"][-1]["values"] = ["1", "30"]
    template = MonohybridTemplateSpec.model_validate(data)
    artifact = validated(template)

    import edcraft_validator.domains.biology.question_generator as generator

    monkeypatch.setattr(generator, "seeded_index", lambda *args, **kwargs: 0)

    instance = generate_biology_question(artifact, 0)

    # A count of 1 makes the expected count 2/3, which is unusable.
    assert instance.parameters["n"] == "30"
    assert instance.choices[instance.correct_index] == instance.answer


def test_all_unusable_variants_raise() -> None:
    data = conditional_count_template()
    data["parameters"][-1]["values"] = ["1"]
    template = MonohybridTemplateSpec.model_validate(data)

    with pytest.raises(ValueError, match="Could not produce"):
        generate_biology_question(validated(template), 0)


def test_probability_template_generates_exact_choices() -> None:
    instance = generate_biology_question(validated(simple_probability_item()), 0)

    assert instance.answer == "1/2"
    assert set(instance.choices) == {"1/2", "1/3", "3/4", "1/4"}


# Live-run wording: articles agree with the rendered value and a phenotype
# word that starts a sentence is capitalised. Genotypes are never recased.


def _rendered(text: str, values: dict[str, str]) -> str:
    from edcraft_validator.domains.biology.question_generator import render_text

    data = conditional_count_template()
    data["text"]["template"] = text
    item = MonohybridTemplateSpec.model_validate(data)
    return render_text(item, values)


VALUES = {"parent1": "Pp", "parent2": "Pp", "target": "Pp", "n": "30"}


@pytest.mark.parametrize(
    ("value", "expected"),
    [("Pp", "A Pp"), ("pp", "A pp"), ("Ff", "An Ff"), ("Aa", "An Aa")],
)
def test_article_agrees_with_a_genotype(value: str, expected: str) -> None:
    from edcraft_validator.domains.biology.question_generator import with_article

    assert with_article("A", value, "genotype") == expected


@pytest.mark.parametrize(
    ("value", "expected"),
    [("8", "an 8"), ("11", "an 11"), ("18", "an 18"), ("30", "a 30"), ("80", "an 80")],
)
def test_article_agrees_with_a_count(value: str, expected: str) -> None:
    from edcraft_validator.domains.biology.question_generator import with_article

    assert with_article("a", value, "count") == expected


def test_rendering_fixes_articles_and_sentence_starts() -> None:
    text = (
        "{dominant_phenotype} {trait} is dominant over {recessive_phenotype} in "
        "{organism}. A {parent1} plant is crossed with an {parent2} plant. Of {n} "
        "offspring with {given_phenotype} petals, how many have genotype {target}?"
    )
    rendered = _rendered(text, VALUES)
    assert rendered.startswith("Purple petal colour is dominant over white")
    assert "A Pp plant is crossed with a Pp plant." in rendered
    assert "genotype Pp?" in rendered


def test_no_capital_after_an_abbreviation_but_after_a_quote() -> None:
    from edcraft_validator.domains.biology.question_generator import _append_value

    assert _append_value("Colours, e.g. ", "violet", "word").endswith("e.g. violet")
    assert _append_value('It ends. "', "violet", "word").endswith('"Violet')


def test_capital_article_stays_capital() -> None:
    from edcraft_validator.domains.biology.question_generator import with_article

    assert with_article("AN", "Bb", "genotype") == "A Bb"
    assert with_article("A", "Ee", "genotype") == "An Ee"
