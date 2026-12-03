import pytest

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.chemistry.authored_tasks import ChemistryTaskDomain
from edcraft_validator.domains.chemistry.chemistry_domain import ChemistryDomain
from edcraft_validator.domains.domain_modes import load_artifact


class ScriptedChemistryAuthor:
    provider = "test"
    model = "structured-author"

    def __init__(self, item):
        self.item = item

    def generate(self, request):
        assert "chemistry_verify_authored_task" in request.offered_tool_names
        assert "chemistry_verify_content" not in request.offered_tool_names
        assert {"assess_template_difficulty", "assess_template_relevance"} <= set(
            request.offered_tool_names
        )
        return request.response_model.model_validate(
            {
                "proposal": {"item": self.item},
                "checks": [{"name": "chemistry_verify_authored_task", "arguments": {}}],
            }
        )


def author(
    item, prompt="Balance the equation for decomposition of potassium chlorate."
):
    domain = ChemistryDomain()
    application = TemplateApplication(max_correction_attempts=0)
    result = application.author_template(
        domain.request_model(prompt=prompt, difficulty="medium", num_distractors=2),
        domain=domain,
        provider=ScriptedChemistryAuthor(item),
    )
    return application, domain, result


def test_a_correct_fixed_equation_cannot_pass_as_a_reusable_template():
    app, domain, result = author(
        {
            "kind": "balance_equation",
            "reactants": ["KClO3"],
            "products": ["KCl", "O2"],
            "proposed_coefficients": [2, 2, 3],
            "distractor_coefficients": [
                [1, 1, 2],
                [4, 4, 6],
                [1, 1, 1],
                [2, 2, 3],
                [7, 7, 9],
            ],
        }
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    checks = {row.tool: row.evidence for row in result.attempts[0].executions}
    assert checks["chemistry_verify_authored_task"].status == "passed"
    variation = checks["application_visible_variants"]
    assert variation.status == "failed"
    assert variation.details["distinct_problems"] == 1


def test_rejects_a_model_key_that_does_not_conserve_atoms():
    _, _, result = author(
        {
            "kind": "balance_equation",
            "reactants": ["KClO3"],
            "products": ["KCl", "O2"],
            "proposed_coefficients": [1, 1, 2],
            "distractor_coefficients": [
                [1, 1, 3],
                [4, 4, 6],
                [1, 1, 1],
                [2, 2, 3],
                [7, 7, 9],
            ],
        }
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    evidence = result.attempts[0].executions[0].evidence
    assert evidence is not None
    assert evidence.findings[0].code == "CHEM_AUTHORED_KEY_MISMATCH"


def test_rejects_balancing_when_the_teacher_requested_product_yield():
    _, _, result = author(
        {
            "kind": "balance_equation",
            "reactants": ["Mg", "O2"],
            "products": ["MgO"],
            "proposed_coefficients": [2, 1, 2],
            "distractor_coefficients": [
                [1, 1, 2],
                [4, 2, 4],
                [1, 1, 1],
                [2, 2, 3],
                [7, 7, 9],
            ],
        },
        "Give students a balanced equation and ask them to calculate "
        "the theoretical yield.",
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    assert "yield" in result.reason


def test_chemistry_check_cannot_finalise_a_different_draft():
    _, _, result = author(
        {
            "kind": "atom_count",
            "formula": "Ca(OH)2",
            "element": "O",
            "molecule_counts": [1, 2],
            "proposed_atoms_per_molecule": 2,
            "distractor_atoms_per_molecule": [0, 1, 3, 4, 5],
        },
        "Ask how many oxygen atoms appear in each displayed number of formula units.",
    )
    assert result.artifact is not None
    evidence = result.attempts[0].executions[0].evidence
    assert evidence is not None and evidence.status == "passed"
    different_draft = result.artifact.template.model_copy(deep=True)
    different_draft.item.element = "Ca"

    with pytest.raises(ValueError, match="different Chemistry draft"):
        ChemistryTaskDomain().finalize_checked_template(
            different_draft, [evidence], advisory_checks=frozenset()
        )


def test_reports_an_unavailable_check_without_substituting_a_catalogue_case():
    _, _, result = author(
        {"kind": "unsupported", "reason": "No check for proposed organic mechanisms."},
        "Ask students to identify the mechanism for a named organic reaction.",
    )

    assert result.status == "needs_review"
    assert result.artifact is None
    assert result.reason == "No check for proposed organic mechanisms."


def test_authors_limiting_reagent_yield_and_checks_both_limits_and_equal_extents():
    standard = {
        "extent": "minimum",
        "first_divisor": 2,
        "second_divisor": 3,
        "multiplier": "2",
        "offset": "0",
    }
    app, domain, result = author(
        {
            "kind": "theoretical_yield",
            "reactants": ["Al", "Cl2"],
            "products": ["AlCl3"],
            "proposed_balanced_coefficients": [2, 3, 2],
            "product_index": 1,
            "first_amounts": ["2", "6"],
            "second_amounts": ["3", "9"],
            "unit": "mmol",
            "decimals": 1,
            "proposed_answer": standard,
            "distractors": [
                {**standard, "extent": "first"},
                {**standard, "extent": "second"},
                {**standard, "offset": "1"},
                {**standard, "offset": "2"},
                {**standard, "offset": "3"},
            ],
        },
        "Show a balanced reaction and ask for product yield from two given amounts.",
    )

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    artifact = load_artifact(domain, result.artifact.model_dump_json())
    assert artifact.validation.examples_checked == 4
    observed = set()
    for seed in range(12):
        question = app.generate_question(artifact, domain=domain, seed=seed)
        amounts = question.parameters
        expected = (
            min(int(amounts["first_amount"]) / 2, int(amounts["second_amount"]) / 3) * 2
        )
        assert question.answer == f"{expected:.1f} mmol"
        assert "2 Al + 3 Cl2 → 2 AlCl3" in question.question
        observed.add(question.answer)
    assert len(observed) > 1


def test_parameterized_balance_constructs_distinct_skeletons_and_keys():
    def recipe(factor=0, offset=0, divisor=1):
        return {"factor": factor, "offset": offset, "divisor": divisor}

    coefficients = [recipe(offset=1), recipe(3, 1, 2), recipe(1), recipe(1, 1)]
    app, domain, result = author(
        {
            "kind": "parameterized_balance_equation",
            "reactants": [["C", recipe(1), "H", recipe(2, 2)], "O2"],
            "products": ["CO2", ["H2O"]],
            "repeat_counts": [1, 3, 5],
            "proposed_coefficients": coefficients,
            "distractor_coefficients": [
                coefficients,
                [recipe(offset=2), *coefficients[1:]],
                [coefficients[0], recipe(3, 3, 2), *coefficients[2:]],
                [*coefficients[:3], recipe(1, 3)],
                [*coefficients[:2], recipe(1, 1), coefficients[3]],
            ],
        },
        "Vary an alkane formula and ask students to balance its combustion equation.",
    )

    assert result.status == "checked", result.reason
    assert result.artifact is not None
    artifact = load_artifact(domain, result.artifact.model_dump_json())
    stems = set()
    for seed in range(16):
        question = app.generate_question(artifact, domain=domain, seed=seed)
        n = int(question.parameters["repeat_count"])
        terms = question.choices_structured[question.correct_index]
        assert [term.coefficient for term in [*terms.reactants, *terms.products]] == [
            1,
            (3 * n + 1) // 2,
            n,
            n + 1,
        ]
        stems.add(question.question)
    assert len(stems) == 3
