"""Look up immutable, subject-scoped 2026 syllabus families by their official number."""

import ast
import hashlib
import inspect
from functools import cache

from edcraft_validator.domains.h2 import code_families, math_families
from edcraft_validator.domains.h2.families import Family, question

CATALOGUES = {
    subject: {family.number: family for family in families}
    for subject, families in (
        ("code", code_families.FAMILIES),
        ("math", math_families.FAMILIES),
    )
}


def family_for(subject: str, number: str) -> Family:
    try:
        return CATALOGUES[subject][number]
    except KeyError as exc:
        raise ValueError(f"Unknown H2 family {subject}/{number}") from exc


@cache
def family_digest(subject: str, number: str) -> str:
    """Identify a trusted builder despite formatting, source paths or line numbers."""
    family = family_for(subject, number)
    sources = [
        ast.dump(ast.parse(inspect.getsource(fn))) for fn in (question, family.render)
    ]
    content = "\n".join((subject, number, family.topic, family.scope, *sources))
    return hashlib.sha256(content.encode()).hexdigest()
