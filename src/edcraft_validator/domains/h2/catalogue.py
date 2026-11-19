"""Look up immutable, subject-scoped 2026 syllabus families by their official number."""

import ast
import hashlib
import inspect
import json
from collections.abc import Callable
from dataclasses import asdict
from functools import cache
from textwrap import dedent

from edcraft_validator.domains.h2 import code_families, data_structures, math_families
from edcraft_validator.domains.h2.families import Family, question
from edcraft_validator.domains.h2.reviewed_cases import ReviewedVariants, load_reviewed


def _catalogue(subject: str, base: tuple[Family, ...]) -> dict[str, Family]:
    topics = {f.number: f.topic for f in base}
    catalogue = {f.number: f for f in base}
    for family in load_reviewed(subject, topics):
        catalogue[family.number] = family
    if subject == "code":
        # Prefer parameterised list and tree problems to their finite study cases.
        catalogue.update((f.number, f) for f in data_structures.FAMILIES)
    return catalogue


CATALOGUES = {
    "code": _catalogue("code", code_families.FAMILIES),
    "math": _catalogue("math", math_families.FAMILIES),
}


def variant_count(family: Family) -> int:
    """Number of selectable input indices in this family's released format."""
    if isinstance(family.render, ReviewedVariants):
        return len(family.render.items)
    return 1024


def eligible_cases(family: Family, allowed: list[int] | None) -> range | list[int]:
    """Resolve positions within the immutable family revision named by the artifact."""
    size = variant_count(family)
    if allowed is None:
        return range(size)
    if not isinstance(family.render, ReviewedVariants):
        raise ValueError("Numbered case selections apply only to curated families")
    if (
        len(allowed) < 2
        or allowed != sorted(set(allowed))
        or allowed[0] < 0
        or allowed[-1] >= size
    ):
        raise ValueError(
            "Select at least two distinct listed case numbers in ascending order"
        )
    return allowed


def family_for(subject: str, number: str) -> Family:
    try:
        return CATALOGUES[subject][number]
    except KeyError as exc:
        raise ValueError(f"Unknown H2 family {subject}/{number}") from exc


@cache
def family_digest(subject: str, number: str) -> str:
    """Identify a trusted builder despite formatting, source paths or line numbers."""
    family = family_for(subject, number)
    if isinstance(family.render, ReviewedVariants):
        sources = [
            json.dumps(asdict(family.render), sort_keys=True, ensure_ascii=False),
            ast.dump(ast.parse(dedent(inspect.getsource(ReviewedVariants.__call__)))),
        ]
    else:
        builders: tuple[Callable[..., object], ...] = (
            question,
            family.render,
            *family.dependencies,
        )
        sources = [ast.dump(ast.parse(inspect.getsource(fn))) for fn in builders]
    if family.answer_type != "value":
        sources.append(family.answer_type)
    content = "\n".join((subject, number, family.topic, family.scope, *sources))
    return hashlib.sha256(content.encode()).hexdigest()
