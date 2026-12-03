import pytest

from edcraft_validator.domains.h2.task_requirements import (
    RequirementSelection,
    TaskRequirement,
    compatible_cases,
    resolve_requirements,
    supported_requirements,
)
from edcraft_validator.validation.distractor_pool import (
    OptionValue,
    select_fixed_subset,
)


def test_requested_output_excludes_a_nearby_merge_rule():
    required = [
        TaskRequirement(value="complete_merged_run", wording="complete merged sequence")
    ]
    prompt = "Show both inputs and ask for the complete merged sequence."
    assert compatible_cases("1.2.merge-tie-rule", None, prompt, required) is False
    assert compatible_cases("1.2.merge-output", None, prompt, required) is True


def test_uncorroborated_or_misattributed_requirements_cannot_certify_a_case():
    required = [TaskRequirement(value="stable_ties", wording="equal keys")]
    with pytest.raises(ValueError, match="wording"):
        compatible_cases(
            "1.2.stable-merge-output", None, "Merge these integers.", required
        )
    assert "stable_ties" in supported_requirements(["1.2.stable-merge-output"])
    assert not compatible_cases(
        "6.4.variance-corrected-totals", None, "Use sample sums.", []
    )


def test_required_misconception_must_survive_property_testing():
    key = OptionValue(0, "0")
    options = [OptionValue(n, str(n)) for n in (1, 2, 3, 4, 5, 6)]
    assert select_fixed_subset([(key, options)], 3, required_slots=(4,)) == (0, 1, 4)
    with pytest.raises(ValueError, match="fixed set"):
        select_fixed_subset(
            [(key, [*options[:4], key, options[-1]])], 3, required_slots=(4,)
        )


def test_teacher_citations_are_resolved_by_the_application():
    from edcraft_validator.validation.distractor_pool import DistractorPoolError

    prompt = "Show a sample. Calculate the variance."
    selection = RequirementSelection(value="unbiased_variance", clause=1)
    assert (
        resolve_requirements(prompt, [selection])[0].wording
        == "Calculate the variance."
    )
    with pytest.raises(DistractorPoolError):
        resolve_requirements(prompt, [selection.model_copy(update={"clause": 9})])


def test_classroom_h2_routes_without_a_subject_name():
    from edcraft_validator.domains.domain_registry import create_domain
    from edcraft_validator.domains.h2.domain import H2Domain

    domain = create_domain("math")
    req = domain.request_model(
        prompt="My H2 class needs estimates from totals.", difficulty="medium"
    )
    assert not isinstance(domain.for_authoring(req), H2Domain)
    assert not isinstance(
        domain.for_authoring(
            req.model_copy(update={"prompt": "Make an H2 hypothesis-test item."})
        ),
        H2Domain,
    )
    assert (
        domain.for_authoring(req.model_copy(update={"prompt": "Find variable h2."}))
        is domain
    )


def test_boundary_predicates_have_different_truth_sets():
    import operator

    from edcraft_validator.domains.h2.code_families import boundary_predicate

    ops = {"<": operator.lt, "<=": operator.le, ">": operator.gt, ">=": operator.ge}

    def truth(expr, x):
        tokens = expr.split()
        first = ops[tokens[1]](x, int(tokens[2]))
        if len(tokens) == 3:
            return first
        second = ops[tokens[5]](x, int(tokens[6]))
        return (first and second) if tokens[3] == "and" else (first or second)

    for i in (0, 1, 30, 31, 998):
        item = boundary_predicate(i)
        tests = [n / 2 for n in range(-50, 80)]
        options = [item.answer, *item.distractors]
        assert len({tuple(truth(expr, x) for x in tests) for expr in options}) == 7


def test_student_submission_boundary_and_conjugate():
    from edcraft_validator.domains.h2.domain import requires_student_submission
    from edcraft_validator.domains.h2.math_families import cartesian_conjugate

    assert requires_student_submission("Execute the pupil’s uploaded program.")
    assert not requires_student_submission("Show a diagram and ask which program fits.")
    for seed in (0, 1, 21, 987):
        item = cartesian_conjugate(seed)
        z = complex(item.stem.split(" = ")[1].split(".")[0].replace("i", "j"))
        assert complex(item.answer.replace("i", "j")) == z.conjugate()
        assert len({item.answer, *item.distractors}) == 7


def test_traversal_example_requires_the_same_integers_in_the_same_order():
    from edcraft_validator.domains.h2.checks import matches_example
    from edcraft_validator.domains.h2.families import Item

    item = Item("Traverse the tree.", "(4, 2, 3)", ())
    assert matches_example("4, 2, 3", item, "exact_text", integer_traversal=True)
    assert not matches_example("4, 2, 3", item, "exact_text")
    for wrong in ("4, 3, 2", "4, 2, -3", "4, 2", "4, 2, 3, junk"):
        assert not matches_example(wrong, item, "exact_text", integer_traversal=True)


@pytest.mark.parametrize(
    ("family", "term", "task"),
    [
        (
            "4.1.cartesian-conjugate",
            "cartesian_conjugate",
            "Use the conjugate-root theorem.",
        ),
        ("1.2.merge-output", "complete_merged_run", "Ask for the next pair of heads."),
    ],
)
def test_clauses_about_format_cannot_ground_a_subject_requirement(family, term, task):
    with pytest.raises(ValueError, match="cited wording"):
        compatible_cases(
            family,
            None,
            task + " Print in black.",
            [TaskRequirement(value=term, wording="Print in black.")],
        )


def test_a_negated_clue_is_not_evidence_for_the_opposite_task():
    wording = "Do not use raw observations."
    with pytest.raises(ValueError, match="cited wording"):
        compatible_cases(
            "6.4.variance-raw-observations",
            None,
            wording,
            [TaskRequirement(value="raw_observations", wording=wording)],
        )
    assert not compatible_cases(
        "6.4.variance-corrected-totals",
        None,
        "Do not use 6.4.variance-corrected-totals.",
        [],
    )


@pytest.mark.parametrize(
    "clause",
    [
        "No raw observations should appear.",
        "Use any suitable input except raw observations.",
        "Unless raw observations are available, use summary totals.",
        "Students cannot use raw observations.",
    ],
)
def test_teacher_exclusions_do_not_support_an_authored_requirement(clause):
    prompt = f"Make an H2 Mathematics question. {clause}"
    required = resolve_requirements(
        prompt, [RequirementSelection(value="raw_observations", clause=1)]
    )
    with pytest.raises(ValueError, match="cited wording"):
        compatible_cases("6.4.variance-raw-observations", None, prompt, required)


@pytest.mark.parametrize(
    ("family", "term", "clause"),
    [
        (
            "6.4.variance-totals",
            "unbiased_variance",
            "The estimator should have no bias.",
        ),
        ("6.4.variance-totals", "unbiased_variance", "Estimate variance without bias."),
        (
            "6.4.variance-raw-observations",
            "raw_observations",
            "Not only raw observations but also the sample size should be shown.",
        ),
        (
            "6.4.variance-raw-observations",
            "raw_observations",
            "Use either summary totals or, if preferred, raw observations.",
        ),
        (
            "6.4.variance-raw-observations",
            "raw_observations",
            "No summary totals, use raw observations.",
        ),
    ],
)
def test_affirmative_evidence_survives_local_exclusions(family, term, clause):
    prompt = f"Make an H2 Mathematics question. {clause}"
    required = resolve_requirements(
        prompt, [RequirementSelection(value=term, clause=1)]
    )
    assert compatible_cases(family, None, prompt, required)
