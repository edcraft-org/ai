"""Independent checks of the task-specific H2 Physics renderers."""

from fractions import Fraction
from itertools import pairwise

import pytest

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.physics.h2_authoring import H2CompactUnsupported
from edcraft_validator.domains.physics.physics_domain import PhysicsDomain
from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateRequest
from edcraft_validator.llm.llm_contracts import PlannedGenerationResponse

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
    domain = PhysicsDomain()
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


@pytest.mark.parametrize("count", [3, 4, 10])
def test_collision_requires_momentum_and_signed_separation(count):
    artifact, questions = _questions(_COLLISION, "hard", num_distractors=count)
    reviewed = PhysicsDomain().review_view(artifact)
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
    _, questions = _questions(_MOTION, "medium")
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
