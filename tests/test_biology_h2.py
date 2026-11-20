"""H2 biology authoring and the canonical case catalogue."""

import pytest
from authoring_helpers import RequestPendingTools

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.biology.biology_domain import BiologyDomain
from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateContent,
    BiologyTemplateRequest,
)
from edcraft_validator.domains.biology.biology_types import (
    BIOLOGY_CROSS_TOOL,
    BIOLOGY_FIDELITY_TOOL,
    BIOLOGY_OPTIONS_TOOL,
)
from edcraft_validator.domains.biology.h2_authoring import select_h2_distractors
from edcraft_validator.domains.biology.h2_cases import h2_catalogue, resolve_h2_cases
from edcraft_validator.mcp.biology_tools import verify_cross
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server
from edcraft_validator.validation.distractor_pool import DistractorPoolError


def h2_proposal(cases=None, slots=None):
    return {
        "item": {
            "schema_version": "bio-h2/1",
            "cases": ["dihybrid.self", "dihybrid.test"] if cases is None else cases,
            "distractors": [1, 2, 3, 4, 5, 6] if slots is None else slots,
        }
    }


def test_h2_curated_cases_round_trip_through_mcp() -> None:
    class Author(RequestPendingTools):
        provider = "test"
        model = "test"

        def generate(self, request):
            return request.response_model.model_validate(
                {
                    "proposal": h2_proposal(),
                    "checks": [
                        {"name": name, "arguments": {}}
                        for name in (
                            BIOLOGY_CROSS_TOOL,
                            BIOLOGY_OPTIONS_TOOL,
                            BIOLOGY_FIDELITY_TOOL,
                        )
                    ],
                }
            )

    domain = BiologyDomain()
    application = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server())
    )
    outcome = application.author_template(
        BiologyTemplateRequest(
            prompt="Build two practices on independent dihybrid crosses.",
            difficulty="medium",
            num_distractors=3,
        ),
        domain=domain,
        provider=Author(),
    )
    assert outcome.status == "checked", outcome
    artifact = outcome.artifact
    assert artifact is not None
    assert artifact.template.item.distractors == [1, 2, 3]
    assert artifact.validation.examples_checked == 2
    assert artifact.validation.whole_domain
    artifact_bytes = artifact.model_dump_json()
    review = domain.review_view(artifact)
    assert review.candidate == artifact.template.model_dump(mode="json")
    assert [(row.case_id, row.outcome, row.answer) for row in review.case_previews] == [
        ("dihybrid.self", "2(x)", "9/16"),
        ("dihybrid.test", "2(x), 2(y)", "1/4"),
    ]
    assert "RrTt × RrTt" in review.case_previews[0].question
    assert "RrTt × rrtt" in review.case_previews[1].question
    assert [row.choices for row in review.case_previews] == [
        ["9/16", "3/4", "1/4", "3/16"],
        ["1/4", "1/2", "3/4", "3/16"],
    ]
    assert all(row.superseded_by is None for row in review.case_previews)
    assert artifact.model_dump_json() == artifact_bytes
    keys = set()
    for seed in range(20):
        item = domain.generate_question(artifact, seed=seed)
        assert item == domain.generate_question(artifact, seed=seed)
        payload = item.model_dump(mode="json")
        assert (
            domain.question_model.model_validate(payload).model_dump(mode="json")
            == payload
        )
        assert len(set(item.choices)) == 4
        assert item.answer == item.choices[item.correct_index]
        options = next(
            row.choices for row in review.case_previews if row.case_id == item.case_id
        )
        assert set(item.choices) == set(options)
        keys.add(item.answer)
    assert keys == {"9/16", "1/4"}


@pytest.mark.parametrize(
    "cases,code",
    [
        (["dihybrid.self", "unknown"], "UNSUPPORTED_BIOLOGY_CASE"),
        (["dihybrid.self", "enzyme.active_site"], "MIXED_BIOLOGY_TOPICS"),
    ],
)
def test_h2_cross_rejects_unsupported_cases(cases, code) -> None:
    item = BiologyTemplateContent.model_validate(h2_proposal(cases=cases)).item
    report = verify_cross(item)
    assert report.status == "failed"
    assert report.findings[0].code == code


@pytest.mark.parametrize(
    "old_id,new_id,old_digest,clarification",
    [
        (
            "skill.cell.osmosis",
            "skill.cell.osmosis_gradient",
            "1af9262881fe9af80fac320e12ce2dfdb19c0ed00edd38eece4d07dbbfd7070c",
            "different concentrations",
        ),
        (
            "skill.practical.axes",
            "skill.practical.axes_convention",
            "91482bce64fb24515924adac4458556fa568fc5b1b56f63a07b4ab3804bf3626",
            "plot the measured response against the independent variable",
        ),
    ],
)
def test_retired_cases_keep_their_exact_digest_for_saved_artifacts(
    old_id, new_id, old_digest, clarification
) -> None:
    old_item = BiologyTemplateContent.model_validate(
        h2_proposal(cases=[old_id], slots=[1, 2, 3])
    ).item.model_copy(update={"catalogue_sha256": old_digest})
    old_case = resolve_h2_cases(old_item)[0]
    assert verify_cross(old_item).status == "passed"
    assert old_id not in h2_catalogue()
    assert clarification not in old_case.question
    with pytest.raises(DistractorPoolError, match="UNSUPPORTED_BIOLOGY_CASE"):
        select_h2_distractors(old_item, required=3)
    corrupt = old_item.model_copy(update={"catalogue_sha256": "0" * 64})
    assert verify_cross(corrupt).findings[0].code == "BIOLOGY_CATALOGUE_MISMATCH"

    new_item = BiologyTemplateContent.model_validate(h2_proposal(cases=[new_id])).item
    new_item = select_h2_distractors(new_item, required=3)
    new_case = resolve_h2_cases(new_item)[0]
    assert clarification in new_case.question
    assert new_case.answer == old_case.answer
    assert verify_cross(new_item).status == "passed"


def test_h2_figures_are_pinned_to_the_case_without_changing_legacy_digests() -> None:
    from dataclasses import replace

    from edcraft_validator.domains.biology.h2_cases import cases_sha256, h2_catalogue

    legacy = h2_catalogue()["dihybrid.self"]
    assert cases_sha256((legacy,)) == (
        "8cf33affc8094986a6ae01c3f9be764b67f772a728e8e90513760ea1cf02a345"
    )
    case = h2_catalogue()["skill.visual.ongrid"]
    assert case.figure is not None
    assert case.figure.data_url.startswith("data:image/png;base64,")
    assert case.figure.alt.strip()
    altered = replace(case, figure=case.figure.model_copy(update={"alt": "Changed"}))
    assert cases_sha256((case,)) != cases_sha256((altered,))


@pytest.mark.parametrize(
    ("suffix", "observed", "fractions", "chi_square", "conclusion"),
    [
        ("petal", (75, 33, 52), (9, 3, 4), "6.40", "Reject"),
        ("leaf", (80, 64, 16), (9, 6, 1), "4.98", "Fail to reject"),
    ],
)
def test_grouped_goodness_of_fit_and_easier_controls_solve_independently(
    suffix, observed, fractions, chi_square, conclusion
) -> None:
    from fractions import Fraction

    catalogue = h2_catalogue()
    hard = catalogue[f"genetics.chi_model_{suffix}"]
    easy = catalogue[f"genetics.chi_interpret_{suffix}"]
    # At each locus, selfing a heterozygote gives dominant/recessive 3/4 and
    # 1/4. Multiplying gives 9:3:3:1. Group the phenotypes as the stem specifies.
    expected = [Fraction(sum(observed) * count, 16) for count in fractions]
    terms = [(o - e) ** 2 / e for o, e in zip(observed, expected, strict=True)]
    statistic = sum(terms)
    assert f"{float(statistic):.2f}" == chi_square
    assert (statistic > Fraction(599, 100)) == (conclusion == "Reject")
    assert f"χ² = {chi_square}" in hard.explanation
    assert f"χ² = {chi_square}" in easy.question
    assert "5.99" in easy.question and "5.99" in hard.question
    assert "5.99" not in hard.answer
    assert hard.answer == (
        f"Expected counts {', '.join(map(str, expected))}. df = 2. "
        f"{conclusion} the model."
    )
    assert easy.answer.startswith(conclusion)
    assert len(set((hard.answer, *hard.distractors))) == 7
    fields = hard.answer.split(". ")
    assert [
        [left != right for left, right in zip(fields, wrong.split(". "), strict=True)]
        for wrong in hard.distractors[:3]
    ] == [[True, False, False], [False, True, False], [False, False, True]]


def test_grouped_chi_square_prioritizes_one_distractor_per_decision() -> None:
    cases = ["genetics.chi_model_petal", "genetics.chi_model_leaf"]
    item = BiologyTemplateContent.model_validate(
        h2_proposal(cases=cases, slots=[6, 5, 4, 6, 6, 6])
    ).item
    selected = select_h2_distractors(item, required=3)
    assert selected.distractors == [1, 2, 3]

    domain = BiologyDomain()
    application = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server())
    )

    class Author(RequestPendingTools):
        provider = "test"
        model = "test"

        def generate(self, request):
            return request.response_model.model_validate(
                {
                    "proposal": h2_proposal(cases=cases, slots=[6, 5, 4, 6, 6, 6]),
                    "checks": [{"name": BIOLOGY_CROSS_TOOL, "arguments": {}}],
                }
            )

    request = BiologyTemplateRequest(
        prompt="Set an MCQ on chi-square where students derive expected counts "
        "from a cross, determine degrees of freedom, and decide model fit.",
        difficulty="hard",
        num_distractors=3,
    )
    outcome = application.author_template(request, domain=domain, provider=Author())
    assert outcome.status == "checked", outcome
    assert outcome.artifact is not None
    options = next(
        row.evidence
        for row in outcome.attempts[0].executions
        if row.tool == BIOLOGY_OPTIONS_TOOL
    )
    assert options is not None
    for variant in options.details["variants"]:
        assert variant["misconceptions_tested"] == [
            "misgroup two-locus phenotype classes",
            "use the wrong number of observed classes",
            "reverse the critical-value decision",
        ]
        assert variant["misconceptions_omitted"] == []
    previews = [
        domain.generate_question(outcome.artifact, seed=seed) for seed in range(10)
    ]
    assert {item.case_id for item in previews} == set(cases)
    assert all(item.choices[item.correct_index] == item.answer for item in previews)


@pytest.mark.parametrize(
    ("case_id", "observed", "expected", "numeric", "decision"),
    [
        (
            "genetics.chi_statistic_below",
            (33, 74, 53),
            (40, 80, 40),
            "5.90",
            "fail to reject",
        ),
        ("genetics.chi_statistic_above", (29, 38, 33), (25, 50, 25), "6.08", "reject"),
    ],
)
def test_supplied_counts_ask_for_statistic_and_decision(
    case_id, observed, expected, numeric, decision
) -> None:
    from fractions import Fraction

    case = h2_catalogue()[case_id]
    # Calculate independently via sum(O²/E) - N, since the totals are equal.
    statistic = sum(Fraction(o**2, e) for o, e in zip(observed, expected, strict=True))
    statistic -= sum(observed)
    assert f"{float(statistic):.2f}" == numeric
    assert abs(statistic - Fraction("5.99")) == Fraction("0.09")
    assert (statistic > Fraction("5.99")) == (decision == "reject")
    assert "report the chi-squared statistic to two decimal places" in case.question
    assert "and decide whether to reject" in case.question
    assert case.answer == f"χ² = {numeric}, so {decision} the model."

    wrong_denominator = sum(
        Fraction((o - e) ** 2, o) for o, e in zip(observed, expected, strict=True)
    )
    assert case.distractors[0] == (
        f"χ² = {float(wrong_denominator):.2f}, so {decision} the model."
    )
    assert case.distractors[1] == f"χ² = {numeric}, so " + (
        "fail to reject the model." if decision == "reject" else "reject the model."
    )
    item = BiologyTemplateContent.model_validate(
        h2_proposal(cases=[case_id], slots=[4, 5, 6, 4, 5, 6])
    ).item
    assert select_h2_distractors(item, required=3).distractors == [1, 2, 3]


@pytest.mark.parametrize("required", [2, 3, 4])
def test_chemiosmosis_options_isolate_the_compartment_assignments(required) -> None:
    case_ids = [
        "skill.energy.chemiosmosis_compartment_contrasts",
        "skill.energy.chemiosmosis_acidity_contrasts",
    ]
    item = BiologyTemplateContent.model_validate(
        h2_proposal(cases=case_ids, slots=[6] * (required + 3))
    ).item
    selected = select_h2_distractors(item, required=required)
    expected = (
        "Thylakoid H⁺ accumulation = lumen",
        "Thylakoid ATP destination = stroma",
        "Mitochondrial H⁺ accumulation = intermembrane space",
        "Mitochondrial ATP destination = matrix",
    )
    across_variants = set()
    for case in resolve_h2_cases(selected):
        assert tuple(case.answer.removesuffix(".").split(". ")) == expected
        contrasts = set()
        has_different_sides = False
        has_adjacent_compartments = False
        for slot in selected.distractors:
            cells = case.choice(slot).removesuffix(".").split(". ")
            differences = [
                index
                for index, (key_cell, cell) in enumerate(
                    zip(expected, cells, strict=True)
                )
                if key_cell != cell
            ]
            assert len(differences) == 1
            contrasts.add(differences[0])
            thylakoid_h, thylakoid_atp, mitochondrial_h, mitochondrial_atp = (
                cell.split(" = ")[1] for cell in cells
            )
            has_different_sides |= (
                thylakoid_h != thylakoid_atp and mitochondrial_h != mitochondrial_atp
            )
            has_adjacent_compartments |= {thylakoid_h, thylakoid_atp} <= {
                "lumen",
                "stroma",
            } and {mitochondrial_h, mitochondrial_atp} <= {
                "intermembrane space",
                "matrix",
            }
        assert has_different_sides
        assert has_adjacent_compartments
        assert len(contrasts) == required
        assert contrasts & {0, 1} and contrasts & {2, 3}  # both organelles
        assert contrasts & {0, 2} and contrasts & {1, 3}  # both processes
        across_variants.update(contrasts)
    assert across_variants == {0, 1, 2, 3}
