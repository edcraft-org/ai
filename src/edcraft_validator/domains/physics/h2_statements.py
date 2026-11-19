"""Select, verify and render reviewed Physics statement cases."""

from __future__ import annotations

from itertools import permutations

from edcraft_validator.domains.domain_support import build_template_id, seeded_index
from edcraft_validator.domains.physics.h2_statement_data import (
    ChoiceFamily,
    H2StatementProposal,
    H2StatementSpec,
    StatementCase,
    catalogue,
    requested_skill,
)
from edcraft_validator.domains.physics.physics_schemas import (
    PhysicsQuestionInstance,
    PhysicsTemplateCandidate,
    PhysicsTemplateRequest,
)
from edcraft_validator.domains.physics.physics_types import (
    PHYSICS_FIDELITY_TOOL,
    PHYSICS_ITEM_TOOL,
    PHYSICS_OPTIONS_TOOL,
    PHYSICS_TEXT_TOOL,
    PHYSICS_TOOL_VERSION,
)
from edcraft_validator.validation.check_contracts import ToolEvidence, ToolFinding
from edcraft_validator.validation.distractor_pool import (
    SURPLUS_RECIPES,
    DistractorPoolError,
    OptionValue,
    select_fixed_subset,
)

_ORDERS = tuple(permutations(range(4)))
_LABELS = "ABCD"


def key_mask(truth: list[bool], order: tuple[int, ...], *, ask_false: bool) -> int:
    return sum(
        1 << slot for slot, original in enumerate(order) if truth[original] != ask_false
    )


def labelled_mask(mask: int) -> str:
    labels = [label for index, label in enumerate(_LABELS) if mask & (1 << index)]
    if len(labels) == 4:
        return "All four statements"
    if not labels:
        return "None of the statements"
    return (
        " and ".join(labels)
        if len(labels) < 3
        else f"{', '.join(labels[:-1])} and {labels[-1]}"
    ) + " only"


def _family(spec: H2StatementSpec) -> ChoiceFamily:
    family = catalogue().get(spec.skill_id)
    if family is None:
        raise ValueError(f"Unsupported 9478 skill {spec.skill_id}")
    if spec.family_sha256 != family.fingerprint:
        raise ValueError("The checked statement case no longer matches its fingerprint")
    return family


def _options(
    case: StatementCase,
    masks: list[int],
    order: tuple[int, ...] = _ORDERS[0],
    *,
    ask_false: bool,
) -> tuple[OptionValue, list[OptionValue]]:
    correct = key_mask(
        [row.valid for row in case.statements], order, ask_false=ask_false
    )
    key = OptionValue(correct, labelled_mask(correct))
    return key, [
        OptionValue(correct ^ mask, labelled_mask(correct ^ mask)) for mask in masks
    ]


def build_statement_candidate(
    request: PhysicsTemplateRequest, proposal: H2StatementProposal
) -> PhysicsTemplateCandidate:
    expected = requested_skill(request.prompt)
    if expected is not None and proposal.skill_id != expected:
        raise DistractorPoolError(f"Use the requested 9478 skill {expected}")
    family = catalogue().get(proposal.skill_id)
    if family is None:
        raise DistractorPoolError(f"Unsupported 9478 skill {proposal.skill_id}")
    if proposal.key != 0:
        raise DistractorPoolError(
            "PHYSICS_ANSWER_MISMATCH: use the verified truth pattern"
        )
    required = request.num_distractors
    masks = proposal.distractors
    if len(masks) != required + SURPLUS_RECIPES:
        raise DistractorPoolError(
            f"Author exactly {required + SURPLUS_RECIPES} statement distractor masks"
        )
    selected = select_fixed_subset(
        (
            _options(case, masks, ask_false=polarity)
            for case in family.cases
            for polarity in (False, True)
        ),
        required,
    )
    spec = H2StatementSpec.model_validate(
        {
            "schema_version": "physics-h2-statements/1.0",
            "skill_id": proposal.skill_id,
            "family_sha256": family.fingerprint,
            "body": {
                "key": proposal.key,
                "distractors": [masks[index] for index in selected],
            },
        }
    )
    return PhysicsTemplateCandidate(
        template_id=build_template_id("physics", request, proposal),
        difficulty=request.difficulty,
        item=spec,
    )


def _checked_body(spec: H2StatementSpec) -> ChoiceFamily:
    family = _family(spec)
    if spec.body.key != 0:
        raise ValueError("The answer must use the verified statement truth pattern")
    masks = spec.body.distractors
    if len(set(masks)) != len(masks) or 0 in masks:
        raise ValueError("Each distractor needs a distinct nonzero statement mask")
    return family


def verify_statement(spec: H2StatementSpec, tool: str) -> ToolEvidence:
    findings = []
    family = None
    checked = 0
    try:
        family = _family(spec)
        if tool == PHYSICS_ITEM_TOOL and spec.body.key != 0:
            raise ValueError("The answer must use the verified statement truth pattern")
        if tool == PHYSICS_OPTIONS_TOOL:
            _checked_body(spec)
        for case in family.cases:
            for order in _ORDERS:
                for polarity in (False, True):
                    key, choices = _options(
                        case, spec.body.distractors, order, ask_false=polarity
                    )
                    if (
                        tool == PHYSICS_OPTIONS_TOOL
                        and len({key.display, *(item.display for item in choices)})
                        != len(choices) + 1
                    ):
                        raise ValueError(
                            "The displayed choice set contains a collision"
                        )
                    if tool in (PHYSICS_TEXT_TOOL, PHYSICS_FIDELITY_TOOL):
                        stem = statement_stem(case, order, ask_false=polarity)
                        context, *statements, task = stem.split("\n\n")
                        if (
                            context != case.context
                            or [line[3:] for line in statements]
                            != [case.statements[i].text for i in order]
                            or [line[:3] for line in statements]
                            != [f"{letter}. " for letter in _LABELS]
                            or task
                            != (
                                "Which listed statements are incorrect?"
                                if polarity
                                else "Which listed statements are correct?"
                            )
                        ):
                            raise ValueError(
                                "Rendered text differs from the reviewed case"
                            )
                    checked += 1
    except ValueError as error:
        findings.append(ToolFinding(code="H2_STATEMENT_INVALID", message=str(error)))
    size = len(family.cases) * len(_ORDERS) * 2 if family is not None else 0
    return ToolEvidence(
        tool=tool,
        version=PHYSICS_TOOL_VERSION,
        status="failed" if findings else "passed",
        findings=findings,
        details={
            "checking_mode": "property_based",
            "examples_checked": checked,
            "execution_calls": checked,
            "max_examples": max(1, size),
            "max_execution_calls": max(1, size),
            "timeout_seconds": 1.0,
            "seed": 0,
            "whole_domain": not findings,
            "declared_domain_size": size,
            "skill_id": spec.skill_id,
            "stimulus_kinds": sorted(
                {case.stimulus.kind for case in family.cases if case.stimulus}
                if family
                else set()
            ),
        },
    )


def statement_stem(
    case: StatementCase, order: tuple[int, ...], *, ask_false: bool
) -> str:
    terms = "incorrect" if ask_false else "correct"
    lines = [
        case.context,
        *(
            f"{label}. {case.statements[i].text}"
            for label, i in zip(_LABELS, order, strict=True)
        ),
    ]
    return "\n\n".join([*lines, f"Which listed statements are {terms}?"])


def roll_question(
    spec: H2StatementSpec, *, template_id: str, artifact_id: str | None, seed: int
) -> PhysicsQuestionInstance:
    family = _checked_body(spec)
    case = family.cases[
        seeded_index(template_id, seed, "statement-case", len(family.cases))
    ]
    order = _ORDERS[seeded_index(template_id, seed, "statement-order", len(_ORDERS))]
    ask_false = bool(seeded_index(template_id, seed, "statement-polarity", 2))
    correct = key_mask(
        [row.valid for row in case.statements], order, ask_false=ask_false
    )
    choices = [labelled_mask(correct ^ mask) for mask in spec.body.distractors]
    answer = labelled_mask(correct)
    index = seeded_index(template_id, seed, "correct-index", len(choices) + 1)
    choices.insert(index, answer)
    return PhysicsQuestionInstance(
        template_id=template_id,
        artifact_id=artifact_id,
        seed=seed,
        parameters={},
        question=statement_stem(case, order, ask_false=ask_false),
        choices=choices,
        answer=answer,
        correct_index=index,
        target="h2_statement_set",
        unit="",
        topic=f"h2.syllabus_9478.skill_{spec.skill_id}",
        assumptions=[],
        stimulus=case.stimulus,
    )
