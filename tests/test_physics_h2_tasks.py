"""Independent checks of the task-specific H2 Physics renderers."""

import re
from fractions import Fraction
from itertools import pairwise

import pytest

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
from edcraft_validator.domains.physics.h2_authoring import H2CompactUnsupported
from edcraft_validator.domains.physics.h2_statement_data import H2StatementProposal
from edcraft_validator.domains.physics.h2_task_data import FAMILIES as TASK_FAMILIES
from edcraft_validator.domains.physics.physics_domain import LegacyPhysicsDomain
from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateRequest
from edcraft_validator.llm.llm_contracts import PlannedGenerationResponse
from edcraft_validator.mcp.physics_tools import (
    PhysicsFidelityRequest,
    verify_text_fidelity_tool,
)

_COLLISION = (
    "Write a Singapore H2 Physics MCQ about a perfectly elastic head-on collision "
    "between unequal-mass carts. Require students to use relative speeds and momentum "
    "to decide the individual velocities after impact."
)
_APPROACH = (
    "Set an easy H2 Physics MCQ on a head-on elastic collision between trolleys of "
    "different masses. Ask for their relative speed of approach."
)
_FIELD = (
    "Write a Singapore H2 Physics MCQ with a displayed potential–position graph. "
    "Ask students to infer the signed electric field and identify a zero-field "
    "region from the trace."
)
_MOTION = (
    "Write a 2026 H2 Physics 9478 outcome 3(c) question that asks students to use "
    "a displayed velocity-time graph to infer both displacement and acceleration."
)
_SI_CONVERSION = (
    "I need an H2 Physics warm-up giving a measured quantity in prefixed units "
    "and asking for the equivalent SI value."
)
_TURNTABLE = (
    "Write a Singapore H2 Physics MCQ that uses a turntable to convert part of a "
    "revolution to radians and recognise the corresponding rim arc length."
)


class DecliningAuthor:
    provider, model = "scripted", "h2-task-test"

    def generation_settings(self):
        return {"mode": "scripted"}

    def generate(self, request):
        return PlannedGenerationResponse(
            proposal=H2CompactUnsupported(unsupported="outside_catalogue"),
            checks=[{"name": "physics_verify_item", "arguments": {}}],
        )


def _author(prompt, difficulty, *, num_distractors=3):
    domain = LegacyPhysicsDomain()
    request = PhysicsTemplateRequest(
        prompt=prompt, difficulty=difficulty, num_distractors=num_distractors
    )
    result = TemplateApplication(max_correction_attempts=0).author_template(
        request, domain=domain, provider=DecliningAuthor()
    )
    return domain, result


def _questions(prompt, difficulty, *, num_distractors=3):
    domain, result = _author(prompt, difficulty, num_distractors=num_distractors)
    assert result.status == "checked", result.reason
    artifact = result.artifact
    assert artifact.validation.whole_domain
    replay = type(artifact).model_validate_json(artifact.model_dump_json())
    questions = [domain.generate_question(replay, seed=seed) for seed in range(32)]
    assert len({q.question for q in questions}) > 1 or questions[0].stimulus is not None
    assert all(
        q.answer == q.choices[q.correct_index]
        and len(set(q.choices)) == num_distractors + 1
        for q in questions
    )
    return artifact, questions


def _pair(text):
    return tuple(Fraction(component.split()[0]) for component in text.split(", "))


@pytest.mark.parametrize("count", [1, 3, 10])
def test_si_warm_up_converts_the_displayed_measurement_exactly(count):
    artifact, questions = _questions(_SI_CONVERSION, "easy", num_distractors=count)
    assert artifact.template.item.family_id == "si_prefix_conversion"
    assert artifact.validation.examples_checked == 10
    prefixes = dict(
        zip("pnμmcdkMGT", (-12, -9, -6, -3, -2, -1, 3, 6, 9, 12), strict=True)
    )
    for question in questions:
        match = re.search(r"([\d.]+) ([pnμmcdkMGT])([A-Za-z]+)\b", question.question)
        assert match is not None
        value, prefix, unit = match.groups()
        expected = Fraction(value) * Fraction(10) ** prefixes[prefix]
        labels = [label.split() for label in question.choices]
        assert all(suffix == unit for _, suffix in labels)
        assert Fraction(question.answer.split()[0]) == expected
        assert sum(Fraction(number) == expected for number, _ in labels) == 1


@pytest.mark.parametrize("count", [2, 3, 10])
def test_turntable_requires_both_the_angle_and_the_rim_arc(count):
    artifact, questions = _questions(_TURNTABLE, "easy", num_distractors=count)
    assert artifact.template.item.family_id == "turntable_angle_and_arc"
    assert artifact.validation.examples_checked == 6
    fidelity = next(
        check
        for check in artifact.validation.evidence
        if check.check == "physics_verify_text_fidelity"
    )
    assert fidelity.details["verified_numeric_values"] is True
    for question in questions:
        radius, revolutions = map(
            Fraction, re.findall(r"\d+(?:\.\d+)?", question.question)
        )
        expected_angle = 2 * revolutions
        expected_arc = expected_angle * radius
        pairs = []
        for label in question.choices:
            angle, arc = label.split(", ")
            assert angle.endswith("π rad") and arc.endswith("π m")
            pairs.append(
                (
                    Fraction(angle.removesuffix("π rad")),
                    Fraction(arc.removesuffix("π m")),
                )
            )
        assert pairs[question.correct_index] == (expected_angle, expected_arc)
        assert pairs.count((expected_angle, expected_arc)) == 1
        assert any(a == expected_angle and s != expected_arc for a, s in pairs)
        assert any(a != expected_angle and s == expected_arc for a, s in pairs)


def test_turntable_needs_two_foils_to_require_both_coordinates():
    _, result = _author(_TURNTABLE, "easy", num_distractors=1)
    assert result.status == "needs_review"
    assert "at least two distractors" in result.reason


@pytest.mark.parametrize(
    ("prompt", "family_id"),
    [
        (
            "Set a 9478 outcome 1(b) MCQ where students convert a prefixed measurement "
            "to the corresponding unprefixed SI unit.",
            "si_prefix_conversion",
        ),
        (
            "Create an H2 Physics question on a laboratory turntable. Give its radius "
            "and a fraction of a revolution. Ask students to calculate the angular "
            "displacement in radians and the arc length travelled by a point on the rim"
            ".",
            "turntable_angle_and_arc",
        ),
    ],
)
def test_numeric_tasks_match_operation_paraphrases(prompt, family_id):
    artifact, _ = _questions(prompt, "easy")
    assert artifact.template.item.family_id == family_id


@pytest.mark.parametrize(
    ("prompt", "skill_id"),
    [
        (_SI_CONVERSION + " Use 4.7 µF as the reading.", "1b"),
        (_SI_CONVERSION + " The context must be a medical imaging scan.", "1b"),
        (_SI_CONVERSION + " Ask them to find its percentage uncertainty too.", "1b"),
        (_SI_CONVERSION + " Make the measured quantity a time interval.", "1b"),
        ("Write an H2 Physics MCQ converting 8.4 MHz to the unprefixed SI unit.", "1b"),
        (_SI_CONVERSION.replace("equivalent SI value", "value in SI base units"), "1b"),
        ("Write an H2 Physics MCQ converting an SI value to prefixed units.", "1b"),
        (_TURNTABLE + " Set the radius to one metre.", "7a"),
        (_TURNTABLE + " Use a vinyl record on the turntable.", "7a"),
        (_TURNTABLE + " Also ask how far a point moves in a straight line.", "7a"),
        (_TURNTABLE + " Use a diagram of the turntable.", "7a"),
        (_TURNTABLE.replace("and recognise", "without giving"), "7a"),
        (_TURNTABLE.replace("and recognise", "or recognise"), "7a"),
    ],
)
def test_numeric_authoring_does_not_substitute_unrequested_givens(prompt, skill_id):
    request = PhysicsTemplateRequest(prompt=prompt, difficulty="easy")
    proposal = H2StatementProposal(
        skill_id=skill_id, key=0, distractors=[1, 2, 4, 8, 3, 5]
    )
    with pytest.raises(UnsupportedAuthoringRequest):
        LegacyPhysicsDomain().build_candidate(request, proposal)


@pytest.mark.parametrize(
    ("prompt", "family_id", "mutation", "finding"),
    [
        (
            _SI_CONVERSION,
            "si_prefix_conversion",
            {"answer": "2.5e-13 V"},
            "keyed SI value",
        ),
        (
            _SI_CONVERSION,
            "si_prefix_conversion",
            {
                "question": (
                    "A measured voltage is 3.5 pV. What is the equivalent value in V?"
                )
            },
            "keyed SI value",
        ),
        (
            _TURNTABLE,
            "turntable_angle_and_arc",
            {"answer": "0.5π rad, 0.1π m"},
            "keyed pair",
        ),
    ],
)
def test_numeric_checks_fail_when_the_key_disagrees_with_the_stem(
    monkeypatch, prompt, family_id, mutation, finding
):
    family = TASK_FAMILIES[family_id]
    first, *others = family.cases
    cases = (first.model_copy(update=mutation), *others)
    monkeypatch.setitem(
        TASK_FAMILIES, family_id, family.model_copy(update={"cases": cases})
    )
    _, result = _author(prompt, "easy")
    assert result.artifact is None
    assert any(
        finding in row.message
        for execution in result.attempts[0].executions
        if execution.evidence is not None
        for row in execution.evidence.findings
    )


@pytest.mark.parametrize("count", [3, 4, 10])
def test_collision_requires_momentum_and_signed_separation(count):
    artifact, questions = _questions(_COLLISION, "hard", num_distractors=count)
    reviewed = LegacyPhysicsDomain().review_view(artifact)
    assert len(reviewed.case_previews) >= 3
    for question in questions:
        m_p, m_q, u_p, u_q = (
            Fraction(question.parameters[name]) for name in ("m_P", "m_Q", "u_P", "u_Q")
        )
        assert m_p != m_q and u_p > 0 > u_q
        assert "velocities" in question.question
        key = _pair(question.answer)
        momentum = m_p * u_p + m_q * u_q
        kinetic_energy_twice = m_p * u_p**2 + m_q * u_q**2

        def p(pair, mass_p=m_p, mass_q=m_q):
            a, b = pair
            return mass_p * a + mass_q * b

        def separation(pair):
            a, b = pair
            return b - a

        assert p(key) == momentum
        assert m_p * key[0] ** 2 + m_q * key[1] ** 2 == kinetic_energy_twice
        assert separation(key) == u_p - u_q
        wrong = [_pair(label) for label in question.choices if label != question.answer]
        assert any(
            p(pair) == momentum and separation(pair) != u_p - u_q for pair in wrong
        )
        assert any(
            separation(pair) == u_p - u_q and p(pair) != momentum for pair in wrong
        )
        if count >= 4:
            assert any(pair[0] == key[0] for pair in wrong)
            assert any(pair[1] == key[1] for pair in wrong)


def test_easy_control_requires_only_the_pre_collision_signed_difference():
    _, questions = _questions(_APPROACH, "easy")
    for question in questions:
        u_p = Fraction(question.parameters["u_P"])
        u_q = Fraction(question.parameters["u_Q"])
        assert "relative speed of approach" in question.question
        assert "velocities after" not in question.question
        assert Fraction(question.answer.split()[0]) == u_p - u_q


@pytest.mark.parametrize(
    "prompt",
    [
        "Create an H2 MCQ on equal-mass carts swapping velocities in a "
        "head-on elastic collision.",
        "Have H2 students measure the outgoing velocities of unequal-mass carts in an "
        "elastic head-on collision and upload their actual measurements.",
        "Use my attached H2 Physics velocity-time motion graph to find "
        "displacement and acceleration.",
        "Show a plot of gravitational potential versus position for H2 Physics, "
        "and ask students to infer the field from its gradient.",
    ],
)
def test_nearby_or_observation_requests_do_not_get_substituted(prompt):
    _, result = _author(prompt, "hard")
    assert result.status == "needs_review"


def test_field_choices_require_both_the_signed_slope_and_zero_interval():
    _, questions = _questions(_FIELD, "medium")
    for question in questions:
        points = question.stimulus.series[0].points
        intervals = {
            f"{a:g} < x/m < {b:g}": -(vb - va) / (b - a)
            for (a, va), (b, vb) in pairwise(points)
        }
        field, interval = question.answer.split("; ")
        first = next(iter(intervals.values()))
        assert Fraction(field.split()[0]) == first != 0
        assert intervals[interval] == 0
        wrong = [
            choice.split("; ")
            for choice in question.choices
            if choice != question.answer
        ]
        assert any(f == field and region != interval for f, region in wrong)
        assert any(f != field and region == interval for f, region in wrong)


def test_motion_choices_require_signed_area_and_local_acceleration():
    artifact, questions = _questions(_MOTION, "medium")
    fidelity = next(
        evidence
        for evidence in artifact.validation.evidence
        if evidence.check == "physics_verify_text_fidelity"
    )
    assert fidelity.details["fidelity_method"] == "pinned_native_renderer"
    assert fidelity.details["verified_graph_values"] is True
    for question in questions:
        coordinates = question.stimulus.series[0].points
        segments = list(pairwise(coordinates))
        expected_area = sum(
            (end - start) * (v_start + v_end) / 2
            for (start, v_start), (end, v_end) in segments
        )
        ((ta, va), (tb, vb)) = segments[-1]
        displacement, acceleration = _pair(question.answer)
        assert displacement == expected_area
        assert acceleration == (vb - va) / (tb - ta)
        wrong = [_pair(label) for label in question.choices if label != question.answer]
        assert any(a == displacement for a, _ in wrong)
        assert any(b == acceleration for _, b in wrong)


def test_matching_collision_overrides_the_adjacent_equal_mass_suggestion():
    domain = LegacyPhysicsDomain()
    request = PhysicsTemplateRequest(prompt=_COLLISION, difficulty="hard")
    proposal = H2StatementProposal(skill_id="6c", key=0, distractors=[1, 2, 4, 8, 3, 5])
    result = domain.build_candidate(request, proposal)
    assert result.item.family_id == "elastic_cart_velocities"
    assert (
        result.item
        == domain.build_candidate(
            request, H2CompactUnsupported(unsupported="outside_catalogue")
        ).item
    )


def test_external_graph_is_not_replaced_even_if_author_suggests_a_builtin():
    request = PhysicsTemplateRequest(
        prompt="Use my attached H2 Physics v–t graph to assess displacement.",
        difficulty="medium",
    )
    proposal = H2StatementProposal(skill_id="3c", key=0, distractors=[1, 2, 4, 8, 3, 5])
    with pytest.raises(UnsupportedAuthoringRequest, match="requested graph"):
        LegacyPhysicsDomain().build_candidate(request, proposal)


def test_three_choice_collision_still_requires_interacting_equations():
    artifact, questions = _questions(_COLLISION, "hard", num_distractors=2)
    evidence = next(
        check
        for check in artifact.validation.evidence
        if check.check == "physics_validate_options"
    )
    assert artifact.validation.examples_checked == len(
        evidence.details["contrast_choices"]
    )
    assert all(len(choices) == 2 for choices in evidence.details["contrast_choices"])
    assert len({q.answer for q in questions}) == 6


def test_historical_motion_or_request_varies_which_graph_operation_is_asked():
    _, questions = _questions(
        "Write an H2 Physics outcome 3(c) question with a displayed motion graph "
        "that students use to find displacement or acceleration.",
        "medium",
        num_distractors=10,
    )
    assert {q.answer.rsplit(" ", maxsplit=1)[-1] for q in questions} == {"m", "m/s²"}
    assert all(q.stimulus.y == "Velocity v / (m/s)" for q in questions)


def test_built_in_graph_is_available_for_the_teachers_students():
    request = PhysicsTemplateRequest(
        prompt="Create a question for my H2 Physics students with a velocity–time "
        "graph to assess displacement.",
        difficulty="medium",
    )
    proposal = H2CompactUnsupported(unsupported="outside_catalogue")
    result = LegacyPhysicsDomain().build_candidate(request, proposal)
    assert result.item.family_id == "motion_graph_displacement"


def test_one_dimensional_collision_phrasing_does_not_need_to_name_carts():
    request = PhysicsTemplateRequest(
        prompt="Make an H2 Physics MCQ with unequal masses in a one-dimensional "
        "elastic collision. Use the approach-to-separation relation and momentum "
        "to decide the individual outgoing velocities.",
        difficulty="hard",
    )
    adjacent = H2StatementProposal(skill_id="6c", key=0, distractors=[1, 2, 4, 8, 3, 5])
    item = LegacyPhysicsDomain().build_candidate(request, adjacent).item
    assert item.family_id == "elastic_cart_velocities"


def test_potential_gradient_only_prompt_asks_for_signed_field_without_zero_task():
    prompt = (
        "Make an H2 Physics MCQ with plotted electric potential versus distance "
        "and ask students to infer the electric field from its gradient."
    )
    artifact, questions = _questions(prompt, "medium", num_distractors=10)
    assert artifact.template.item.family_id == "potential_graph_gradient"
    for question in questions:
        points = question.stimulus.series[0].points
        (x0, v0), (x1, v1) = (tuple(map(Fraction, point)) for point in points[:2])
        assert Fraction(question.answer.split()[0]) == -(v1 - v0) / (x1 - x0)
        assert "zero" not in question.question
        assert all(choice.endswith(" V/m") for choice in question.choices)


def test_potential_gradient_and_vanishing_field_phrasing_keeps_both_actions():
    artifact, questions = _questions(
        "Draw up an H2 Physics MCQ with a displayed graph showing how electric "
        "potential changes with position. Ask students to infer the field from "
        "the slope and say where it vanishes.",
        "medium",
    )
    assert artifact.template.item.family_id == "potential_graph_signed_zero"
    assert all("zero" in question.question for question in questions)


@pytest.mark.parametrize(
    ("instruction", "unit"),
    [
        ("Ask for signed displacement, not acceleration.", "m"),
        ("Ask for signed acceleration rather than displacement.", "m/s²"),
        ("Ask for signed displacement. Do not ask students to find acceleration.", "m"),
    ],
)
def test_motion_graph_keeps_only_the_requested_quantity(instruction, unit):
    _, questions = _questions(
        f"Set an H2 Physics MCQ with a velocity–time graph. {instruction}",
        "medium",
    )
    for question in questions:
        values = [
            tuple(Fraction(str(value)) for value in point)
            for point in question.stimulus.series[0].points
        ]
        segments = list(pairwise(values))
        if unit == "m":
            assert "acceleration" not in question.question
            expected = sum((t1 - t0) * (v0 + v1) / 2 for (t0, v0), (t1, v1) in segments)
        else:
            assert "displacement" not in question.question
            ((t0, v0), (t1, v1)) = segments[-1]
            expected = (v1 - v0) / (t1 - t0)
        assert question.answer.endswith(f" {unit}")
        assert Fraction(question.answer.split()[0]) == expected


def test_motion_graph_not_only_instructions_keep_both_quantities():
    artifact, _ = _questions(
        "Set an H2 Physics MCQ with a velocity–time graph. Ask students to find "
        "not only acceleration but also signed displacement.",
        "medium",
    )
    assert artifact.template.item.family_id == "motion_graph_both"


@pytest.mark.parametrize(
    ("prompt", "skill"),
    [
        (
            "Make an H2 Physics velocity–time graph using points (0, 0), "
            "(2, 4), and (5, −2). Ask for signed displacement and acceleration.",
            "3c",
        ),
        (
            "Draw a potential–position graph in an H2 Physics MCQ from points "
            "[-2.5, 8], [0.5, 2], [3.5, 2]. Ask for the signed electric field "
            "and the zero-field interval.",
            "14f",
        ),
        (
            "H2 Physics outcome 3(c). Use a velocity–time graph. At time t = 2 s "
            "velocity is 4 m/s and at t = 7 s velocity is −3 m/s. "
            "Ask for acceleration.",
            "3c",
        ),
        (
            'Set an H2 Physics velocity–time graph question with points "0, 0", '
            '"2, 4" and "5, −2". Ask for signed displacement.',
            "3c",
        ),
        (
            "Use an H2 Physics velocity–time graph. Times are 0, 2 and 5. "
            "Velocities are 0, 4 and −2. Ask for signed displacement.",
            "3c",
        ),
    ],
)
def test_physics_cannot_replace_supplied_graph_values_with_builtin_data(prompt, skill):
    request = PhysicsTemplateRequest(prompt=prompt, difficulty="medium")
    adjacent = H2StatementProposal(
        skill_id=skill, key=0, distractors=[1, 2, 4, 8, 3, 5]
    )
    with pytest.raises(UnsupportedAuthoringRequest, match="graph uses fixed"):
        LegacyPhysicsDomain().build_candidate(request, adjacent)
    _, result = _author(prompt, "medium")
    assert result.status == "needs_review"
    assert result.artifact is None


@pytest.mark.parametrize(
    ("prompt", "family_id", "incorrect_answer"),
    [
        (_MOTION, "motion_graph_both", "+800 m, -900 m/s²"),
        (_FIELD, "potential_graph_signed_zero", "+100 V/m; 47 < x/m < 61"),
    ],
)
@pytest.mark.asyncio
async def test_native_fidelity_reads_the_graph_independently(
    monkeypatch, prompt, family_id, incorrect_answer
):
    request = PhysicsTemplateRequest(prompt=prompt, difficulty="medium")
    proposal = H2CompactUnsupported(unsupported="outside_catalogue")

    def reject_model():
        raise AssertionError("Native fidelity must use local computation")

    domain = LegacyPhysicsDomain()
    family = TASK_FAMILIES[family_id]
    correct = domain.build_candidate(request, proposal).item
    passed = await verify_text_fidelity_tool(
        PhysicsFidelityRequest(template=correct),
        provider_factory=reject_model,
        timeout_seconds=2.0,
    )
    assert passed.status == "passed"
    assert passed.details["fidelity_method"] == "pinned_native_renderer"
    assert passed.details["verified_graph_values"] is True

    changed = family.cases[0].model_copy(update={"answer": incorrect_answer})
    monkeypatch.setitem(
        TASK_FAMILIES,
        family_id,
        family.model_copy(update={"cases": (changed, *family.cases[1:])}),
    )
    newly_pinned = domain.build_candidate(request, proposal).item
    failed = await verify_text_fidelity_tool(
        PhysicsFidelityRequest(template=newly_pinned),
        provider_factory=reject_model,
        timeout_seconds=2.0,
    )
    assert failed.status == "failed"
    assert "plotted data" in failed.findings[0].message
