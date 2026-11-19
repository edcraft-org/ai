"""Check quoted author interpretations against capabilities of trusted task variants."""

import re

from pydantic import Field

from edcraft_validator.domains.h2.schemas import ClosedModel, Proposal
from edcraft_validator.validation.distractor_pool import DistractorPoolError


class TaskRequirement(ClosedModel):
    value: str = Field(min_length=1, max_length=64)
    wording: str = Field(min_length=1, max_length=300)


class RequirementSelection(ClosedModel):
    value: str = Field(min_length=1, max_length=64)
    clause: int = Field(ge=0, description="Zero-based teacher clause number.")


class AuthoredProposal(Proposal):
    task_requirements: list[RequirementSelection] = Field(
        default_factory=list, max_length=16
    )


def teacher_clauses(prompt: str) -> list[str]:
    return [
        chunk.strip()
        for chunk in re.split(r"(?<=[.!?;])\s+|\n+", prompt)
        if chunk.strip()
    ]


def resolve_requirements(
    prompt: str, selections: list[RequirementSelection]
) -> list[TaskRequirement]:
    clauses = teacher_clauses(prompt)
    if any(s.clause >= len(clauses) for s in selections):
        raise DistractorPoolError("Use the numbered clauses in the teacher request.")
    return [
        TaskRequirement(value=s.value, wording=clauses[s.clause]) for s in selections
    ]


# Each entry describes a complete family, or an individual legacy case below.
# A capability absent from the entry cannot be asserted by the author.
FAMILY_TASKS = {
    "4.1.cartesian-conjugate": {"cartesian_conjugate"},
    "1.3.preorder": {"preorder_traversal"},
    "6.4.variance-totals": {"summary_totals", "unbiased_variance"},
    "6.4.variance-raw-observations": {"raw_observations", "unbiased_variance"},
    "6.4.variance-shifted-totals": {
        "summary_totals",
        "shifted_origin",
        "unbiased_variance",
    },
    "6.4.variance-coded-totals": {
        "summary_totals",
        "affine_scale",
        "unbiased_variance",
    },
    "6.4.variance-corrected-totals": {
        "summary_totals",
        "affine_scale",
        "recording_error",
        "unbiased_variance",
    },
    "6.4.variance-combined-shifted-totals": {
        "summary_totals",
        "shifted_origin",
        "two_groups",
        "unbiased_variance",
    },
    "2.4.boundary-predicate": {"boolean_predicate"},
    "1.2.merge-output": {"concrete_runs", "complete_merged_run"},
    "1.2.stable-merge-output": {
        "concrete_runs",
        "complete_merged_run",
        "stable_ties",
        "record_identities",
    },
    "1.2.merge-tie-rule": {"tie_rule", "stable_ties"},
    "1.2.merge-step": {"concrete_runs", "next_heads"},
    "1.2.merge-trace": {
        "concrete_runs",
        "next_heads",
        "next_writes",
        "stable_ties",
        "record_identities",
    },
    "1.3.circular-queue-trace": {"wraparound", "queue_state", "later_operation"},
}
CASE_TASKS = {
    "4.1.conjugation": ({"cartesian_conjugate"}, {"conjugate_root"}),
    "6.4.unbiased-estimates": (
        {"summary_totals", "mean_and_variance"},
        {"summary_totals", "shifted_origin", "mean_and_variance"},
        {"raw_observations", "mean_and_variance"},
    ),
    "1.2.merge-sort": ({"concrete_runs", "next_heads"}, {"stable_ties", "tie_rule"}),
    "2.4.range-check": ({"invalid_values"}, {"boolean_predicate"}),
}
# Extra conditions change the teacher's task and need affirmative evidence.
EXTRA_CONDITIONS = {"recording_error", "two_groups"}


def supported_requirements(offered: tuple[str, ...] | list[str]) -> list[str]:
    return sorted(
        set().union(
            *(
                tasks
                for family in offered
                for tasks in (
                    FAMILY_TASKS.get(family, set()),
                    *CASE_TASKS.get(family, ()),
                )
            )
        )
    )


def compatible_cases(
    family: str,
    cases: list[int] | None,
    prompt: str,
    requirements: list[TaskRequirement],
) -> bool:
    terms = {r.value for r in requirements}

    def normalize(s: str) -> str:
        return " ".join(s.casefold().split())

    if any(normalize(r.wording) not in normalize(prompt) for r in requirements):
        raise ValueError("Requirement wording must quote the original teacher request.")
    if family in CASE_TASKS:
        variants = CASE_TASKS[family]
        selected = range(len(variants)) if cases is None else cases
        return bool(selected) and all(
            0 <= i < len(variants) and terms <= variants[i] for i in selected
        )
    offered = FAMILY_TASKS.get(family, set())
    return terms <= offered and (
        (offered & EXTRA_CONDITIONS) <= terms or family in prompt
    )
