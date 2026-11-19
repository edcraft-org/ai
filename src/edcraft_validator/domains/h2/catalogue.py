"""Look up immutable, subject-scoped 2026 syllabus families by their official number."""

from edcraft_validator.domains.h2 import code_families, math_families
from edcraft_validator.domains.h2.families import Family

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
