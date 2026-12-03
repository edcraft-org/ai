"""Chemistry authoring cases and corruption without any provider calls."""

from edcraft_validator.domains.chemistry.authored_tasks import ChemistryTaskProposal
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateContent,
)
from edcraft_validator.domains.chemistry.difficulty import (
    h2_chemistry_difficulty_rubric,
)
from scripts import evaluate_authoring_loop as evaluation
from tests.chemistry_helpers import build_chemistry_spec

DISTRACTORS = [
    {
        "kind": "perturb_coefficient",
        "slot": "reactant:2",
        "delta": 1,
        "misconception": "unbalanced_element",
    },
    {
        "kind": "scale_balanced",
        "factor": 2,
        "misconception": "non_reduced_coefficients",
    },
    {
        "kind": "skeleton_coefficients",
        "misconception": "unbalanced_skeleton",
    },
]


def _proposal(distractors):
    spec = build_chemistry_spec(
        "alkane_combustion",
        ["comb.methane"],
        distractors=distractors,
    )
    return ChemistryTemplateContent(item=spec.item)


def test_chemistry_cases_are_loaded_and_filtered_by_set():
    version, natural = evaluation._cases_for("chemistry", "natural")
    assert version == "chemistry-authoring-baseline-v1"
    assert len(natural) == 6
    assert {case["difficulty"] for case in natural} == {"easy", "medium", "hard"}
    assert {case["set"] for case in natural} == {"natural"}

    version, unsupported = evaluation._cases_for("chemistry", "unsupported")
    assert version == "chemistry-authoring-baseline-v1"
    assert [case["id"] for case in unsupported] == [
        "ionic-half-equation",
        "mole-mass-calculation",
    ]

    _, all_cases = evaluation._cases_for("chemistry", "all")
    assert len(all_cases) == 8
    assert {case["set"] for case in all_cases} == {"natural", "unsupported"}


def test_chemistry_drill_cases_keep_declared_order_and_version():
    version, cases = evaluation._drill_cases("chemistry")

    assert version == "chemistry-authoring-correction-drill-v2"
    assert [case["id"] for case in cases] == list(evaluation.CHEMISTRY_DRILL_CASE_IDS)


def test_chemistry_domain_versions_report_prompt_and_rubric():
    versions = evaluation._domain_versions("chemistry")
    rubric = h2_chemistry_difficulty_rubric()

    assert versions["prompt_versions"] == []
    assert versions["rubric_versions"] == [
        {
            "rubric_id": rubric.rubric_id,
            "version": rubric.version,
            "sha256": rubric.sha256,
            "assessment_conditions_version": rubric.assessment_conditions_version,
            "reasoning_prompt_version": rubric.reasoning_prompt_version,
            "decision_prompt_version": rubric.decision_prompt_version,
        }
    ]


def test_chemistry_corruption_collapses_the_pool_to_one_distinct_recipe():
    proposal = _proposal(DISTRACTORS)

    corrupted = evaluation._corrupt_proposal(proposal)

    assert corrupted is not proposal
    assert [recipe.kind for recipe in corrupted.item.distractors] == [
        "perturb_coefficient",
        "perturb_coefficient",
        "perturb_coefficient",
    ]
    assert corrupted.item.distractors[0] == corrupted.item.distractors[-1]
    assert [recipe.kind for recipe in proposal.item.distractors] == [
        "perturb_coefficient",
        "scale_balanced",
        "skeleton_coefficients",
    ]


def test_chemistry_corruption_leaves_a_single_distractor_unchanged():
    proposal = _proposal(DISTRACTORS[:1])

    assert evaluation._corrupt_proposal(proposal) is proposal


def test_chemistry_drill_uses_the_authored_balance_recipe_pool():
    proposal = ChemistryTaskProposal.model_validate(
        {
            "item": {
                "kind": "balance_equation",
                "question_template": "Balance {equation} in lowest terms.",
                "reactants": ["H2", "O2"],
                "products": ["H2O"],
                "proposed_coefficients": [2, 1, 2],
                "distractor_coefficients": [[1, 1, 1], [2, 2, 2], [4, 2, 4]],
            }
        }
    )
    changed = evaluation._corrupt_proposal(proposal)
    assert changed.item.distractor_coefficients == [[1, 1, 1]] * 3
    assert proposal.item.distractor_coefficients[-1] == [4, 2, 4]
    assert changed.item.proposed_coefficients == proposal.item.proposed_coefficients


def test_chemistry_finding_codes_are_classified():
    def cause(code):
        return evaluation._math_finding_cause(
            {"code": code, "message": "reaction comb.methane option 2"}, {}
        )

    assert cause("CHEM_DISTRACTOR_DUPLICATE") == "distractor_collision"
    assert cause("DISTRACTOR_POOL_REJECTED") == "distractor_pool"
    assert cause("CHEM_DISTRACTOR_CORRECT") == "distractor_collision"
    assert cause("CHEM_DISTRACTOR_UNUSABLE") == "schema"
    assert cause("CHEM_SKELETON_MISMATCH") == "schema"
