"""Check exact answers and the choices tied to the decisions in each item."""

import re
from fractions import Fraction

import pytest
from hypothesis import example, given, settings
from hypothesis import strategies as st

from edcraft_validator.domains.h2.catalogue import family_digest, family_for
from edcraft_validator.domains.h2.checks import verify
from edcraft_validator.domains.h2.domain import H2Domain
from edcraft_validator.domains.h2.schemas import Candidate, CheckedTemplate
from edcraft_validator.domains.h2.variance_families import REQUIRED_CONTRASTS

RAW = "6.4.variance-raw-observations"
TOTALS = "6.4.variance-totals"
SHIFTED = "6.4.variance-shifted-totals"
CODED = "6.4.variance-coded-totals"
CORRECTED = "6.4.variance-corrected-totals"
COMBINED = "6.4.variance-combined-shifted-totals"


@pytest.mark.parametrize(
    "number,key,contrast_values",
    [
        (RAW, "42", ("147/4", "11544/7")),
        (TOTALS, "42", ("147/4", "11544/7")),
        (SHIFTED, "42", ("72", "147/4", "744/7")),
        (CODED, "42", ("21", "147/4", "744/7")),
        (CORRECTED, "32", ("352/7", "166/7", "16")),
        (COMBINED, "3659/132", ("1043/132", "1978/385", "3659/144")),
    ],
)
def test_worked_examples_qualify_their_single_decision_contrasts(
    number, key, contrast_values
):
    family = family_for("math", number)
    item = family.render(0)
    assert item.answer == key
    assert item.distractors[: len(contrast_values)] == contrast_values
    candidate = Candidate(
        subject="math",
        family=number,
        template_id="variance-worked-example",
        difficulty="hard" if number in {CORRECTED, COMBINED} else "medium",
        required=3,
        example_answer=key,
    )
    evidence = verify(candidate)
    assert evidence.status == "passed", evidence.findings
    assert evidence.details["selected_slots"] == [0, 1, 2]
    assert tuple(slot for slot, _ in REQUIRED_CONTRASTS[number]) == tuple(
        range(len(contrast_values))
    )
    assert evidence.details["declared_domain_size"] == 1024
    assert (
        16
        <= evidence.details["examples_checked"]
        <= evidence.details["max_examples"]
        == 32
    )
    assert verify(candidate.model_copy(update={"example_answer": "0"})).status == (
        "failed"
    )


def _unbiased_variance(n, total, square_total):
    return Fraction(n * square_total - total * total, n * (n - 1))


@pytest.mark.parametrize("number", [RAW, TOTALS, SHIFTED, CODED, CORRECTED, COMBINED])
@given(index=st.integers(0, 1023))
@example(index=0)
@example(index=1023)
@settings(max_examples=32, derandomize=True)
def test_displayed_givens_determine_the_exact_key_and_distinct_choices(number, index):
    item = family_for("math", number).render(index)
    text = item.stem
    assert text.endswith(
        "Find the exact unbiased estimate of the population variance of x."
    )
    if number == RAW:
        values = tuple(map(int, re.search(r"x are (.+?)\.", text)[1].split(", ")))
        expected = _unbiased_variance(
            len(values), sum(values), sum(x * x for x in values)
        )
    elif number == COMBINED:
        raw_totals = []
        for n, origin, total, square_total in re.findall(
            r"(\d+) observations with reference value (\d+) give "
            r"Σ\(x − \d+\) = (\d+) and Σ\(x − \d+\)² = (\d+)",
            text,
        ):
            n, origin, total, square_total = map(int, (n, origin, total, square_total))
            raw_totals.append(
                (
                    n,
                    total + n * origin,
                    square_total + 2 * origin * total + n * origin**2,
                )
            )
        assert len(raw_totals) == 2
        expected = _unbiased_variance(*map(sum, zip(*raw_totals, strict=True)))
    else:
        n = int(re.search(r"sample of (\d+) observations", text)[1])
        notation = r"Σ\(x − \d+\)" if number == SHIFTED else r"Σ[xy]"
        total, square_total = map(int, re.findall(rf"{notation}²? = (-?\d+)", text))
        scale = 1
        if number in {CODED, CORRECTED}:
            origin, scale = map(
                int, re.search(r"y = \(x − (\d+)\)/(\d+)", text).groups()
            )
        if number == CORRECTED:
            recorded, corrected = map(
                int,
                re.search(r"recorded as x = (\d+) should be x = (\d+)", text).groups(),
            )
            old, new = ((x - origin) // scale for x in (recorded, corrected))
            total += new - old
            square_total += new**2 - old**2
        expected = _unbiased_variance(n, total, square_total) * scale**2
    assert Fraction(item.answer) == expected
    options = tuple(map(Fraction, item.distractors))
    assert len(options) == 6
    assert len(set((expected, *options))) == 7
    assert min(options) > 0


@pytest.mark.parametrize("number", [RAW, TOTALS, SHIFTED, CODED, CORRECTED, COMBINED])
def test_saved_renderers_replay_distinct_previews_with_the_checked_choices(number):
    domain = H2Domain("math")
    family = family_for("math", number)
    candidate = Candidate(
        subject="math",
        family=number,
        template_id="variance-preview-example",
        difficulty="hard" if number in {CORRECTED, COMBINED} else "medium",
        required=3,
        example_answer=family.render(0).answer,
    )
    checked = domain.finalize_checked_template(
        candidate, [verify(candidate)], advisory_checks=frozenset()
    )
    saved = CheckedTemplate.model_validate_json(checked.model_dump_json())
    assert saved.family_sha256 == family_digest("math", number)
    previews = [domain.generate_question(saved, seed=seed) for seed in range(5)]
    assert len({preview.question for preview in previews}) == 5
    for preview in previews:
        item = family.render(preview.parameters["case"])
        assert preview.question == item.stem
        assert preview.answer == item.answer == preview.choices[preview.correct_index]
        assert set(preview.choices) == {item.answer, *item.distractors[:3]}
