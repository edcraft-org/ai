"""Replay saved queue and stable-merge questions with their original semantics."""

import copy
import random
from typing import Any

from pydantic import TypeAdapter

from edcraft_validator.domains.code.code_types import ParameterValue
from edcraft_validator.domains.code.h2_trace_contracts import (
    CheckedTrace,
    MergeCheckpoint,
    MergeTie,
    QueueOutcomes,
    QueueState,
    TraceAnswer,
    TraceCandidate,
    TraceProposal,
    TraceRequirements,
)
from edcraft_validator.domains.code.h2_trace_operations import (
    ComputedTrace,
    compute_trace,
    display_answer,
)
from edcraft_validator.domains.code.safe_expressions import SafeExpression
from edcraft_validator.domains.domain_support import (
    ReviewCasePreview,
    ReviewTemplateView,
    build_review_view,
    seeded_index,
)
from edcraft_validator.domains.h2.schemas import ClosedModel, Question
from edcraft_validator.validation.distractor_pool import (
    OptionValue,
)
from edcraft_validator.validation.validation_contracts import ValidationFailure


class TraceQuestion(Question):
    parameters: dict[str, ParameterValue]


_ANSWER_TYPE = TypeAdapter(TraceAnswer)
_COMPOUND_ANSWERS = {
    QueueState: ("front", "size", "array"),
    QueueOutcomes: ("rejected", "removed", "front", "next_write", "fifo"),
    MergeCheckpoint: ("left_head", "right_head", "next_writes"),
    MergeTie: ("written", "advance"),
}


def _recipe_value(raw: Any, expected: TraceAnswer) -> TraceAnswer:
    fields = _COMPOUND_ANSWERS.get(type(expected))
    if fields is not None and isinstance(raw, list) and len(raw) == len(fields):
        record = dict(zip(fields, raw, strict=True))
        if isinstance(expected, MergeCheckpoint):
            for field in ("left_head", "right_head"):
                if record[field] == "-":
                    record[field] = None
        return type(expected).model_validate(record)
    return _ANSWER_TYPE.validate_python(raw, strict=True)


def _recipe_input(answer: TraceAnswer) -> Any:
    fields = _COMPOUND_ANSWERS.get(type(answer))
    if fields is None:
        return answer
    return [
        "-" if (value := getattr(answer, field)) is None else value for field in fields
    ]


def _option(value: TraceAnswer) -> OptionValue:
    semantic = value.model_dump() if isinstance(value, ClosedModel) else value
    return OptionValue(semantic, display_answer(value))


def _compatible(value: TraceAnswer, expected: TraceAnswer) -> bool:
    if type(value) is not type(expected):
        return False
    if isinstance(value, QueueState) and isinstance(expected, QueueState):
        return len(value.array) == len(expected.array)
    if isinstance(value, list) and isinstance(expected, list):
        return all(
            type(element) is type(expected[0] if expected else 0) for element in value
        )
    return True


class TraceRecipes:
    def __init__(self, item: TraceProposal):
        names = tuple(p.name for p in item.parameters)
        self.key = SafeExpression(item.proposed_answer, names)
        self.options = []
        for choice in item.distractors:
            try:
                recipe = SafeExpression(choice.expression, (*names, "answer"))
            except ValidationFailure:
                recipe = None
            self.options.append(recipe)

    def compute(
        self, candidate: TraceCandidate, inputs: dict[str, ParameterValue]
    ) -> tuple[ComputedTrace, list[OptionValue | None]]:
        trace = compute_trace(candidate.item, inputs)
        expected = trace.answer
        claim = _recipe_value(self.key.evaluate(inputs), expected)
        if not _compatible(claim, expected) or claim != expected:
            raise ValidationFailure(
                f"For {inputs}, the proposed recipe gives {display_answer(claim)!r} "
                f"and the visible trace yields {display_answer(expected)!r}.",
                code="TRACE_ANSWER_MISMATCH",
                field="proposed_answer",
            )
        _check_facts(candidate.requirements, trace.facts, inputs)
        choice_inputs = inputs | {"answer": _recipe_input(expected)}
        options = []
        for recipe in self.options:
            if recipe is None:
                options.append(None)
                continue
            try:
                value = _recipe_value(recipe.evaluate(choice_inputs), expected)
            except (ValueError, ValidationFailure):
                options.append(None)
            else:
                options.append(_option(value) if _compatible(value, expected) else None)
        return trace, options


def _check_facts(
    requirements: TraceRequirements, facts: dict[str, int], inputs: dict
) -> None:
    pointer_flags = (
        (requirements.front_wrap, "front"),
        (requirements.rear_wrap, "rear"),
        (requirements.write_wrap, "write"),
    )
    specific_wrap = any(required for required, _ in pointer_flags)
    for required, name, failure in (
        (requirements.front_wrap, "front_wrapped", "wrap the front index"),
        (requirements.rear_wrap, "rear_wrapped", "wrap the rear occupied index"),
        (requirements.write_wrap, "write_wrapped", "wrap the next write index"),
        (
            requirements.wrap and not specific_wrap,
            "wrapped",
            "exercise a successful wraparound",
        ),
        (
            requirements.remove_after_wrap and not specific_wrap,
            "removals_after_wrap",
            "successfully remove an item after wraparound",
        ),
        (
            requirements.reinsert_removed,
            "reinserted",
            "reinsert a previously removed item",
        ),
        (
            requirements.reinsert_at_rear,
            "reinserted_at_rear",
            "leave a reinserted item at the rear",
        ),
        (
            requirements.rejected_full,
            "rejected_enqueues",
            "attempt an enqueue on a full queue",
        ),
    ):
        if required and not facts.get(name):
            raise ValueError(f"For {inputs}, the queue operations must {failure}")
    if requirements.remove_after_wrap:
        for required, pointer in pointer_flags:
            if required and not facts.get(f"removals_after_{pointer}_wrap"):
                raise ValueError(
                    f"For {inputs}, remove an item after the {pointer} index wraps"
                )
    if facts.get("cross_run_tie_keys", 0) < requirements.ties:
        raise ValueError(
            f"For {inputs}, the merge must include {requirements.ties} "
            "distinct cross-run tie keys"
        )
    if requirements.writes and facts.get("write_count") != requirements.writes:
        raise ValueError(
            f"The checkpoint must ask for the next {requirements.writes} writes"
        )
    if requirements.checkpoint is not None and requirements.checkpoint != facts.get(
        "checkpoint"
    ):
        raise ValueError(
            f"The merge checkpoint must follow {requirements.checkpoint} writes"
        )


class SavedComputingTrace:
    """Read and replay checked artifacts saved with the retired trace format."""

    name = "code"
    validated_model = CheckedTrace
    question_model = TraceQuestion
    template_language = None

    def generate_question(self, validated: CheckedTrace, *, seed: int) -> TraceQuestion:
        template = validated.template
        item = template.item
        recipes = TraceRecipes(item)
        for attempt in range(32):
            inputs = {
                p.name: copy.deepcopy(
                    p.values[
                        seeded_index(
                            template.template_id,
                            seed,
                            f"{p.name}-{attempt}",
                            len(p.values),
                        )
                    ]
                )
                for p in item.parameters
            }
            try:
                trace, options = recipes.compute(template, inputs)
                key = _option(trace.answer)
                accepted = [options[i] for i in validated.selected_slots]
                if any(choice is None for choice in accepted):
                    continue
                choices = [key, *(choice for choice in accepted if choice is not None)]
                if len({choice.display for choice in choices}) != len(choices):
                    continue
            except (ValueError, ValidationFailure):
                continue
            order = [choice.display for choice in choices]
            random.Random(
                seeded_index(template.template_id, seed, "h2-trace-order", 2**32)
            ).shuffle(order)
            return TraceQuestion(
                template_id=template.template_id,
                artifact_id=validated.artifact_id,
                seed=seed,
                parameters=inputs,
                family=f"authored-{item.kind}",
                topic="Circular queue" if item.kind == "queue" else "Stable merge",
                question=trace.stem,
                answer=key.display,
                choices=order,
                correct_index=order.index(key.display),
            )
        raise ValueError(
            "No checked computing trace within the seeded generation budget"
        )

    def review_view(self, artifact: CheckedTrace) -> ReviewTemplateView | None:
        view = build_review_view(artifact, language=None)
        if view is None:
            return None
        questions = [
            self.generate_question(artifact, seed=seed) for seed in (0, 31, 847)
        ]
        return view.model_copy(
            update={
                "case_previews": [
                    ReviewCasePreview(
                        case_id=f"seed {question.seed}",
                        seed=question.seed,
                        outcome=question.topic,
                        question=question.question,
                        answer=question.answer,
                        choices=question.choices,
                    )
                    for question in questions
                ],
                "candidate": {
                    **view.candidate,
                    "authoring_mode": "Model-authored operation trace",
                    "scope": f"{questions[0].topic} · {artifact.template.item.target}",
                    "sample_question": questions[0].question,
                    "sample_choices": questions[0].choices,
                    "sample_answer": questions[0].answer,
                },
            }
        )
