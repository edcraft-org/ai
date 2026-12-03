"""Deterministically expand approved math templates into seeded questions.

Generation checks the exact parameter assignment inside the bounded math
worker, then renders the approved recipes without model, MCP or network calls.
"""

from __future__ import annotations

from fractions import Fraction
from typing import Literal, cast

import sympy
from pydantic import ValidationError

from edcraft_validator.domains.domain_support import CalculationReview, seeded_index
from edcraft_validator.domains.math.engine.contracts import (
    EngineUnknown,
    EngineUnsupported,
)
from edcraft_validator.domains.math.engine.reference import (
    DegenerateMathReference,
    MathReferenceProblem,
    MathReferenceResult,
    compute,
)
from edcraft_validator.domains.math.ir.compile import MathCompileError
from edcraft_validator.domains.math.ir.instantiate import (
    compile_distractor_value,
    display_sympy_value,
    fraction_text,
    render_goal_display,
    render_goal_display_latex,
    render_item_segments,
    render_item_text,
    sample_parameter_combinations,
)
from edcraft_validator.domains.math.ir.operations import MATH_OPERATIONS
from edcraft_validator.domains.math.ir.schema import (
    MathItemSpec,
    MathTemplateSpec,
    SymbolSpec,
)
from edcraft_validator.domains.math.math_schemas import (
    MathQuestionInstance,
    MathQuestionPreview,
    QuestionSegment,
    ValidatedMathTemplate,
)
from edcraft_validator.domains.math.math_types import (
    FORM_REQUIRED_GOALS,
    MAX_IR_VARIANTS,
)
from edcraft_validator.domains.math.validation.answers import (
    compile_answer_recipe,
    compile_reference_option,
    render_reference_form_option,
)
from edcraft_validator.domains.math.validation.distinct import same_value
from edcraft_validator.domains.math.validation.forms import requires_reference_form
from edcraft_validator.domains.math.validation.harness import validate_item
from edcraft_validator.domains.math.validation.isolation import (
    ValidationTimeout,
    run_isolated,
)
from edcraft_validator.validation.validation_contracts import (
    GenerationWorkerUnavailable,
)


class UnusableVariant(ValueError):
    """One parameter combination cannot yield a sound question."""


class UnverifiableReference(ValueError):
    """The calculation cannot be verified by changing the displayed values."""


def generate_math_question(
    validated: ValidatedMathTemplate, seed: int
) -> MathQuestionInstance:
    """Expand one approved template via a single isolated worker for the seed."""
    return _isolated_question(
        validated, seed, "generate_question", MathQuestionInstance
    )


def preview_math_question(
    validated: ValidatedMathTemplate, seed: int
) -> MathQuestionPreview:
    """Preview one checked seed inside the same bounded math worker."""
    return _isolated_question(validated, seed, "preview_question", MathQuestionPreview)


def _isolated_question[Question: MathQuestionInstance](
    validated: ValidatedMathTemplate,
    seed: int,
    operation: Literal["generate_question", "preview_question"],
    question_model: type[Question],
) -> Question:
    template = validated.template
    if template.item is None:
        raise ValueError("question generation requires a generic item template")
    try:
        response = run_isolated(
            {
                "operation": operation,
                "template": template.item.model_dump(mode="json"),
                "template_id": template.template_id,
                "artifact_id": validated.artifact_id,
                "seed": seed,
            }
        )
    except ValidationTimeout as exc:
        raise GenerationWorkerUnavailable(
            "Could not produce a checked question within the time budget"
        ) from exc
    except (OSError, RuntimeError, UnicodeError) as exc:
        raise GenerationWorkerUnavailable(
            "The math generation worker could not complete the check"
        ) from exc

    if response == {"status": "exhausted"}:
        raise ValueError("Could not produce a usable question from this template")
    if response.get("status") == "unverifiable" and isinstance(
        reason := response.get("reason"), str
    ):
        raise UnverifiableReference(reason)
    question = (
        response.get("question") if response.get("status") == "generated" else None
    )
    try:
        return question_model.model_validate(question)
    except ValidationError as exc:
        raise GenerationWorkerUnavailable(
            "The math generation worker returned an invalid result"
        ) from exc


def generate_ir_question_in_worker(
    template: MathTemplateSpec,
    *,
    template_id: str,
    artifact_id: str | None,
    seed: int,
    teacher_preview: bool = False,
) -> MathQuestionInstance | None:
    """Check and render the first usable assignment in the existing seeded order."""
    if template.body.answer_recipe is None:
        return None
    sample = sample_parameter_combinations(template, limit=MAX_IR_VARIANTS, seed=seed)
    combinations = sample.combinations
    if not combinations:
        return None

    start = seeded_index(template_id, seed, "parameter-combination", len(combinations))

    for offset in range(len(combinations)):
        values = combinations[(start + offset) % len(combinations)]
        try:
            return _build_ir_instance(
                template,
                template_id,
                artifact_id,
                seed,
                values,
                teacher_preview=teacher_preview,
            )
        except (MathCompileError, UnusableVariant):
            continue

    return None


def _build_ir_instance(
    template: MathTemplateSpec,
    template_id: str,
    artifact_id: str | None,
    seed: int,
    values: dict[str, Fraction],
    *,
    teacher_preview: bool,
) -> MathQuestionInstance:
    """Independently grade the concrete choices before rendering the authored values."""
    body = template.body
    recipe = body.answer_recipe
    if recipe is None:  # pragma: no cover - guarded by generate_ir_question_in_worker
        raise UnusableVariant("the template declares no answer recipe")
    if not body.distractors:
        raise UnusableVariant("the template declares no distractors")
    try:
        parameters: dict[str, int | str] = {
            name: fraction_text(value) for name, value in values.items()
        }
    except ValueError as exc:
        # Exact fractions may exceed Python's decimal integer display limit.
        raise UnusableVariant(
            "an exact parameter value is too large to display"
        ) from exc
    reference = _chain_reference(body, values)
    correctness = (
        validate_item(body, params=values, reference=reference)
        if reference is not None
        else validate_item(body, params=values)
    )
    if not correctness.passed:
        raise UnusableVariant("the answer or distractors failed correctness checks")
    if (
        body.goal.kind in FORM_REQUIRED_GOALS
        and not validate_item(body, params=values, aspect="form").passed
    ):
        raise UnusableVariant("the answer or distractors failed form checks")

    if requires_reference_form(body):
        answer, answer_latex = render_reference_form_option(body, recipe, values)
        displays = [
            render_reference_form_option(body, distractor, values)
            for distractor in body.distractors
        ]
        distractor_choices = [plain for plain, _ in displays]
        distractor_choices_latex = [latex for _, latex in displays]
    else:
        compiled = (
            reference.answer
            if reference is not None
            else compile_answer_recipe(recipe, body.symbols, values)
        )
        distractor_values = _compiled_distractors(body, values, compiled, reference)
        answer, distractor_choices = _render_choices(compiled, distractor_values)
        answer_latex, distractor_choices_latex = _render_choices_latex(
            compiled, distractor_values
        )
    if not answer:
        raise UnusableVariant("the answer recipe renders an empty answer")
    rendered_choices: list[str] = [answer]
    for display in distractor_choices:
        if not display or display in rendered_choices:
            raise UnusableVariant("distractor choices are not distinct")
        rendered_choices.append(display)

    choices = list(distractor_choices)
    correct_index = seeded_index(template_id, seed, "correct-index", len(choices) + 1)
    choices.insert(correct_index, answer)

    choices_latex = list(distractor_choices_latex)
    choices_latex.insert(correct_index, answer_latex)
    if len(set(choices_latex)) != len(choices_latex):
        raise UnusableVariant("distractor choices are not distinct when typeset")

    question = MathQuestionInstance(
        template_id=template_id,
        artifact_id=artifact_id,
        seed=seed,
        parameters=parameters,
        equation=render_goal_display(body, values),
        question=render_item_text(body, values),
        choices=choices,
        correct_index=correct_index,
        answer=answer,
        topic=template.topic,
        equation_latex=render_goal_display_latex(body, values),
        choices_latex=choices_latex,
        answer_latex=answer_latex,
        question_segments=[
            QuestionSegment(kind=cast(Literal["text", "math"], kind), value=value)
            for kind, value in render_item_segments(body, values)
        ],
    )
    if teacher_preview and reference is not None:
        return MathQuestionPreview(
            **question.model_dump(),
            calculation_review=_calculation_review(
                question, reference, body.symbols[0]
            ),
        )
    return question


def _compiled_distractors(
    body: MathItemSpec,
    values: dict[str, Fraction],
    key: object,
    reference: MathReferenceResult | None,
) -> list[object]:
    distractor_values: list[object] = []
    for distractor in body.distractors:
        if reference is None:
            value = compile_distractor_value(body, distractor, values)
            if any(same_value(value, other) for other in [key, *distractor_values]):
                raise UnusableVariant("distractor choices are not distinct")
        else:
            value = compile_reference_option(body, distractor, values)
            # Keep the old display for root-set distractors authored as one value.
            if isinstance(value, sympy.FiniteSet) and distractor.value is not None:
                value = next(iter(value))
        distractor_values.append(value)
    return distractor_values


def _chain_reference(
    body: MathItemSpec, values: dict[str, Fraction]
) -> MathReferenceResult | None:
    if body.goal.kind != "operation_chain":
        return None
    try:
        return compute(MathReferenceProblem.from_item(body), values)
    except DegenerateMathReference as exc:
        raise UnusableVariant(str(exc)) from exc
    except (EngineUnsupported, EngineUnknown, MathCompileError) as exc:
        raise UnverifiableReference(str(exc)) from exc


def _calculation_review(
    question: MathQuestionInstance, reference: MathReferenceResult, variable: SymbolSpec
) -> CalculationReview:
    assumptions = [f"{variable.name} is real."]
    if variable.positive:
        assumptions.append(f"{variable.name} > 0.")
    elif variable.nonzero:
        assumptions.append(f"{variable.name} ≠ 0.")
    operations = tuple(step.op for step in reference.steps)
    target = MATH_OPERATIONS[operations[-1]].label
    if operations == ("differentiate", "solve_real_zeros"):
        target = f"All {variable.name}-coordinates where the tangent is horizontal"
    steps = []
    for index, step in enumerate(reference.steps):
        label = MATH_OPERATIONS[step.op].label
        if step.point is not None:
            label = f"{label} {display_sympy_value(step.point)}"
        display = (
            question.answer
            if index == len(reference.steps) - 1 and step.op in {"factor", "expand"}
            else display_sympy_value(step.value)
        )
        steps.append(f"{label}: {display}")
    return CalculationReview(
        target=target,
        givens=[question.equation],
        assumptions=assumptions,
        steps=steps,
        answer=question.answer,
    )


def _render_choices(key: object, distractors: list[object]) -> tuple[str, list[str]]:
    """Render the key and distractors with one consistent set form.

    A one-element set and a plain scalar are both shown bare, so a lone root
    never stands out with braces. If that does not describe every choice and
    the key is a set, every choice is shown as a set and scalar distractors are
    wrapped as one-element sets. Other keys keep the existing rendering.
    """
    values = [key, *distractors]
    if all(_is_bare_choice(value) for value in values):
        rendered = [_render_bare_choice(value) for value in values]
    elif isinstance(key, sympy.FiniteSet) or key is sympy.EmptySet:
        rendered = [_render_set_choice(value) for value in values]
    else:
        rendered = [display_sympy_value(value).strip() for value in values]
    return rendered[0], rendered[1:]


def _is_bare_choice(value: object) -> bool:
    """Whether a choice is a scalar or a one-element set that can show bare."""
    if isinstance(value, sympy.FiniteSet):
        return len(value.args) == 1
    return not isinstance(value, sympy.Set)


def _render_bare_choice(value: object) -> str:
    """Render a scalar directly, or a one-element set as its element."""
    if isinstance(value, sympy.FiniteSet):
        return display_sympy_value(next(iter(value.args))).strip()
    return display_sympy_value(value).strip()


def _render_set_choice(value: object) -> str:
    """Render a set directly, or wrap a scalar as a one-element set."""
    if isinstance(value, sympy.FiniteSet) or value is sympy.EmptySet:
        return display_sympy_value(value).strip()
    return display_sympy_value(sympy.FiniteSet(value)).strip()


def _render_choices_latex(
    key: object, distractors: list[object]
) -> tuple[str, list[str]]:
    """Typeset the key and distractors with the same set rule as plain choices."""
    values = [key, *distractors]
    if all(_is_bare_choice(value) for value in values):
        rendered = [_render_bare_choice_latex(value) for value in values]
    elif isinstance(key, sympy.FiniteSet) or key is sympy.EmptySet:
        rendered = [_render_set_choice_latex(value) for value in values]
    else:
        rendered = [sympy.latex(value) for value in values]
    return rendered[0], rendered[1:]


def _render_bare_choice_latex(value: object) -> str:
    """Typeset a scalar directly, or a one-element set as its element."""
    if isinstance(value, sympy.FiniteSet):
        return sympy.latex(next(iter(value.args)))
    return sympy.latex(value)


def _render_set_choice_latex(value: object) -> str:
    """Typeset a set directly, or wrap a scalar as a one-element set."""
    if isinstance(value, sympy.FiniteSet) or value is sympy.EmptySet:
        return sympy.latex(value)
    return sympy.latex(sympy.FiniteSet(value))
