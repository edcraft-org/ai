"""Check the learner-visible Computing inputs against independent reference models."""

import ast
import re
from collections import Counter, deque

import pytest

from edcraft_validator.domains.h2.catalogue import (
    family_digest,
    family_for,
    variant_count,
)
from edcraft_validator.domains.h2.checks import verify
from edcraft_validator.domains.h2.schemas import Candidate


def _runs(stem):
    return [ast.literal_eval(line.split(": ", 1)[1]) for line in stem.splitlines()[1:3]]


def test_tagged_merge_trace_requires_a_checkpoint_and_the_following_writes():
    family = family_for("code", "1.2.merge-trace")
    for case in range(variant_count(family)):
        item = family.render(case)
        left, right = _runs(item.stem)
        checkpoint = int(re.search(r"after writing (\d+) records", item.stem)[1])
        assert set(key for key, _ in left) & set(key for key, _ in right)
        for _ in range(checkpoint):
            run = left if left[0][0] <= right[0][0] else right
            run.pop(0)
        heads = left[0][1], right[0][1]
        remaining = [tag for _, tag in sorted(left + right, key=lambda r: r[0])]
        expected = f"Heads {', '.join(heads)}; next {', '.join(remaining[:3])}"
        assert item.answer == expected
        assert item != family.render((case + 1) % variant_count(family))


def test_stable_merge_output_orders_all_records_and_keeps_both_sides_of_each_tie():
    family = family_for("code", "1.2.stable-merge-output")
    for case in range(variant_count(family)):
        item = family.render(case)
        left, right = _runs(item.stem)
        assert len(set(dict(left)) & set(dict(right))) >= 2
        tags = tuple(tag for _, tag in sorted(left + right, key=lambda r: r[0]))
        assert item.answer == ", ".join(tags)
        right_tie = tuple(item.distractors[0].split(", "))
        assert right_tie != tags and Counter(right_tie) == Counter(tags)
        stopped_comparing = tuple(item.distractors[1].split(", "))
        assert stopped_comparing != tags and Counter(stopped_comparing) == Counter(tags)
        keys_by_tag = {tag: key for key, tag in left + right}
        wrong_keys = [keys_by_tag[tag] for tag in stopped_comparing]
        assert wrong_keys != sorted(wrong_keys)


def test_numerical_merge_output_is_the_complete_sorted_sequence():
    family = family_for("code", "1.2.merge-output")
    for case in range(variant_count(family)):
        item = family.render(case)
        left, right = _runs(item.stem)
        assert item.answer == str(sorted(left + right))
    assert family.render(0).stem != family.render(1).stem


def test_circular_queue_processes_more_operations_after_a_wrap():
    family = family_for("code", "1.3.circular-queue-trace")
    for case in range(variant_count(family)):
        item = family.render(case)
        capacity, front, write = map(
            int,
            re.search(
                r"capacity (\d+); front (\d+); nextWrite (\d+)", item.stem
            ).groups(),
        )
        queue = deque(ast.literal_eval(item.stem.splitlines()[1].split(": ", 1)[1]))
        operations = re.findall(r"(?:Enqueue\((\d+)\)|Dequeue\(\))", item.stem)
        removed, rejected = [], []
        wraps = []
        for step, value in enumerate(operations):
            if value:
                if len(queue) == capacity:
                    rejected.append(int(value))
                    continue
                queue.append(int(value))
                write += 1
                if write == capacity:
                    wraps.append(step)
                    write = 0
            else:
                removed.append(queue.popleft())
                front += 1
                if front == capacity:
                    wraps.append(step)
                    front = 0
        assert rejected and min(wraps) < len(operations) - 2
        assert item.answer == (
            f"Rejected {rejected}; removed {removed}; "
            f"(front, nextWrite) = {(front, write)}; FIFO {list(queue)}"
        )
        assert item.distractors[0].startswith("Rejected [];")
        assert item.distractors[1].split("; FIFO ")[-1] == str(list(queue)[:-1])


@pytest.mark.parametrize(
    ("family_id", "difficulty"),
    [
        ("1.2.merge-tie-rule", "easy"),
        ("1.2.merge-step", "medium"),
        ("1.2.merge-output", "medium"),
        ("1.2.stable-merge-output", "hard"),
        ("1.2.merge-trace", "hard"),
        ("1.3.circular-queue-trace", "hard"),
    ],
)
def test_computing_families_have_fixed_candidate_slots_on_every_case(
    family_id, difficulty
):
    family = family_for("code", family_id)
    for case in range(variant_count(family)):
        item = family.render(case)
        assert len(item.distractors) >= 6
        assert len(set((item.answer, *item.distractors))) == len(item.distractors) + 1
    result = verify(
        Candidate(
            subject="code",
            family=family_id,
            template_id="test",
            difficulty=difficulty,
            required=3,
            example_answer=family.render(0).answer,
        )
    )
    assert result.status == "passed", result.findings
    assert len(result.details["selected_slots"]) == 3
    assert len(family_digest("code", family_id)) == 64
