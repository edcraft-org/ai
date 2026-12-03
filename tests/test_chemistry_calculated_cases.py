import re
from decimal import Decimal
from fractions import Fraction

import pytest
from hypothesis import given
from hypothesis import strategies as st

from edcraft_validator.domains.chemistry.calculation_cases import SuccessiveReduction
from edcraft_validator.domains.chemistry.chemistry_domain import ChemistryDomain
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateContent,
    ChemistryTemplateRequest,
)
from edcraft_validator.domains.chemistry.concept_catalogue import (
    ASSESSMENT_CATALOGUE_VERSION,
    CALCULATION_CATALOGUE_VERSION,
    load_concepts,
)
from edcraft_validator.domains.chemistry.formula import parse_formula
from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
from edcraft_validator.mcp.chemistry_tools import (
    ChemistryToolRequest,
    verify_content,
    verify_options,
)
from edcraft_validator.validation.distractor_pool import DistractorPoolError

WEIGHTED = (
    "Create four-option H2 electrochemistry practice requiring students to combine "
    "successive standard reduction potentials through Gibbs energies. Include one "
    "example with an unknown step potential and a second asking for the overall "
    "potential."
)
SOLUBILITY = (
    "Write four-option H2 Chemistry practice converting between Ksp and molar "
    "solubility in pure water. Include one example with equal numbers of the two "
    "ions and one with twice as many of one ion."
)
CELL = "Calculate the standard cell potential from two supplied reduction potentials."
PRECIPITATION = "Use Ksp and ionic product to predict whether a precipitate forms."


def _proposal(family, ids, indices=(1, 2, 3, 4, 5, 6)):
    return ChemistryTemplateContent.model_validate(
        {
            "item": {
                "schema_version": "chem-concept/0.1",
                "family": family,
                "parameters": [{"name": "context", "values": ids}],
                "target": {"kind": "concept"},
                "answer_recipe": {"kind": "concept_key"},
                "distractors": [
                    {"kind": "concept_alternative", "index": i} for i in indices
                ],
            }
        }
    )


@pytest.mark.parametrize(
    ("prompt", "difficulty", "family", "ids"),
    [
        (
            WEIGHTED,
            "hard",
            "electrochemistry",
            [
                "calc-reduction-hard-step",
                "calc-reduction-hard-overall",
            ],
        ),
        (
            SOLUBILITY,
            "medium",
            "solubility_equilibria",
            [
                "calc-solubility-equal-ksp",
                "calc-solubility-double-solubility",
            ],
        ),
        (CELL, "easy", "electrochemistry", ["calc-cell-cu-zn", "calc-cell-ag-cu"]),
        (
            PRECIPITATION,
            "medium",
            "solubility_equilibria",
            [
                "calc-precipitate-forms",
                "calc-precipitate-absent",
            ],
        ),
    ],
)
def test_matched_h2_calculations_save_and_replay(prompt, difficulty, family, ids):
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(prompt=prompt, difficulty=difficulty)
    offer = domain.generation_request(request).messages[-1]["content"]
    assert all(context_id in offer for context_id in ids)
    assert "Syllabus skill index" not in offer

    proposal = _proposal(family, ids, (6, 5, 4, 3, 2, 1))
    candidate = domain.build_candidate(request, proposal)
    assert len(proposal.item.distractors) == 6
    assert len(candidate.item.distractors) == 3
    binding = ChemistryToolRequest(template=candidate.template_spec())
    artifact = domain.finalize_checked_template(
        candidate,
        [verify_content(binding), verify_options(binding)],
        advisory_checks=frozenset(),
    )
    loaded = domain.validated_model.model_validate_json(artifact.model_dump_json())
    questions = [domain.generate_question(loaded, seed=i) for i in range(20)]
    assert {q.reaction_id for q in questions} == set(ids)
    assert all(
        len(set(q.choices)) == 4 and q.choices.count(q.answer) == 1 for q in questions
    )
    if difficulty == "hard":
        for q in questions:
            pairs = [choice.split(", ") for choice in q.choices]
            voltage, cathode = q.answer.split(", ")
            assert re.match(r"[+−]\d\.\d{2} V", voltage)
            assert any(v == voltage and c != cathode for v, c in pairs)
            assert any(v != voltage and c == cathode for v, c in pairs)


def test_mechanical_voltage_case_cannot_displace_weighted_reasoning():
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(prompt=WEIGHTED, difficulty="hard")
    with pytest.raises(DistractorPoolError, match="required calculation cases"):
        domain.build_candidate(
            request, _proposal("electrochemistry", ["skill-12-i-2-a", "skill-12-i-2-b"])
        )


def test_solubility_subset_cannot_omit_unequal_stoichiometry():
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(prompt=SOLUBILITY, difficulty="medium")
    with pytest.raises(DistractorPoolError, match="required calculation cases"):
        domain.build_candidate(
            request, _proposal("solubility_equilibria", ["skill-10-2-b-1-a"])
        )


@pytest.mark.parametrize(
    ("prompt", "difficulty", "expected", "excluded"),
    [
        (
            "H2 skill 12.i-2. Calculate the missing standard reduction step potential.",
            "hard",
            "calc-reduction-medium-step",
            "calc-reduction-hard-overall",
        ),
        (
            "Compute molar solubility from Ksp for CaF₂ in pure water rather than "
            "predicting precipitation.",
            "medium",
            "calc-solubility-double-solubility",
            "calc-precipitate-forms",
        ),
        (
            "Calculate Ksp from the molar solubility for calcium sulfate.",
            "medium",
            "calc-solubility-equal-ksp",
            "calc-solubility-equal-solubility",
        ),
        (
            "Find the standard cell voltage for a zinc–copper pair.",
            "easy",
            "calc-cell-cu-zn",
            "calc-cell-ag-cu",
        ),
    ],
)
def test_explicit_subtask_and_contrasts_limit_eligible_cases(
    prompt, difficulty, expected, excluded
):
    request = ChemistryTemplateRequest(prompt=prompt, difficulty=difficulty)
    offer = ChemistryDomain().generation_request(request).messages[-1]["content"]
    assert expected in offer
    assert excluded not in offer


@pytest.mark.parametrize(
    ("prompt", "difficulty"),
    [
        ("Calculate non-standard cell voltage via the Nernst equation.", "easy"),
        ("Find Ksp from molar solubility for calcium hydroxide.", "medium"),
        ("Find the molar solubility from Ksp with a common ion.", "medium"),
        (
            "Draw successive half-reactions and label standard reduction potentials.",
            "hard",
        ),
    ],
)
def test_narrow_routing_does_not_substitute_target_cases(prompt, difficulty):
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(prompt=prompt, difficulty=difficulty)
    offer = domain.generation_request(request).messages[-1]["content"]
    assert "Required vetted calculation cases" not in offer
    with pytest.raises(DistractorPoolError, match="do not assess the requested task"):
        domain.build_candidate(
            request, _proposal("electrochemistry", ["calc-reduction-hard-overall"])
        )


@pytest.mark.parametrize(
    ("prompt", "fallback_case", "message"),
    [
        (
            "Given Ksp = 0.000001, calculate the molar solubility of CaF₂.",
            "skill-10-2-b-1-b",
            "specified Ksp",
        ),
        (
            "The Ksp of calcium fluoride is .000001. Find its solubility.",
            "skill-10-2-b-1-b",
            "specified Ksp",
        ),
        (
            "H2 skill 10.2.b-1. Use a solubility product of 4.0 × 10⁻⁸ "
            "to find the molar solubility of calcium fluoride.",
            "skill-10-2-b-1-b",
            "specified Ksp",
        ),
        (
            "Use Ksp and ionic product to predict whether silver chloride forms "
            "a precipitate.",
            "calc-precipitate-forms",
            "specified precipitate",
        ),
        (
            "Use Ksp to decide whether BaSO₄ will precipitate.",
            "calc-precipitate-forms",
            "specified precipitate",
        ),
        (
            "Predict whether AgCl will precipitate after mixing.",
            "calc-precipitate-forms",
            "specified precipitate",
        ),
        (
            "Use the ionic product rather than molar solubility, and ask whether "
            "silver chloride forms a precipitate.",
            "calc-precipitate-forms",
            "specified precipitate",
        ),
    ],
)
def test_explicit_inputs_that_lack_vetted_cases_decline_before_authoring(
    prompt, fallback_case, message
):
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(prompt=prompt, difficulty="medium")
    with pytest.raises(UnsupportedAuthoringRequest, match=message):
        domain.generation_request(request)
    with pytest.raises(UnsupportedAuthoringRequest, match=message):
        domain.build_candidate(
            request, _proposal("solubility_equilibria", [fallback_case])
        )


@pytest.mark.parametrize(
    "ksp", ["0.000000000037", "3.7e-11", "3.7 × 10⁻¹¹", r"$3.7 \times 10^{-11}$"]
)
def test_available_fixed_ksp_routes_only_to_the_case_using_that_value(ksp):
    request = ChemistryTemplateRequest(
        prompt=f"Calculate molar solubility in pure water given Ksp = {ksp}.",
        difficulty="medium",
    )
    offer = ChemistryDomain().generation_request(request).messages[-1]["content"]
    assert "calc-solubility-double-solubility" in offer
    assert "calc-solubility-equal-solubility" not in offer


def test_supported_named_precipitate_is_preserved():
    request = ChemistryTemplateRequest(
        prompt="Use Ksp to predict precipitation of calcium fluoride (CaF₂).",
        difficulty="medium",
    )
    offer = ChemistryDomain().generation_request(request).messages[-1]["content"]
    assert "calc-precipitate-forms" in offer
    assert "calc-precipitate-absent" in offer


@pytest.mark.parametrize(
    ("prompt", "message"),
    [
        ("Calculate the standard cell voltage for Fe³⁺/Cu.", "specified electrode"),
        ("Find the standard cell potential for Cd/Cu.", "specified electrode"),
        ("Calculate the standard cell voltage for Mg and Cu.", "specified electrode"),
        ("Calculate the standard cell voltage for Cu⁺/Cu.", "specified electrode"),
        (
            "Find the standard cell potential from 0.50 volts and −0.20 volts.",
            "specified voltage",
        ),
    ],
)
def test_direct_cell_declines_an_unavailable_explicit_input(prompt, message):
    request = ChemistryTemplateRequest(prompt=prompt, difficulty="easy")
    domain = ChemistryDomain()
    with pytest.raises(UnsupportedAuthoringRequest, match=message):
        domain.generation_request(request)
    with pytest.raises(UnsupportedAuthoringRequest, match=message):
        domain.build_candidate(
            request, _proposal("electrochemistry", ["calc-cell-cu-zn"])
        )


def test_direct_cell_preserves_supported_ions_and_volts():
    request = ChemistryTemplateRequest(
        prompt=(
            "Find the standard cell potential from the reduction potentials of "
            "Cu²⁺/Cu (0.34 volts) and Zn²⁺/Zn (−0.76 V)."
        ),
        difficulty="easy",
    )
    offer = ChemistryDomain().generation_request(request).messages[-1]["content"]
    assert "calc-cell-cu-zn" in offer
    assert "calc-cell-ag-cu" not in offer


@pytest.mark.parametrize(
    ("prompt", "message"),
    [
        (
            "Calculate the standard cell potential of Zn/Cu at 0.10 M zinc ions.",
            "specified cell conditions",
        ),
        (
            "Calculate the standard cell potential of Zn/Cu at 40 °C.",
            "specified cell conditions",
        ),
        (
            "Given a cell EMF of 0.34 V, calculate the reduction potential of Cu.",
            "supplied cell potential",
        ),
    ],
)
def test_direct_cell_does_not_substitute_a_different_input_or_target(prompt, message):
    request = ChemistryTemplateRequest(prompt=prompt, difficulty="easy")
    with pytest.raises(UnsupportedAuthoringRequest, match=message):
        ChemistryDomain().generation_request(request)


@pytest.mark.parametrize(
    ("prompt", "difficulty", "family", "case_ids", "neighbour", "answer"),
    [
        (
            "Find the conjugate base of the indicated acid NH₄⁺.",
            "easy",
            "acid_base_theories",
            ["calc-conjugate-ammonium"],
            "skill-4-b-2-a",
            "NH₃",
        ),
        (
            "Derive the half-life from concentration–time data for a first-order "
            "reaction.",
            "medium",
            "reaction_kinetics",
            ["calc-half-life-one-interval", "calc-half-life-two-intervals"],
            "skill-8-b-ii-2-b",
            "18 s",
        ),
        (
            WEIGHTED + " Display the standard reduction potentials in a table.",
            "hard",
            "electrochemistry",
            ["calc-reduction-table-hard-step", "calc-reduction-table-hard-overall"],
            "calc-reduction-hard-step",
            "+0.36 V, Y couple",
        ),
    ],
)
def test_assessment_targets_are_enforced_through_preview(
    prompt, difficulty, family, case_ids, neighbour, answer
):
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(prompt=prompt, difficulty=difficulty)
    offer = domain.generation_request(request).messages[-1]["content"]
    assert all(case in offer for case in case_ids)
    with pytest.raises(DistractorPoolError, match="required calculation cases"):
        domain.build_candidate(request, _proposal(family, [neighbour]))

    candidate = domain.build_candidate(request, _proposal(family, case_ids))
    tools = ChemistryToolRequest(template=candidate.template_spec())
    artifact = domain.finalize_checked_template(
        candidate,
        [verify_content(tools), verify_options(tools)],
        advisory_checks=frozenset(),
    )
    saved = domain.validated_model.model_validate_json(artifact.model_dump_json())
    view = domain.review_view(saved)
    assert [case.case_id for case in view.case_previews] == case_ids
    assert answer in {case.answer for case in view.case_previews}
    preview = domain.generate_question(saved, seed=0)
    assert preview.question in {case.question for case in view.case_previews}
    assert preview.choices.count(preview.answer) == 1
    if family == "electrochemistry":
        assert "| Standard reduction half-equation | E° / V |" in preview.question


def test_assessment_keys_satisfy_proton_transfer_and_first_order_relations():
    catalogue, _ = load_concepts(ASSESSMENT_CATALOGUE_VERSION)
    subscripts = str.maketrans("₀₁₂₃₄₅₆₇₈₉", "0123456789")

    def composition(species):
        formula, magnitude, sign = re.fullmatch(
            r"([A-Za-z0-9]+)([²³]?)([⁺⁻]?)", species.translate(subscripts)
        ).groups()
        charge = {"⁺": 1, "⁻": -1, "": 0}[sign] * int(
            magnitude.translate(_SUPERSCRIPT_DIGITS) or "1"
        )
        return parse_formula(formula), charge

    for identifier, case in catalogue.items():
        if identifier.startswith("calc-conjugate-"):
            acid = re.search(r"The indicated acid is (\S+)\.", case.question)[1]
            reactant, reactant_charge = composition(acid)
            product, product_charge = composition(case.answer)
            reactant["H"] -= 1
            assert {
                element: count for element, count in reactant.items() if count
            } == product
            assert reactant_charge - product_charge == 1
        if identifier.startswith("calc-half-life-"):
            first, second = re.findall(r"t = (\d+) s, \[A\] = ([\d.]+)", case.question)
            elapsed = Fraction(second[0]) - Fraction(first[0])
            half_life = Fraction(case.answer.removesuffix(" s"))
            intervals = elapsed / half_life
            assert intervals.denominator == 1
            assert Fraction(second[1]) * 2**intervals.numerator == Fraction(first[1])
        if identifier.startswith("calc-reduction-table-"):
            archived_case = catalogue[
                identifier.replace("reduction-table-", "reduction-")
            ]
            assert (case.answer, case.alternatives) == (
                archived_case.answer,
                archived_case.alternatives,
            )
            assert len(
                re.findall(r"^\| .+ \| [−+]\d\.\d{2} \|$", case.question, re.M)
            ) in {2, 3}


def test_paired_options_check_rejects_a_set_that_can_ignore_one_result():
    domain = ChemistryDomain()
    request = ChemistryTemplateRequest(prompt=WEIGHTED, difficulty="hard")
    ids = ["calc-reduction-hard-step", "calc-reduction-hard-overall"]
    candidate = domain.build_candidate(request, _proposal("electrochemistry", ids))
    dumped = candidate.template_spec().model_dump()
    for slot, index in zip(dumped["item"]["distractors"], [1, 3, 4], strict=True):
        slot["index"] = index
    report = verify_options(ChemistryToolRequest(template=dumped))
    assert report.status == "failed"
    assert report.findings[0].code == "CHEM_PAIRED_CONTRAST_MISSING"


_SUPERSCRIPT_DIGITS = str.maketrans("⁻⁰¹²³⁴⁵⁶⁷⁸⁹", "-0123456789")
_SCIENTIFIC = r"\d+\.\d+ × 10[⁻⁰¹²³⁴⁵⁶⁷⁸⁹]+"
_POTENTIAL = r"[+−]\d+\.\d{2} V"


def _number(text: str) -> Decimal:
    return Decimal(text.replace(" × 10", "E").translate(_SUPERSCRIPT_DIGITS))


def _potential(text: str) -> Fraction:
    return Fraction(text.removesuffix(" V").replace("−", "-"))


def _cases():
    return [
        case
        for case in load_concepts(CALCULATION_CATALOGUE_VERSION)[0].values()
        if case.id.startswith("calc-")
    ]


def _rounded_interval(text: str) -> tuple[Decimal, Decimal]:
    value = _number(text)
    half_last_place = Decimal("0.5").scaleb(value.as_tuple().exponent)
    return value - half_last_place, value + half_last_place


def test_all_calculation_keys_agree_with_independent_chemistry_from_rendered_stems():
    for case in _cases():
        if case.topic == "12":
            potentials = [_potential(e) for e in re.findall(_POTENTIAL, case.question)]
            shown = _potential(case.answer.split(", ")[0])
            if case.id.startswith("calc-cell"):
                assert shown == potentials[0] - potentials[1]
                continue
            electrons = [int(x or "1") for x in re.findall(r"(\d*)e⁻", case.question)]
            # Verify thermodynamic additivity in J/mol from the displayed
            # half-equations. The constant cancels in a potential calculation.
            faraday = 96485
            first_g, second_g = [
                -n * faraday * e for n, e in zip(electrons, potentials, strict=False)
            ][:2]
            target_g = -electrons[2] * faraday * shown
            if case.id.endswith("-step"):
                assert first_g + target_g == second_g
            else:
                assert first_g + second_g == target_g
            if "hard" in case.id:
                own = re.search(r"\b([XY])³⁺", case.question)[1]
                other = re.search(r"\b([RT])²⁺", case.question)[1]
                reference = potentials[2]
                expected = own if shown > reference else other
                assert case.answer.endswith(f"{expected} couple")
                # The voltage comparison alone cannot justify a unique choice.
                consistent = []
                for choice in (case.answer, *case.alternatives[:3]):
                    potential, label = choice.split(", ")
                    cathode = own if _potential(potential) > reference else other
                    if label == f"{cathode} couple":
                        consistent.append(choice)
                assert len(consistent) >= 2
        else:
            coefficients = re.search(r"\+ (\d*)(?:SO₄²⁻|F⁻)\(aq\)", case.question)
            count = int(coefficients[1] or "1")
            data = [_number(value) for value in re.findall(_SCIENTIFIC, case.question)]
            display = re.match(_SCIENTIFIC, case.answer)[0]
            lo, hi = _rounded_interval(display)
            if case.id.startswith("calc-precipitate"):
                calcium, anion, ksp = data
                product = calcium * anion**count
                assert lo <= product < hi
                expected = "precipitate forms" if product > ksp else "no precipitation"
                assert case.answer.endswith(expected)
            elif case.id.endswith("-solubility"):
                # Monotonicity checks the inversion without a second root routine.
                assert (
                    lo * (count * lo) ** count <= data[0] < hi * (count * hi) ** count
                )
            else:
                solubility = data[0]
                assert lo <= solubility * (count * solubility) ** count < hi

        assert len({case.answer, *case.alternatives}) == 7


@given(given_total=st.integers(10, 20), first=st.integers(70, 89))
def test_missing_reduction_step_conserves_free_energy_across_values(given_total, first):
    case = SuccessiveReduction("X", 1, 2, first, given_total, "step").context(
        "calc-reduction-property"
    )
    inferred = _potential(case.answer)
    # Display precision is one centivolt. Shift by at most half a centivolt
    # and test that the independently recombined complete reaction brackets E°.
    half_centivolt = Fraction(1, 200)
    lower = (Fraction(first, 100) + 2 * (inferred - half_centivolt)) / 3
    upper = (Fraction(first, 100) + 2 * (inferred + half_centivolt)) / 3
    assert lower <= Fraction(given_total, 100) <= upper


def test_demand_does_not_change_the_requested_numerical_output():
    from edcraft_validator.domains.chemistry.calculation_requests import (
        requested_calculation_cases,
    )

    assert requested_calculation_cases(
        "Deduce a combined potential from tabulated reduction potentials "
        "by free-energy additivity.",
        "hard",
        None,
    ) == ("calc-reduction-table-medium-overall",)
    assert requested_calculation_cases(
        "Deduce a combined potential from successive reduction potentials "
        "by free-energy additivity.",
        "hard",
        None,
    ) == ("calc-reduction-medium-overall",)
    assert requested_calculation_cases(
        "Convert molar solubility to solubility product for unequal ion coefficients.",
        "hard",
        None,
    ) == ("calc-solubility-double-ksp",)
