import ast
import re
from collections import Counter, deque

import pytest

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.domain_modes import load_artifact
from edcraft_validator.domains.domain_registry import create_domain
from edcraft_validator.domains.h2.catalogue import (
    family_digest,
    family_for,
    variant_count,
)
from edcraft_validator.domains.h2.checks import CHECK_NAME, verify
from edcraft_validator.domains.h2.schemas import Candidate
from edcraft_validator.domains.h2.selection import offered_families
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server

FAMILY = "1.3.circular-queue-conditional"
LEGACY = "1.3.circular-queue-trace"
PROMPT = (
    "Create a hard H2 Computing trace: a circular queue wraps around, then an item "
    "is removed. Ask for the resulting queue state or which item will be removed next."
)


def _numbers(text):
    return [int(value) for value in re.findall(r"\d+", text)]


def _state(choice):
    front, size, *array = _numbers(choice)
    return (front, size), tuple(array)


def test_each_queue_variant_has_a_unique_key_and_two_necessary_state_components():
    family = family_for("code", FAMILY)
    seen_paths = set()
    for case in range(variant_count(family)):
        item = family.render(case)
        lines = item.stem.splitlines()
        initial = ast.literal_eval(lines[0].split(": ")[1])
        front, size = _numbers(lines[1])
        initial_writes = _numbers(lines[4])
        threshold, first, second = _numbers(lines[6])
        assert _numbers(lines[7]) == [second, first]
        assert lines[3] == "x = Dequeue()"
        assert lines[5] == "IF Peek() < x THEN Dequeue()"
        assert lines[8] == "Dequeue()"
        assert lines[-1].startswith("What is the resulting queue state")

        queue = deque(initial[front : front + size])
        x = queue.popleft()
        queue.extend(initial_writes)
        removed_early = queue[0] < x
        if removed_early:
            queue.popleft()
        first_branch = queue[0] < threshold
        order = (first, second) if first_branch else (second, first)
        queue.extend(order)
        queue.popleft()
        expected_front = (front + 2 + removed_early) % len(initial)
        seen_paths.add((removed_early, first_branch))

        # The conditional writes use slots on opposite sides of the wrap.
        assert front + size + len(initial_writes) == len(initial) - 1
        expected_array = initial.copy()
        expected_array[-3:-1] = initial_writes
        expected_array[-1], expected_array[0] = order
        assert list(queue) == [
            expected_array[(expected_front + i) % len(initial)]
            for i in range(len(queue))
        ]
        key = _state(item.answer)
        assert key == ((expected_front, len(queue)), tuple(expected_array))

        distractors = list(map(_state, item.distractors))
        assert len(set([key, *distractors])) == len(distractors) + 1
        wrong_meta = (
            (expected_front + (1 if not removed_early else -1)) % len(initial),
            len(queue) + (1 if removed_early else -1),
        )
        wrong_array = (order[0], *expected_array[1:-1], order[1])
        assert distractors[:3] == [
            (key[0], wrong_array),
            (wrong_meta, key[1]),
            (wrong_meta, wrong_array),
        ]
        assert all(Counter(array) == Counter(key[1]) for _, array in distractors)

        # The optional removal changes which branch the second condition takes.
        alternate_head = initial_writes[0 if removed_early else 1]
        assert (alternate_head < threshold) != first_branch

    assert len(seen_paths) == 4


def test_hard_queue_prompt_checks_and_replays_both_contrasts_in_normal_authoring():
    offered = offered_families("code", PROMPT)
    assert offered[0] == FAMILY and LEGACY not in offered
    family = family_for("code", FAMILY)

    class Provider:
        provider = "stub"
        model = "worked-example"

        def generate(self, request):
            return request.response_model.model_validate(
                {
                    "proposal": {
                        "family": FAMILY,
                        "example_answer": family.render(0).answer,
                        "task_requirements": [
                            {"value": "wraparound", "clause": 0},
                            {"value": "later_operation", "clause": 0},
                            {"value": "queue_state", "clause": 1},
                        ],
                    },
                    "checks": [{"name": CHECK_NAME, "arguments": {}}],
                }
            )

    domain = create_domain("code")
    request = domain.request_model(prompt=PROMPT, difficulty="hard")
    app = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server()),
        max_correction_attempts=0,
    )
    result = app.author_template(request, domain=domain, provider=Provider())
    assert result.status == "checked", (result.reason, result.attempts, result.failure)
    saved = load_artifact(domain, result.artifact.model_dump_json())
    assert saved.selected_slots == [0, 1, 2]
    question = app.generate_question(saved, domain=domain, seed=31)
    assert question == app.generate_question(saved, domain=domain, seed=31)
    key_metadata, key_array = _state(question.answer)
    visible_choices = list(map(_state, question.choices))
    assert sum(metadata == key_metadata for metadata, _ in visible_choices) == 2
    assert sum(array == key_array for _, array in visible_choices) == 2


@pytest.mark.parametrize(
    "output",
    [
        "Ask only which item will be removed next.",
        "Ask which item will be removed next.",
        "Ask for the next item to be dequeued only.",
        "Only ask students to identify which value would be removed next.",
        "Ask only for the final contents in FIFO order.",
        "Ask for the final queue state without asking for the front index.",
        "Ask which item gets dequeued next and nothing else.",
    ],
)
def test_explicitly_narrower_outputs_do_not_offer_the_compound_queue_families(output):
    prompt = f"Create a hard H2 Computing circular queue wraparound trace. {output}"
    offered = offered_families("code", prompt)
    assert FAMILY not in offered and LEGACY not in offered


def test_exclusive_queue_state_can_use_the_state_only_family():
    prompt = (
        "Create a hard H2 Computing circular queue trace. Ask only for the queue state."
    )
    offered = offered_families("code", prompt)
    assert FAMILY in offered and LEGACY not in offered


def test_queue_state_is_an_alternative_even_if_the_next_item_is_mentioned_first():
    prompt = (
        "Use a circular queue. Ask which item will be removed next "
        "or for the final queue state."
    )
    offered = offered_families("code", prompt)
    assert FAMILY in offered and LEGACY not in offered


def test_legacy_queue_trace_keeps_its_saved_digest():
    assert (
        family_digest("code", LEGACY)
        == "ba50f92090ed5243d3eef24db19883620be50e7612fa9442a15181f59861aa85"
    )


@pytest.mark.parametrize("required", [1, 2, 3, 10])
def test_queue_requires_all_three_contrasts_without_expanding_the_requested_count(
    required,
):
    item = family_for("code", FAMILY).render(0)
    result = verify(
        Candidate(
            subject="code",
            family=FAMILY,
            template_id="test",
            difficulty="hard",
            required=required,
            example_answer=item.answer,
        )
    )
    if required < 3:
        assert result.status == "failed"
        assert "Requested option count" in result.findings[0].message
    else:
        assert result.status == "passed", result.findings
        assert result.details["selected_slots"] == list(range(required))
