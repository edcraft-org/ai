"""Biology NL-fidelity anchors, blind parse-back and tool mapping."""

from __future__ import annotations

from typing import Any

import pytest
from biology_helpers import (
    TextKeyedBlindParser,
    conditional_count_item,
    first_parameters,
    matching_reconstruction,
    simple_probability_item,
)
from pydantic import BaseModel

from edcraft_validator.application.fidelity.engine import (
    FidelityCache,
    default_cache,
    verify_text_fidelity,
)
from edcraft_validator.domains.biology.biology_schemas import (
    MonohybridTemplateSpec,
    TextSpec,
)
from edcraft_validator.domains.biology.cross import BiologyCheckError
from edcraft_validator.domains.biology.fidelity import (
    PROMPT_VERSION,
    BiologyFidelitySubject,
    biology_fidelity_plugin,
    representative_variants,
)
from edcraft_validator.domains.biology.question_generator import render_text
from edcraft_validator.llm.llm_contracts import StructuredGenerationRequest
from edcraft_validator.llm.usage import TokenUsage
from edcraft_validator.mcp import biology_tools
from edcraft_validator.mcp.biology_tools import (
    BiologyFidelityRequest,
    verify_text_fidelity_tool,
)

PLUGIN = biology_fidelity_plugin()
ITEM = conditional_count_item()
PARAMETERS = first_parameters(ITEM)
SUBJECT = BiologyFidelitySubject(template=ITEM, parameters=PARAMETERS)
TEXT = render_text(ITEM, PARAMETERS)


class FakeFidelityProvider:
    provider = "scripted"
    model = "blind-parser"

    def __init__(self, response: Any) -> None:
        self.response = response
        self.calls = 0

    def generation_settings(self) -> dict[str, Any]:
        return {"mode": "scripted"}

    def generate(self, request: StructuredGenerationRequest[Any]) -> Any:
        self.calls += 1
        self.last_usage = TokenUsage(input_tokens=11, output_tokens=3)
        if isinstance(self.response, Exception):
            raise self.response
        if isinstance(self.response, BaseModel):
            return request.response_model.model_validate(self.response.model_dump())
        return self.response


async def _verify(
    subject: BiologyFidelitySubject,
    response: Any,
    *,
    cache: FidelityCache | None = None,
) -> tuple[Any, FakeFidelityProvider]:
    fake = FakeFidelityProvider(response)
    report = await verify_text_fidelity(
        PLUGIN,
        subject,
        render_text(subject.template, subject.parameters),
        provider_factory=lambda: fake,
        cache=cache if cache is not None else FidelityCache(),
    )
    return report, fake


def _subject_with_text(text: str) -> BiologyFidelitySubject:
    item = ITEM.model_copy(update={"text": TextSpec(template=text)})
    return BiologyFidelitySubject(template=item, parameters=PARAMETERS)


def _anchor_verdict(text: str) -> Any:
    subject = _subject_with_text(text)
    try:
        rendered = render_text(subject.template, subject.parameters)
    except Exception:  # noqa: BLE001 - an unrenderable text is checked as is
        rendered = text
    return PLUGIN.check_anchors(subject, rendered)


def _different_parent_item() -> MonohybridTemplateSpec:
    data = simple_probability_item().model_dump(mode="json")
    data["parameters"][1]["values"] = ["pp"]
    data["text"]["template"] = (
        "In {organism}, {dominant_phenotype} {trait} is dominant over "
        "{recessive_phenotype}. A {parent1} plant is crossed with a {parent2} "
        "plant. What is the probability that an offspring has genotype "
        "{target}?"
    )
    return MonohybridTemplateSpec.model_validate(data)


def test_matching_subject_passes_every_anchor() -> None:
    verdict = PLUGIN.check_anchors(SUBJECT, TEXT)

    assert verdict.status == "passed"
    assert verdict.evidence["parameter_placeholders"] == [
        "n",
        "parent1",
        "parent2",
        "target",
    ]
    assert verdict.evidence["given_placeholder_expected"] is True


@pytest.mark.parametrize(
    ("suffix", "expected"),
    [
        (" The parent Pp is used.", "literal genotype"),
        (" 2 plants are used.", "digits"),
        (" A heterozygous plant is used.", "zygosity word"),
        (" This is X-linked.", "unsupported inheritance"),
        (" This pea plant is used.", "real-organism term"),
    ],
)
def test_anchor_rules_reject_literal_facts(suffix: str, expected: str) -> None:
    verdict = _anchor_verdict(ITEM.text.template + suffix)

    assert verdict.status == "failed"
    assert any(expected in reason for reason in verdict.reasons)


def test_every_parameter_needs_a_placeholder() -> None:
    verdict = _anchor_verdict(ITEM.text.template.replace("{target}", "the target"))

    assert verdict.status == "failed"
    assert any(
        "missing parameter placeholders: target" in reason for reason in verdict.reasons
    )


def test_unknown_placeholder_is_rejected() -> None:
    verdict = _anchor_verdict(ITEM.text.template + " {mystery}")

    assert verdict.status == "failed"
    assert any("unknown placeholders: mystery" in reason for reason in verdict.reasons)


def test_given_placeholder_without_a_given_phenotype_is_rejected() -> None:
    item = simple_probability_item()
    subject = BiologyFidelitySubject(
        template=item.model_copy(
            update={
                "text": TextSpec(template=item.text.template + " {given_phenotype}")
            }
        ),
        parameters=first_parameters(item),
    )

    verdict = PLUGIN.check_anchors(subject, "")

    assert verdict.status == "failed"
    assert any("has no given phenotype" in reason for reason in verdict.reasons)


def test_given_phenotype_must_appear_when_the_question_conditions() -> None:
    verdict = _anchor_verdict(ITEM.text.template.replace("{given_phenotype}", "purple"))

    assert verdict.status == "failed"
    assert any(
        "no {given_phenotype} placeholder" in reason for reason in verdict.reasons
    )


async def test_matching_reconstruction_passes() -> None:
    report, fake = await _verify(SUBJECT, matching_reconstruction(ITEM, PARAMETERS))

    assert report.status == "passed"
    assert fake.calls == 1
    assert report.provider == "scripted"
    assert report.model == "blind-parser"
    assert report.prompt_version == PROMPT_VERSION


async def test_swapped_parents_are_equivalent() -> None:
    item = _different_parent_item()
    parameters = {"parent1": "Pp", "parent2": "pp", "target": "Pp"}
    subject = BiologyFidelitySubject(template=item, parameters=parameters)
    reconstruction = matching_reconstruction(item, parameters).model_copy(
        update={"parent1_genotype": "pp", "parent2_genotype": "Pp"}
    )

    report, _ = await _verify(subject, reconstruction)

    assert report.status == "passed"


async def test_different_parents_fail() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"parent1_genotype": "PP"}
    )

    report, fake = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert fake.calls == 1
    assert any("parents are" in reason for reason in report.verdict.reasons)


async def test_wrong_given_phenotype_fails() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"given_phenotype": "white"}
    )

    report, _ = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert any("given phenotype" in reason for reason in report.verdict.reasons)


async def test_incomplete_dominance_fails() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"dominance": "incomplete"}
    )

    report, _ = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert any("dominance" in reason for reason in report.verdict.reasons)


async def test_two_genes_fail() -> None:
    reconstruction = matching_reconstruction(ITEM, PARAMETERS).model_copy(
        update={"gene_count": 2}
    )

    report, _ = await _verify(SUBJECT, reconstruction)

    assert report.status == "failed"
    assert any("gene count" in reason for reason in report.verdict.reasons)


async def test_ambiguous_reconstruction_is_inconclusive() -> None:
    reason = "The text does not say whether the count is 30 or 60."
    report, fake = await _verify(
        SUBJECT,
        matching_reconstruction(ITEM, PARAMETERS).model_copy(
            update={"ambiguous": True, "ambiguities": [reason]}
        ),
    )

    assert report.status == "inconclusive"
    assert fake.calls == 1
    assert report.verdict.reasons == [reason]


async def test_inconclusive_parse_is_a_failed_tool_result() -> None:
    default_cache().clear()
    parser = TextKeyedBlindParser(
        ITEM, {"ambiguous": True, "ambiguities": ["two readings"]}
    )

    evidence = await verify_text_fidelity_tool(
        BiologyFidelityRequest(template=ITEM, timeout_seconds=10),
        provider_factory=lambda: parser,
        timeout_seconds=10,
    )

    assert evidence.status == "failed"
    assert evidence.findings[0].code == "FIDELITY_INCONCLUSIVE"
    assert evidence.details["routes_to_review"] is True


async def test_provider_exception_is_a_tool_error(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    async def fail(*args: object, **kwargs: object) -> Any:
        raise RuntimeError("provider exploded")

    monkeypatch.setattr(biology_tools, "verify_text_fidelity", fail)

    evidence = await verify_text_fidelity_tool(
        BiologyFidelityRequest(template=ITEM),
        provider_factory=lambda: TextKeyedBlindParser(ITEM),
        timeout_seconds=10,
    )

    assert evidence.status == "error"
    assert evidence.findings[0].code == "FIDELITY_EXECUTION_ERROR"


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("organism", "a heterozygous glimmerwort"),
        ("organism", "a glimmerwort with 2 parents"),
        ("trait", "Pp petal colour"),
        ("trait", "x-linked petal colour"),
    ],
)
def test_free_text_fields_obey_the_literal_rules(field: str, value: str) -> None:
    # Organism and trait reach the learner through placeholders, so a literal
    # genotype, digit or zygosity word there must fail exactly as in the text.
    item = ITEM.model_copy(update={field: value})
    subject = BiologyFidelitySubject(template=item, parameters=PARAMETERS)
    verdict = PLUGIN.check_anchors(subject, render_text(item, PARAMETERS))
    assert verdict.status == "failed"
    assert any(reason.startswith(field) for reason in verdict.reasons)


def test_checked_text_must_be_the_rendered_variant() -> None:
    verdict = PLUGIN.check_anchors(SUBJECT, TEXT + " Assume the parents are PP.")
    assert verdict.status == "failed"
    assert "not the rendering" in " ".join(verdict.reasons)


def test_subject_parameters_must_be_declared() -> None:
    parameters = {**PARAMETERS, "n": "95"}
    subject = BiologyFidelitySubject(template=ITEM, parameters=parameters)
    verdict = PLUGIN.check_anchors(subject, render_text(ITEM, parameters))
    assert verdict.status == "failed"
    assert "not a declared combination" in " ".join(verdict.reasons)


@pytest.mark.parametrize(
    "placeholder", ["{parent1!s:.1}", "{parent1:>5}", "{parent1!r}", "{n:,}"]
)
def test_placeholders_cannot_reshape_rendered_facts(placeholder: str) -> None:
    text = ITEM.text.template.replace(
        "{parent1}" if "parent1" in placeholder else "{n}", placeholder, 1
    )
    subject = _subject_with_text(text)
    verdict = PLUGIN.check_anchors(subject, TEXT)
    assert verdict.status == "failed"
    with pytest.raises(BiologyCheckError) as raised:
        render_text(subject.template, subject.parameters)
    assert raised.value.code == "UNSUPPORTED_PLACEHOLDER"


# Regression cases from the adversarial review (round 1). Each parser below
# reads the rendered text faithfully, which is what the blind parse-back assumes.


def _probability_item(
    text: str, parameters: list[dict[str, Any]]
) -> MonohybridTemplateSpec:
    data = {
        "schema_version": "bio-mono/0.1",
        "topic": "genetics.monohybrid.probability",
        "organism": "a hypothetical flowering plant called the glimmerwort",
        "trait": "petal colour",
        "gene": {
            "symbol": "P",
            "dominant_phenotype": "purple",
            "recessive_phenotype": "white",
        },
        "assumptions": {
            "inheritance": "autosomal",
            "dominance": "complete",
            "segregation": "mendelian",
            "allele_count": 2,
        },
        "parameters": parameters,
        "cross": {"parent1": "parent1", "parent2": "parent2"},
        "question": {
            "quantity": "probability",
            "target": {
                "kind": next(p["kind"] for p in parameters if p["name"] == "target"),
                "param": "target",
            },
        },
        "text": {"template": text},
        "answer_recipe": {
            "rule": "exact",
            "claimed_examples": [
                {
                    "parameters": {p["name"]: p["values"][0] for p in parameters},
                    "answer": "1/4",
                }
            ],
        },
        "distractors": [{"rule": "fixed_value", "value": "1/3", "misconception": "x"}],
    }
    return MonohybridTemplateSpec.model_validate(data)


class _FaithfulParser:
    """Reads every rendered variant the same way, as its fixed prose says."""

    provider, model = "scripted", "faithful-parser"

    def __init__(self, reading: Any) -> None:
        self.reading = reading

    def generation_settings(self) -> dict[str, Any]:
        return {"mode": "scripted"}

    def generate(self, request: StructuredGenerationRequest[Any]) -> Any:
        self.last_usage = TokenUsage(input_tokens=1, output_tokens=1)
        return request.response_model.model_validate(self.reading.model_dump())


async def _tool(item: MonohybridTemplateSpec, parser: Any) -> Any:
    default_cache().clear()
    return await verify_text_fidelity_tool(
        BiologyFidelityRequest(template=item),
        provider_factory=lambda: parser,
        timeout_seconds=10,
    )


async def test_genotype_targets_compare_case_sensitively() -> None:
    item = _probability_item(
        "In {organism}, {dominant_phenotype} {trait} is completely dominant over "
        "{recessive_phenotype}. A {parent1} plant is crossed with a {parent2} plant. "
        "A chart shows {target}. What is the probability that an offspring has the "
        "same genotype as the first parent?",
        [
            {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
            {"name": "target", "kind": "genotype", "values": ["pp"]},
        ],
    )
    reading = matching_reconstruction(item).model_copy(update={"target_value": "Pp"})
    evidence = await _tool(item, _FaithfulParser(reading))
    assert evidence.status == "failed"
    assert "target value" in evidence.findings[0].message


async def test_a_parent_placeholder_in_the_wrong_role_is_caught() -> None:
    item = _probability_item(
        "In {organism}, {dominant_phenotype} {trait} is completely dominant over "
        "{recessive_phenotype}. An unrelated plant has genotype {parent2}. A "
        "{parent1} plant is crossed with another {parent1} plant. What is the "
        "probability that an offspring has genotype {target}?",
        [
            {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["Pp", "PP"]},
            {"name": "target", "kind": "genotype", "values": ["pp"]},
        ],
    )
    # The prose always describes Pp x Pp, whatever parent2 is.
    reading = matching_reconstruction(item)
    evidence = await _tool(item, _FaithfulParser(reading))
    assert evidence.status == "failed"
    assert "parent2=PP" in evidence.findings[0].message


async def test_a_phenotype_placeholder_in_the_wrong_role_is_caught() -> None:
    item = _probability_item(
        "In {organism}, {dominant_phenotype} {trait} is completely dominant over "
        "{recessive_phenotype}. A {parent1} plant is crossed with a {parent2} plant. "
        "An unrelated plant has {target} petals. What is the probability that an "
        "offspring has {dominant_phenotype} petals?",
        [
            {"name": "parent1", "kind": "genotype", "values": ["Pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["Pp"]},
            {
                "name": "target",
                "kind": "phenotype",
                "values": ["dominant", "recessive"],
            },
        ],
    )
    reading = matching_reconstruction(item)  # always "purple"
    evidence = await _tool(item, _FaithfulParser(reading))
    assert evidence.status == "failed"
    assert "target=recessive" in evidence.findings[0].message


@pytest.mark.parametrize(
    ("update", "expected"),
    [
        ({"organism_kind": "real"}, "real organism"),
        ({"segregation": "non_mendelian"}, "non-Mendelian"),
        ({"additional_rules": ["white offspring die"]}, "unsupported rules"),
    ],
)
async def test_unsupported_facts_in_the_prose_fail(
    update: dict[str, Any], expected: str
) -> None:
    evidence = await _tool(ITEM, TextKeyedBlindParser(ITEM, update))
    assert evidence.status == "failed"
    assert expected in evidence.findings[0].message


async def test_every_staggered_variant_is_read() -> None:
    parser = TextKeyedBlindParser(ITEM)
    evidence = await _tool(ITEM, parser)
    assert evidence.status == "passed"
    assert parser.calls == 4
    read = {variant["parameters"]["n"] for variant in evidence.details["variants"]}
    assert read == {"30", "60", "90", "120"}


# Regression cases from the adversarial review (round 2).


async def test_parents_are_read_off_the_diagonal() -> None:
    # Both endpoint variants have equal parents, so describing both parents
    # with {parent1} would agree there. A staggered variant crosses PP with pp.
    item = _probability_item(
        "In {organism}, {dominant_phenotype} {trait} is completely dominant over "
        "{recessive_phenotype}. Two plants, each with genotype {parent1}, are "
        "crossed. One has the arbitrary name {parent2}. What is the probability "
        "that an offspring has genotype {target}?",
        [
            {"name": "parent1", "kind": "genotype", "values": ["PP", "pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["PP", "pp"]},
            {"name": "target", "kind": "genotype", "values": ["Pp"]},
        ],
    )

    class ReadsParent1Twice(_FaithfulParser):
        def generate(self, request: StructuredGenerationRequest[Any]) -> Any:
            text = request.messages[-1]["content"]
            genotype = "PP" if "genotype PP," in text else "pp"
            self.reading = matching_reconstruction(item).model_copy(
                update={"parent1_genotype": genotype, "parent2_genotype": genotype}
            )
            return super().generate(request)

    evidence = await _tool(item, ReadsParent1Twice(None))
    assert evidence.status == "failed"
    assert "parents are" in evidence.findings[0].message


def test_every_declared_value_is_parsed_at_least_once() -> None:
    item = conditional_count_item().model_copy(deep=True)
    item.parameters[-1].values = ["30", "60", "90"]
    variants = representative_variants(item)
    assert sorted(variant["n"] for variant in variants) == ["30", "60", "90"]


def test_equal_value_lists_are_staggered() -> None:
    item = _probability_item(
        "A {parent1} plant is crossed with a {parent2} plant in {organism}, where "
        "{dominant_phenotype} {trait} is completely dominant over "
        "{recessive_phenotype}. What is the probability of genotype {target}?",
        [
            {"name": "parent1", "kind": "genotype", "values": ["PP", "Pp", "pp"]},
            {"name": "parent2", "kind": "genotype", "values": ["PP", "Pp", "pp"]},
            {"name": "target", "kind": "genotype", "values": ["Pp"]},
        ],
    )
    pairs = [(v["parent1"], v["parent2"]) for v in representative_variants(item)]
    assert all(left != right for left, right in pairs)
    assert {left for left, _ in pairs} == {"PP", "Pp", "pp"}


async def test_questions_about_the_parents_fail() -> None:
    evidence = await _tool(
        ITEM, TextKeyedBlindParser(ITEM, {"sampled_population": "parents"})
    )
    assert evidence.status == "failed"
    assert "offspring" in evidence.findings[0].message


# Found in the live evaluation: the text renders "{dominant_phenotype} {trait}",
# so a faithful parser often names the phenotype together with the trait.


@pytest.mark.parametrize(
    "update",
    [
        {"dominant_phenotype": "purple petal colour"},
        {"recessive_phenotype": "White Petal Colour"},
        {"given_phenotype": "purple petal colour"},
    ],
)
async def test_phenotype_named_with_its_trait_still_matches(
    update: dict[str, Any],
) -> None:
    evidence = await _tool(ITEM, TextKeyedBlindParser(ITEM, update))
    assert evidence.status == "passed", evidence.findings


async def test_a_different_phenotype_with_the_trait_still_fails() -> None:
    evidence = await _tool(
        ITEM, TextKeyedBlindParser(ITEM, {"dominant_phenotype": "white petal colour"})
    )
    assert evidence.status == "failed"


# Found in live run 2: the parser named the phenotype with a different noun.


async def test_phenotype_word_followed_by_other_words_still_matches() -> None:
    evidence = await _tool(
        ITEM, TextKeyedBlindParser(ITEM, {"dominant_phenotype": "purple petals"})
    )
    assert evidence.status == "passed", evidence.findings


async def test_extra_words_naming_the_other_phenotype_fail() -> None:
    evidence = await _tool(
        ITEM, TextKeyedBlindParser(ITEM, {"dominant_phenotype": "purple or white"})
    )
    assert evidence.status == "failed"


def test_shared_words_with_the_other_phenotype_do_not_reject() -> None:
    from edcraft_validator.domains.biology.fidelity import _same_phenotype

    assert _same_phenotype("dark", "dark green colour", "light green")
    assert not _same_phenotype("dark", "dark or light green", "light green")
    assert not _same_phenotype("dark", "light green", "light green")
