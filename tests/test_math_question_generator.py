"""Deterministic question-expansion tests for the math domain."""

from fractions import Fraction

import pytest
from math_helpers import (
    arithmetic_ir_template,
    checked_summary,
    factor_ir_template,
    ir_add,
    ir_candidate,
    ir_mul,
    ir_num,
    ir_param,
    ir_pow,
    ir_sub,
    ir_sym,
    linear_ir_template,
    quadratic_ir_template,
)
from pydantic import ValidationError

from edcraft_validator.domains.domain_support import seeded_index
from edcraft_validator.domains.math import question_generator
from edcraft_validator.domains.math.engine.contracts import EngineUnsupported
from edcraft_validator.domains.math.engine.reference import (
    DegenerateMathReference,
    MathReferenceProblem,
    MathReferenceResult,
)
from edcraft_validator.domains.math.ir.instantiate import (
    fraction_text,
    render_goal_display_latex,
)
from edcraft_validator.domains.math.ir.schema import (
    AnswerRecipe,
    Distractor,
    Goal,
    MathTemplateSpec,
    ParameterSpec,
    SymbolSpec,
    TextSpec,
)
from edcraft_validator.domains.math.math_domain import MathDomain
from edcraft_validator.domains.math.math_schemas import (
    MathQuestionInstance,
    MathValidationSummary,
    ValidatedMathTemplate,
)
from edcraft_validator.domains.math.math_types import MAX_IR_VARIANTS
from edcraft_validator.domains.math.question_generator import (
    generate_math_question,
)
from edcraft_validator.domains.math.validation.harness import validate_template
from edcraft_validator.domains.math.validation.isolation import (
    ValidationTimeout,
    ValidationWorkerError,
)
from edcraft_validator.domains.math.validation.worker import _run as run_worker
from edcraft_validator.validation.validation_contracts import (
    GenerationWorkerUnavailable,
    ValidationEvidence,
)


def validated(
    template: MathTemplateSpec,
    artifact_id: str = "artifact-1",
    *,
    max_variants: int = MAX_IR_VARIANTS,
) -> ValidatedMathTemplate:
    report = validate_template(template, max_variants=max_variants)
    assert report.report.status == "passed", report.report.findings
    return ValidatedMathTemplate(
        artifact_id=artifact_id,
        template=ir_candidate(template),
        validation=checked_summary(
            report,
            [
                ValidationEvidence(
                    check="math_verify_item_spec",
                    status="passed",
                )
            ],
        ),
    )


def unchecked_artifact(template) -> ValidatedMathTemplate:
    """Build a saved artifact with apparent evidence so generation must check it."""
    return ValidatedMathTemplate(
        artifact_id="artifact-1",
        template=ir_candidate(template),
        validation=MathValidationSummary(
            examples_checked=4,
            execution_calls=4,
            max_examples=4,
            max_execution_calls=16,
            timeout_seconds=15.0,
            seed=0,
            whole_domain=True,
            declared_domain_size=4,
            evidence=[
                ValidationEvidence(check="math_verify_item_spec", status="passed")
            ],
        ),
    )


def test_same_seed_produces_an_identical_instance() -> None:
    artifact = validated(quadratic_ir_template())

    first = generate_math_question(artifact, 7)
    second = generate_math_question(artifact, 7)

    assert first == second
    assert first.artifact_id == "artifact-1"
    assert first.requires_manual_review is True


def test_different_seeds_are_reproducible() -> None:
    artifact = validated(quadratic_ir_template())

    for seed in (0, 1, 2, 42, -7):
        assert generate_math_question(artifact, seed) == generate_math_question(
            artifact, seed
        )


def test_generated_instance_has_consistent_exact_fields() -> None:
    artifact = validated(quadratic_ir_template())

    instance = generate_math_question(artifact, 3)

    assert instance.template_id == artifact.template.template_id
    assert instance.topic == "school.quadratic"
    assert set(instance.parameters) == {"p", "q"}
    assert all(type(value) is str for value in instance.parameters.values())
    assert instance.choices[instance.correct_index] == instance.answer
    assert len(instance.choices) == len(set(instance.choices)) == 4
    assert instance.question.startswith("Solve ")
    assert instance.equation in instance.question


def test_generated_answers_match_the_declared_parameter_values() -> None:
    artifact = validated(quadratic_ir_template())

    instance = generate_math_question(artifact, 0)

    # x^2 - (p + q)x + p*q = 0 has exact integer roots p and q.
    roots = instance.answer.strip("{}").replace(" ", "").split(",")
    assert {instance.parameters["p"], instance.parameters["q"]} <= set(roots)


def test_generator_refuses_distractors_that_copy_the_key() -> None:
    template = quadratic_ir_template()
    body = template.body.model_copy(
        update={
            "distractors": [
                Distractor(
                    items=[ir_param("p"), ir_param("q")],
                    misconception="COPY_KEY",
                    reason="Reports the full root set as a wrong choice.",
                )
            ]
        },
        deep=True,
    )
    artifact = unchecked_artifact(
        MathTemplateSpec(
            topic=template.topic, parameters=template.parameters, body=body
        )
    )

    with pytest.raises(ValueError, match="Could not produce") as exhausted:
        generate_math_question(artifact, 0)
    assert not isinstance(exhausted.value, GenerationWorkerUnavailable)


def test_generator_refuses_templates_without_distractors() -> None:
    template = quadratic_ir_template()
    body = template.body.model_copy(update={"distractors": []}, deep=True)
    artifact = unchecked_artifact(
        MathTemplateSpec(
            topic=template.topic, parameters=template.parameters, body=body
        )
    )

    with pytest.raises(ValueError, match="Could not produce"):
        generate_math_question(artifact, 0)


def test_generator_refuses_distinct_symbols_that_typeset_identically() -> None:
    template = arithmetic_ir_template()
    names = ("x1", "x_1")
    template.body.symbols.extend(SymbolSpec(name=name) for name in names)
    template.body.distractors = [
        Distractor(value=ir_sym(name), misconception="SYMBOL_OPTION") for name in names
    ]
    artifact = validated(template)

    with pytest.raises(ValueError, match="Could not produce") as exhausted:
        generate_math_question(artifact, 0)
    assert not isinstance(exhausted.value, GenerationWorkerUnavailable)


def _expand_template(recipe, *, distractors=None):
    """Build one expand family over ``k`` so the recipe can be varied."""
    from edcraft_validator.domains.math.ir.schema import (
        Given,
        Goal,
        MathItemSpec,
        ParameterSpec,
        SymbolSpec,
        TextSpec,
    )

    body = MathItemSpec(
        topic="school.expand",
        symbols=[SymbolSpec(name="x")],
        givens=[Given(id="domain", kind="domain", symbol="x", domain="real")],
        goal=Goal(
            kind="expand",
            expr=ir_mul(
                ir_add(ir_sym("x"), ir_param("k")), ir_add(ir_sym("x"), ir_num(2))
            ),
        ),
        answer_recipe=recipe,
        distractors=distractors
        or [
            Distractor(
                value=ir_add(ir_pow(ir_sym("x"), ir_num(2)), ir_num(2)),
                misconception="MISSING_LINEAR_TERM",
                reason="Drops the linear term",
            )
        ],
        text=TextSpec(mode="symbolic", template="Expand the product."),
    )
    return MathTemplateSpec(
        topic=body.topic,
        parameters=[ParameterSpec(name="k", values=["1"])],
        body=body,
    )


def test_generator_emits_an_expand_answer_from_the_approved_recipe() -> None:
    expanded = AnswerRecipe(
        kind="expression",
        items=[
            ir_add(
                ir_pow(ir_sym("x"), ir_num(2)),
                ir_add(
                    ir_mul(ir_add(ir_param("k"), ir_num(2)), ir_sym("x")),
                    ir_mul(ir_param("k"), ir_num(2)),
                ),
            )
        ],
    )

    instance = generate_math_question(unchecked_artifact(_expand_template(expanded)), 1)

    assert instance.answer == "x^2 + 3*x + 2"
    assert instance.choices[instance.correct_index] == instance.answer
    assert set(instance.choices) == {"x^2 + 3*x + 2", "x^2 + 2"}


def test_generator_refuses_an_equivalent_answer_with_the_wrong_form() -> None:
    factored = AnswerRecipe(
        kind="expression",
        items=[
            ir_mul(ir_add(ir_sym("x"), ir_param("k")), ir_add(ir_sym("x"), ir_num(2)))
        ],
    )

    with pytest.raises(ValueError, match="Could not produce"):
        generate_math_question(unchecked_artifact(_expand_template(factored)), 0)


def test_generator_refuses_a_wrong_answer_recipe() -> None:
    wrong = AnswerRecipe(kind="set", items=[ir_add(ir_param("p"), ir_num(1000))])
    template = quadratic_ir_template()
    body = template.body.model_copy(update={"answer_recipe": wrong}, deep=True)

    artifact = unchecked_artifact(
        MathTemplateSpec(
            topic=template.topic, parameters=template.parameters, body=body
        )
    )

    with pytest.raises(ValueError, match="Could not produce"):
        generate_math_question(artifact, 0)


def test_generator_refuses_a_distractor_that_is_another_antiderivative() -> None:
    template = _expand_template(
        AnswerRecipe(kind="expression", items=[ir_pow(ir_sym("x"), ir_num(2))])
    )
    template.body.goal = Goal(
        kind="integral", expr=ir_mul(ir_num(2), ir_sym("x")), symbol="x"
    )
    template.body.text = TextSpec(
        mode="symbolic", template="Find an antiderivative of {expr}."
    )
    template.body.distractors = [
        Distractor(
            value=ir_add(ir_pow(ir_sym("x"), ir_num(2)), ir_param("k")),
            misconception="EXTRA_CONSTANT",
            reason="Adds a constant, yielding another mathematically valid answer.",
        )
    ]

    with pytest.raises(ValueError, match="Could not produce"):
        generate_math_question(unchecked_artifact(template), 0)


def test_generator_retries_a_seed_whose_first_assignment_has_a_wrong_key() -> None:
    template = arithmetic_ir_template()
    template.parameters = [
        ParameterSpec(name="a", values=["12", "23"]),
        ParameterSpec(name="b", values=["14"]),
    ]
    a, b = ir_param("a"), ir_param("b")
    template.body.answer_recipe = AnswerRecipe(
        kind="numeric", items=[ir_add(a, b, ir_sub(a, ir_num(12)))]
    )
    artifact = validated(template, max_variants=1)
    assert artifact.validation.examples_checked == 1
    assert not artifact.validation.whole_domain
    seed = next(
        seed
        for seed in range(100)
        if seeded_index(artifact.template.template_id, seed, "parameter-combination", 2)
        == 1
    )

    question = generate_math_question(artifact, seed)

    assert question.parameters == {"a": "12", "b": "14"}
    assert question.answer == "26"
    assert question == generate_math_question(artifact, seed)


def test_generator_retries_an_exact_value_that_exceeds_decimal_rendering() -> None:
    template = arithmetic_ir_template()
    template.parameters = [
        ParameterSpec(name="a", values=["12", "1e5000", "15"]),
        ParameterSpec(name="b", values=["14"]),
    ]
    artifact = validated(template, max_variants=1)
    seed = next(
        seed
        for seed in range(100)
        if seeded_index(artifact.template.template_id, seed, "parameter-combination", 3)
        == 1
    )

    question = generate_math_question(artifact, seed)

    assert question.parameters == {"a": "15", "b": "14"}
    assert question.answer == "29"


def test_generator_refuses_to_render_when_the_worker_times_out(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def timed_out(payload: dict[str, object]) -> dict:
        raise ValidationTimeout("math validation exceeded its time budget")

    monkeypatch.setattr(question_generator, "run_isolated", timed_out)
    artifact = unchecked_artifact(arithmetic_ir_template())

    with pytest.raises(GenerationWorkerUnavailable, match="within the time budget"):
        generate_math_question(artifact, 0)


@pytest.mark.parametrize("error", [OSError, ValidationWorkerError])
def test_generator_reports_a_worker_failure_as_unavailable(
    monkeypatch: pytest.MonkeyPatch, error: type[Exception]
) -> None:
    def failed_worker(payload: dict[str, object]) -> dict:
        raise error("math worker could not run")

    monkeypatch.setattr(question_generator, "run_isolated", failed_worker)

    with pytest.raises(GenerationWorkerUnavailable):
        generate_math_question(unchecked_artifact(arithmetic_ir_template()), 0)


@pytest.mark.parametrize("response", [{}, {"status": "generated", "question": {}}])
def test_generator_reports_a_malformed_worker_reply_as_unavailable(
    monkeypatch: pytest.MonkeyPatch, response: dict[str, object]
) -> None:
    monkeypatch.setattr(question_generator, "run_isolated", lambda payload: response)

    with pytest.raises(GenerationWorkerUnavailable):
        generate_math_question(unchecked_artifact(arithmetic_ir_template()), 0)


def test_single_root_solve_renders_choices_without_braces() -> None:
    artifact = validated(linear_ir_template())

    instance = generate_math_question(artifact, 0)

    assert all("{" not in choice and "}" not in choice for choice in instance.choices)
    a = Fraction(instance.parameters["a"])
    b = Fraction(instance.parameters["b"])
    c = Fraction(instance.parameters["c"])
    assert instance.answer == fraction_text((c - b) / a)
    assert instance.choices[instance.correct_index] == instance.answer


def test_multi_root_solve_renders_scalar_distractors_as_sets() -> None:
    artifact = validated(quadratic_ir_template())

    instance = generate_math_question(artifact, 0)

    assert all(
        choice.startswith("{") and choice.endswith("}") for choice in instance.choices
    )
    assert instance.choices[instance.correct_index] == instance.answer
    assert set(instance.answer.strip("{}").split(", ")) == set(
        instance.parameters.values()
    )
    for index, choice in enumerate(instance.choices):
        if index != instance.correct_index:
            assert "," not in choice


def test_generated_instance_carries_latex_fields() -> None:
    artifact = validated(quadratic_ir_template())

    instance = generate_math_question(artifact, 0)

    assert instance.equation_latex == "x^{2} + 5 x - 14 = 0"
    assert instance.choices_latex is not None
    assert len(instance.choices_latex) == len(instance.choices)
    assert instance.answer_latex is not None
    assert instance.choices_latex[instance.correct_index] == instance.answer_latex
    assert instance.question_segments is not None
    assert instance.question_segments
    text = "".join(
        segment.value
        for segment in instance.question_segments
        if segment.kind == "text"
    )
    assert "Solve" in text
    assert any(segment.kind == "math" for segment in instance.question_segments)


def test_legacy_teacher_preview_matches_the_classroom_question() -> None:
    artifact = validated(quadratic_ir_template())
    domain = MathDomain()

    preview = domain.preview_question(artifact, seed=3).model_dump(mode="json")
    classroom = domain.generate_question(artifact, seed=3).model_dump(mode="json")

    assert preview == classroom
    assert "calculation_review" not in classroom


def _horizontal_tangent_template() -> MathTemplateSpec:
    x = ir_sym("x")
    a = ir_param("a")
    cubic = ir_sub(ir_pow(x, ir_num(3)), ir_mul(ir_num(3), a, ir_pow(x, ir_num(2))))
    return MathTemplateSpec.model_validate(
        {
            "topic": "horizontal_tangents",
            "parameters": [{"name": "a", "values": ["1", "2"]}],
            "body": {
                "topic": "horizontal_tangents",
                "symbols": [{"name": "x", "domain": "real"}],
                "givens": [
                    {
                        "id": "domain_x",
                        "kind": "domain",
                        "symbol": "x",
                        "domain": "real",
                    }
                ],
                "goal": {
                    "kind": "operation_chain",
                    "expr": cubic.model_dump(mode="json"),
                    "symbol": "x",
                    "domain": "real",
                    "steps": [
                        {"id": "derivative", "op": "differentiate", "input": "expr"},
                        {
                            "id": "roots",
                            "op": "solve_real_zeros",
                            "input": "derivative",
                        },
                    ],
                    "target": "roots",
                },
                "text": {
                    "mode": "symbolic",
                    "template": "Find all real x where {expr} has horizontal tangents.",
                },
                "answer_recipe": {
                    "kind": "set",
                    "items": [
                        {"num": "0"},
                        ir_mul(ir_num(2), a).model_dump(mode="json"),
                    ],
                },
                "distractors": [
                    {"items": [{"num": "0"}], "misconception": "MISSING_ROOT"},
                    {
                        "items": [{"num": "0"}, {"param": "a"}],
                        "misconception": "WRONG_ROOT",
                    },
                ],
            },
        }
    )


def test_chain_preview_and_classroom_use_the_same_answer() -> None:
    artifact = validated(_horizontal_tangent_template())
    domain = MathDomain()
    template_id = artifact.template.template_id
    seeds = [
        next(
            seed
            for seed in range(100)
            if seeded_index(template_id, seed, "parameter-combination", 2) == index
        )
        for index in range(2)
    ]

    for coefficient, seed in enumerate(seeds, start=1):
        preview = domain.preview_question(artifact, seed=seed).model_dump(mode="json")
        classroom = domain.generate_question(artifact, seed=seed).model_dump(
            mode="json"
        )
        assert "calculation_review" not in classroom
        with pytest.raises(ValidationError, match="calculation_review"):
            MathQuestionInstance.model_validate(preview)
        calculation = preview.pop("calculation_review")
        assert preview == classroom
        assert classroom["parameters"]["a"] == str(coefficient)
        answer = f"{{0, {2 * coefficient}}}"
        assert classroom["answer"] == answer
        assert calculation["answer"] == answer
        assert calculation["steps"] == [
            f"Derivative: 3*x^2 - {6 * coefficient}*x",
            f"Real roots: {answer}",
        ]
        assert "horizontal tangent" in classroom["question"]
        assert "Derivative" not in classroom["question"]


@pytest.mark.parametrize(
    ("error", "retry"), [(DegenerateMathReference, True), (EngineUnsupported, False)]
)
def test_chain_worker_retries_only_degenerate_assignments(
    monkeypatch: pytest.MonkeyPatch, error: type[EngineUnsupported], retry: bool
) -> None:
    template = _horizontal_tangent_template()
    original = question_generator.compute
    assignments: list[dict[str, Fraction]] = []

    def compute_after_first_failure(
        problem: MathReferenceProblem, givens: dict[str, Fraction]
    ) -> MathReferenceResult:
        assignments.append(givens)
        if len(assignments) == 1:
            raise error("first concrete calculation failed")
        return original(problem, givens)

    monkeypatch.setattr(question_generator, "compute", compute_after_first_failure)
    result = run_worker(
        {
            "operation": "preview_question",
            "template": template.model_dump(mode="json"),
            "template_id": "horizontal-tangents",
            "artifact_id": "checked-tangents",
            "seed": 0,
        }
    )

    if retry:
        assert len(assignments) == 2 and assignments[0] != assignments[1]
        assert result["status"] == "generated"
        assert result["question"]["calculation_review"]["steps"]
    else:
        assert len(assignments) == 1
        assert result == {
            "status": "unverifiable",
            "reason": "first concrete calculation failed",
        }


def test_goal_display_latex_is_none_when_only_prose_is_available() -> None:
    instance = generate_math_question(validated(arithmetic_ir_template()), 0)

    assert instance.equation_latex is None
    segments = instance.question_segments
    assert segments is not None
    assert [segment.kind for segment in segments] == ["text", "math", "text"]
    assert "".join(segment.value for segment in segments) == instance.question

    body = arithmetic_ir_template().body
    unrelated = body.model_copy(
        update={
            "goal": Goal(kind="solve", symbol="a"),
            "text": TextSpec(mode="prose", template="Find the value of a."),
        }
    )

    assert render_goal_display_latex(unrelated) is None


def test_linear_solution_fraction_is_typeset_as_a_fraction() -> None:
    template = linear_ir_template()
    parameters = [
        template.parameters[0].model_copy(update={"values": ["2"]}),
        template.parameters[1].model_copy(update={"values": ["1"]}),
        template.parameters[2].model_copy(update={"values": ["10"]}),
    ]
    template = template.model_copy(update={"parameters": parameters})

    instance = generate_math_question(validated(template), 0)

    assert instance.answer == "9/2"
    assert instance.answer_latex == r"\frac{9}{2}"


def test_factor_latex_keeps_product_parentheses() -> None:
    artifact = validated(factor_ir_template())

    instance = generate_math_question(artifact, 0)

    assert instance.answer_latex is not None
    assert r"\left(" in instance.answer_latex
    assert instance.choices_latex is not None
    assert all(r"\left(" in choice for choice in instance.choices_latex)


def test_solve_choices_latex_follow_the_plain_set_rule() -> None:
    quadratic = generate_math_question(validated(quadratic_ir_template()), 0)
    linear = generate_math_question(validated(linear_ir_template()), 0)

    assert quadratic.choices_latex is not None
    assert len(quadratic.choices_latex) == len(quadratic.choices)
    assert all(
        choice.startswith(r"\left\{") and choice.endswith(r"\right\}")
        for choice in quadratic.choices_latex
    )
    assert linear.choices_latex is not None
    assert len(linear.choices_latex) == len(linear.choices)
    assert all(r"\left\{" not in choice for choice in linear.choices_latex)
    assert linear.answer_latex == linear.choices_latex[linear.correct_index]


def test_question_segments_rebuild_the_prompt() -> None:
    artifact = validated(linear_ir_template())

    instance = generate_math_question(artifact, 0)

    segments = instance.question_segments
    assert segments is not None
    maths = [segment.value for segment in segments if segment.kind == "math"]
    assert maths == [instance.equation_latex]
    assert instance.question == ("Solve " + instance.equation + " for x.")
    assert [segment.kind for segment in segments] == ["text", "math", "text"]
    assert segments[0].value == "Solve "
    assert segments[2].value == " for x."


def test_template_without_placeholders_yields_one_text_segment() -> None:
    expanded = AnswerRecipe(
        kind="expression",
        items=[
            ir_add(
                ir_pow(ir_sym("x"), ir_num(2)),
                ir_add(
                    ir_mul(ir_add(ir_param("k"), ir_num(2)), ir_sym("x")),
                    ir_mul(ir_param("k"), ir_num(2)),
                ),
            )
        ],
    )

    instance = generate_math_question(unchecked_artifact(_expand_template(expanded)), 0)

    assert instance.question_segments is not None
    assert len(instance.question_segments) == 1
    segment = instance.question_segments[0]
    assert segment.kind == "text"
    assert segment.value == "Expand the product."


def test_question_segments_keep_the_authored_operand_order() -> None:
    artifact = validated(arithmetic_ir_template())

    instance = generate_math_question(artifact, 0)

    assert instance.question_segments is not None
    maths = [
        segment.value
        for segment in instance.question_segments
        if segment.kind == "math"
    ]
    assert maths == [instance.equation.removeprefix("What is ").removesuffix("?")]


def test_prompt_shows_the_evaluated_expression_except_for_evaluate_goals() -> None:
    """A factor prompt must not reveal how the template built its coefficients."""
    from math_helpers import arithmetic_ir_template, factor_ir_template

    from edcraft_validator.domains.math.ir.instantiate import (
        render_item_segments,
        render_item_text,
        sample_parameter_combinations,
    )
    from edcraft_validator.domains.math.ir.schema import Expr

    template = factor_ir_template()
    # Author the expression from its roots, as models do: x^2 + (0 - (2 + 5))x + 2*5.
    roots_form = Expr.model_validate(
        {
            "op": "add",
            "args": [
                {"op": "pow", "args": [{"sym": "x"}, {"num": "2"}]},
                {
                    "op": "mul",
                    "args": [
                        {
                            "op": "sub",
                            "args": [
                                {"num": "0"},
                                {"op": "add", "args": [{"num": "2"}, {"num": "5"}]},
                            ],
                        },
                        {"sym": "x"},
                    ],
                },
                {"op": "mul", "args": [{"num": "2"}, {"num": "5"}]},
            ],
        }
    )
    body = template.body.model_copy(
        update={"goal": template.body.goal.model_copy(update={"expr": roots_form})}
    )
    values = sample_parameter_combinations(template, limit=1, seed=0).combinations[0]

    prompt = render_item_text(body, values)
    latex = "".join(value for _, value in render_item_segments(body, values))

    assert "x^2 - 7*x + 10" in prompt
    assert "2 + 5" not in prompt and "0 -" not in prompt
    assert "7 x" in latex and "2 + 5" not in latex

    arithmetic = arithmetic_ir_template()
    point = sample_parameter_combinations(arithmetic, limit=1, seed=0).combinations[0]
    assert render_item_text(arithmetic.body, point) == "What is 12 + 14?"


def test_simplify_prompt_keeps_the_authored_expression() -> None:
    """SymPy collects like terms on construction, which would show the answer."""
    from math_helpers import factor_ir_template

    from edcraft_validator.domains.math.ir.instantiate import (
        render_goal_display,
        render_goal_display_latex,
        render_item_segments,
        render_item_text,
        sample_parameter_combinations,
    )
    from edcraft_validator.domains.math.ir.schema import Expr

    template = factor_ir_template()
    like_terms = Expr.model_validate(
        {
            "op": "add",
            "args": [
                {"op": "mul", "args": [{"num": "3"}, {"sym": "x"}]},
                {"op": "mul", "args": [{"num": "2"}, {"sym": "x"}]},
            ],
        }
    )
    goal = template.body.goal.model_copy(
        update={"kind": "simplify", "expr": like_terms}
    )
    body = template.body.model_copy(update={"goal": goal})
    values = sample_parameter_combinations(template, limit=1, seed=0).combinations[0]

    prompt = render_item_text(body, values)
    latex = "".join(value for _, value in render_item_segments(body, values))

    assert "3*x + 2*x" in prompt and "5*x" not in prompt
    assert "5 x" not in latex
    assert render_goal_display(body, values) == "3*x + 2*x"
    display_latex = render_goal_display_latex(body, values)
    assert display_latex is not None and "5 x" not in display_latex


def test_simplify_prompt_folds_numeric_arithmetic_but_not_like_terms() -> None:
    """Coefficients built from roots must not show the roots."""
    from math_helpers import factor_ir_template

    from edcraft_validator.domains.math.ir.instantiate import (
        render_item_segments,
        render_item_text,
        sample_parameter_combinations,
    )
    from edcraft_validator.domains.math.ir.schema import Expr

    template = factor_ir_template()
    # x^2 - 1*(1 + 3)*x + 1*3 + 2*x - x, authored from the roots 1 and 3.
    built = Expr.model_validate(
        {
            "op": "add",
            "args": [
                {"op": "pow", "args": [{"sym": "x"}, {"num": "2"}]},
                {
                    "op": "mul",
                    "args": [
                        {"num": "-1"},
                        {"op": "add", "args": [{"num": "1"}, {"num": "3"}]},
                        {"sym": "x"},
                    ],
                },
                {"op": "mul", "args": [{"num": "1"}, {"num": "3"}]},
                {"op": "mul", "args": [{"num": "2"}, {"sym": "x"}]},
                {"op": "mul", "args": [{"num": "-1"}, {"sym": "x"}]},
            ],
        }
    )
    goal = template.body.goal.model_copy(update={"kind": "simplify", "expr": built})
    body = template.body.model_copy(update={"goal": goal})
    values = sample_parameter_combinations(template, limit=1, seed=0).combinations[0]

    prompt = render_item_text(body, values)
    latex = "".join(value for _, value in render_item_segments(body, values))

    assert "1 + 3" not in prompt and "1*3" not in prompt
    assert "4*x" in prompt and "+ 3" in prompt
    assert "2*x" in prompt
    assert "1 + 3" not in latex


def test_numeric_simplify_goal_is_not_folded_to_its_answer() -> None:
    from math_helpers import factor_ir_template

    from edcraft_validator.domains.math.ir.instantiate import (
        render_goal_display,
        sample_parameter_combinations,
    )
    from edcraft_validator.domains.math.ir.schema import Expr

    template = factor_ir_template()
    numeric = Expr.model_validate({"op": "add", "args": [{"num": "2"}, {"num": "3"}]})
    goal = template.body.goal.model_copy(update={"kind": "simplify", "expr": numeric})
    body = template.body.model_copy(update={"goal": goal})
    values = sample_parameter_combinations(template, limit=1, seed=0).combinations[0]

    assert render_goal_display(body, values) == "2 + 3"
