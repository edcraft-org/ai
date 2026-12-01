"""Chemistry-domain contract tests: bindings, finalisation and projections."""

from __future__ import annotations

import json
import re
from typing import Any

import pytest
from pydantic import ValidationError

from edcraft_validator.domains.chemistry.catalogue import (
    catalogue_sha256,
    load_catalogue,
)
from edcraft_validator.domains.chemistry.checks import check_balance, check_options
from edcraft_validator.domains.chemistry.chemistry_domain import ChemistryDomain
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateCandidate,
    ChemistryTemplateContent,
    ChemistryTemplateRequest,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_BALANCE_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
)
from edcraft_validator.domains.chemistry.difficulty import (
    blinded_chemistry_template_payload,
)
from edcraft_validator.domains.chemistry.relevance import template_relevance_text
from edcraft_validator.validation.check_contracts import ToolEvidence, ToolFinding
from edcraft_validator.validation.check_names import (
    TEMPLATE_DIFFICULTY_CHECK,
    TEMPLATE_RELEVANCE_CHECK,
)
from edcraft_validator.validation.distractor_pool import DistractorPoolError
from tests.chemistry_helpers import build_chemistry_spec

PERTURB = {
    "kind": "perturb_coefficient",
    "slot": "reactant:2",
    "delta": 1,
    "misconception": "unbalanced_element",
}
SCALE = {
    "kind": "scale_balanced",
    "factor": 2,
    "misconception": "non_reduced_coefficients",
}
SWAP_COEFFICIENTS = {
    "kind": "swap_coefficients",
    "slot_a": "reactant:1",
    "slot_b": "reactant:2",
    "misconception": "misassigned_coefficients",
}
SKELETON = {
    "kind": "skeleton_coefficients",
    "misconception": "unbalanced_skeleton",
}
SWAP_SPECIES = {
    "kind": "swap_species",
    "variant": "O2_as_O",
    "misconception": "wrong_species",
}
DISTRACTORS = [PERTURB, SCALE, SWAP_COEFFICIENTS, SKELETON, SWAP_SPECIES]


def request() -> ChemistryTemplateRequest:
    return ChemistryTemplateRequest(
        prompt="Author a chemistry balancing template.",
        difficulty="easy",
        num_distractors=3,
    )


def spec():
    return build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane", "comb.ethane"],
        distractors=DISTRACTORS,
    )


def candidate(distractors: list[dict[str, Any]] | None = None):
    template = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane", "comb.ethane"],
        distractors=DISTRACTORS if distractors is None else distractors,
    )
    return ChemistryTemplateCandidate(
        item=template.item,
        template_id="chemistry.easy.fixture",
        difficulty="easy",
        catalogue=template.catalogue,
    )


def report_evidence(tool: str, report: dict[str, Any]) -> ToolEvidence:
    return ToolEvidence(
        tool=tool,
        version="0.1.0",
        status=report["status"],
        findings=[ToolFinding.model_validate(item) for item in report["findings"]],
        details={
            key: value
            for key, value in report.items()
            if key not in {"status", "findings"}
        },
    )


def passing_evidence() -> list[ToolEvidence]:
    template = spec()
    return [
        report_evidence(CHEMISTRY_BALANCE_TOOL, check_balance(template)),
        report_evidence(CHEMISTRY_OPTIONS_TOOL, check_options(template)),
    ]


def test_tool_bindings_are_json_serialisable_for_required_and_advisory_checks():
    domain = ChemistryDomain()
    request_value = request()
    candidate_value = candidate()

    for name in (
        CHEMISTRY_BALANCE_TOOL,
        CHEMISTRY_OPTIONS_TOOL,
        TEMPLATE_RELEVANCE_CHECK,
        TEMPLATE_DIFFICULTY_CHECK,
    ):
        bindings = domain.tool_bindings(request_value, candidate_value, name)
        assert isinstance(bindings, dict)
        json.dumps(bindings)
    assert (
        domain.tool_bindings(request_value, candidate_value, TEMPLATE_DIFFICULTY_CHECK)[
            "rubric_id"
        ]
        == "chemistry-h2"
    )


def test_required_checks_are_always_both_chemistry_tools():
    domain = ChemistryDomain()
    equation_candidate = candidate()
    coefficient_spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        target="coefficient",
        slots=["reactant:1", "reactant:2"],
        distractors=[
            {
                "kind": "perturb_coefficient",
                "slot": "asked",
                "delta": 1,
                "misconception": "unbalanced_element",
            }
        ],
    )
    coefficient_candidate = ChemistryTemplateCandidate(
        item=coefficient_spec.item,
        template_id="chemistry.easy.coefficient",
        difficulty="easy",
        catalogue=coefficient_spec.catalogue,
    )

    expected = frozenset({CHEMISTRY_BALANCE_TOOL, CHEMISTRY_OPTIONS_TOOL})
    assert domain.required_checks(equation_candidate) == expected
    assert domain.required_checks(coefficient_candidate) == expected


def test_build_candidate_selects_from_the_full_pool_and_preserves_reaction_order():
    domain = ChemistryDomain()
    proposal = ChemistryTemplateContent(
        item=build_chemistry_spec(
            "alkane_combustion",
            ["comb.ethane", "comb.methane"],
            distractors=[
                PERTURB,
                PERTURB,
                SCALE,
                SWAP_COEFFICIENTS,
                SKELETON,
                SWAP_SPECIES,
            ],
        ).item
    )

    built = domain.build_candidate(request(), proposal)

    assert len(built.item.distractors) == 3
    assert [recipe.kind for recipe in built.item.distractors] == [
        recipe["kind"] for recipe in (PERTURB, SCALE, SWAP_COEFFICIENTS)
    ]
    assert [reaction.id for reaction in built.catalogue.reactions] == [
        "comb.ethane",
        "comb.methane",
    ]
    assert built.catalogue.catalogue_version == load_catalogue().catalogue_version
    assert built.catalogue.catalogue_sha256 == catalogue_sha256()
    assert built.difficulty == "easy"
    assert built.template_id.startswith("chemistry.easy.")
    artifact = domain.finalize_checked_template(
        built,
        [
            report_evidence(
                CHEMISTRY_BALANCE_TOOL, check_balance(built.template_spec())
            ),
            report_evidence(
                CHEMISTRY_OPTIONS_TOOL, check_options(built.template_spec())
            ),
        ],
        advisory_checks=frozenset(),
    )
    reloaded = domain.validated_model.model_validate_json(artifact.model_dump_json())
    question = domain.generate_question(reloaded, seed=42)
    assert len(reloaded.template.item.distractors) == 3
    assert len(set(question.choices)) == 4


@pytest.mark.parametrize("count", [3, 5, 7])
def test_build_candidate_requires_exactly_three_surplus_recipes(count):
    proposal = ChemistryTemplateContent(
        item=build_chemistry_spec(
            "alkane_combustion", ["comb.methane"], distractors=[PERTURB] * count
        ).item
    )
    with pytest.raises(
        DistractorPoolError, match="Expected exactly 6 candidate recipes"
    ):
        ChemistryDomain().build_candidate(request(), proposal)


def test_build_candidate_rejects_pool_without_three_distinct_coefficient_options():
    proposal = ChemistryTemplateContent(
        item=build_chemistry_spec(
            "element_synthesis",
            ["synth.ammonia", "synth.hydrogen_chloride"],
            target="coefficient",
            slots=["reactant:2"],
            distractors=[
                {**PERTURB, "slot": "asked"},
                {**PERTURB, "slot": "asked", "delta": 2},
                {**PERTURB, "slot": "asked", "delta": -1},
                SCALE,
                {**SCALE, "factor": 3},
                SKELETON,
            ],
        ).item
    )
    with pytest.raises(
        DistractorPoolError, match="No fixed set of 3 distinct distractors"
    ):
        ChemistryDomain().build_candidate(request(), proposal)


def test_maximum_request_accepts_thirteen_recipes_and_retains_ten():
    perturbations = [
        {**PERTURB, "slot": slot, "delta": delta}
        for slot in ("reactant:1", "reactant:2", "product:1", "product:2")
        for delta in (1, 2)
    ]
    proposal = ChemistryTemplateContent(
        item=build_chemistry_spec(
            "alkane_combustion",
            ["comb.methane"],
            distractors=[
                *perturbations,
                SCALE,
                {**SCALE, "factor": 3},
                PERTURB,
                SKELETON,
                SWAP_SPECIES,
            ],
        ).item
    )
    built = ChemistryDomain().build_candidate(
        request().model_copy(update={"num_distractors": 10}), proposal
    )
    assert len(built.item.distractors) == 10
    with pytest.raises(ValidationError, match="allows up to 10 distractors"):
        ChemistryTemplateCandidate.model_validate(
            {
                **built.model_dump(),
                "item": proposal.item,
            }
        )


def test_finalize_copies_catalogue_identity_and_balance_property_details():
    artifact = ChemistryDomain().finalize_checked_template(
        candidate(), passing_evidence(), advisory_checks=frozenset()
    )
    balance = check_balance(spec())

    assert artifact.artifact_id is None
    assert artifact.validation.catalogue_version == load_catalogue().catalogue_version
    assert artifact.validation.catalogue_sha256 == catalogue_sha256()
    assert artifact.validation.examples_checked == balance["examples_checked"]
    assert artifact.validation.execution_calls == balance["execution_calls"]
    assert artifact.validation.whole_domain is True
    assert artifact.validation.declared_domain_size == balance["declared_domain_size"]
    assert {item.check for item in artifact.validation.evidence} == {
        CHEMISTRY_BALANCE_TOOL,
        CHEMISTRY_OPTIONS_TOOL,
    }


def test_finalize_refuses_a_failed_balance_evidence():
    evidence = [
        item.model_copy(
            update={
                "status": "failed",
                "findings": [
                    ToolFinding(
                        code="CHEM_SKELETON_MISMATCH",
                        message="reaction does not match the catalogue",
                    )
                ],
            }
        )
        if item.tool == CHEMISTRY_BALANCE_TOOL
        else item
        for item in passing_evidence()
    ]

    with pytest.raises(ValueError, match="All selected checks must pass"):
        ChemistryDomain().finalize_checked_template(
            candidate(), evidence, advisory_checks=frozenset()
        )


def test_relevance_text_has_no_coefficients_or_distractor_recipes():
    text = template_relevance_text(candidate())

    assert "Chemistry multiple-choice question template" in text
    assert "Complete combustion of alkanes" in text
    assert (
        "An alkane burns completely in oxygen to give carbon dioxide and water." in text
    )
    assert "CH4 + O2 \u2192 CO2 + H2O" in text
    assert "C2H6 + O2 \u2192 CO2 + H2O" in text
    assert "Each generated question uses one reaction" in text
    assert re.search(r"\b[2-9]\d* [A-Z]", text) is None
    for recipe in ("perturb_coefficient", "scale_balanced", "swap_species"):
        assert recipe not in text
    assert "misconception" not in text


def test_relevance_text_reads_the_snapshot_not_the_live_catalogue(monkeypatch):
    from edcraft_validator.domains.chemistry import catalogue as catalogue_module

    snapshot_candidate = candidate()

    def unexpected_call():
        raise AssertionError("relevance must not read the live catalogue")

    monkeypatch.setattr(catalogue_module, "load_catalogue", unexpected_call)

    text = template_relevance_text(snapshot_candidate)

    assert "Complete combustion of alkanes" in text
    assert (
        "An alkane burns completely in oxygen to give carbon dioxide and water." in text
    )


def test_blinded_difficulty_payload_omits_identity_difficulty_and_family():
    payload = json.loads(blinded_chemistry_template_payload(candidate()))
    template = payload["template"]

    assert "template_id" not in template
    assert "difficulty" not in template
    assert "family" not in template["item"]
    assert "catalogue" in template
    assert "id" not in template["catalogue"]["family"]
    assert "title" not in template["catalogue"]["family"]
    assert "description" in template["catalogue"]["family"]
