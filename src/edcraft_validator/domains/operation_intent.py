"""Reject clear task contradictions using domain-owned wording cues."""

from collections.abc import Mapping

from edcraft_validator.domains.domain_contract import UnsupportedAuthoringRequest
from edcraft_validator.domains.domain_support import TemplateRequest
from edcraft_validator.domains.h2.task_requirements import clause_mentions


def _operations(text: str, cues: Mapping[str, str]) -> set[str]:
    return {operation for operation, cue in cues.items() if clause_mentions(cue, text)}


def require_operation_intent(
    request: TemplateRequest,
    operation: str | frozenset[str],
    *,
    request_cues: Mapping[str, str],
    source_cues: Mapping[str, str],
) -> None:
    """Check one recognisable target, leaving ambiguous wording for review."""
    names = {operation} if isinstance(operation, str) else operation
    cues = _operations(request.prompt, request_cues)
    if len(cues) == 1 and names.isdisjoint(cues):
        expected = next(iter(cues))
        actual = ", ".join(sorted(names))
        raise UnsupportedAuthoringRequest(
            f"The request points to {expected}. The authored task uses {actual}. "
            f"Request an item that checks {expected}."
        )
    for name in sorted(names):
        require_lecture_support(request, name, source_cues)


def require_lecture_support(
    request: TemplateRequest, operation: str, source_cues: Mapping[str, str]
) -> None:
    """Require positive evidence in the lecture passages for this operation."""
    if request.materials is None:
        return
    lecture = set().union(
        *(
            _operations(passage.text, source_cues)
            for passage in request.materials.lecture
        )
    )
    if operation in lecture:
        return
    recognised = ", ".join(sorted(lecture))
    hint = f" The recognised operations were {recognised}." if recognised else ""
    raise UnsupportedAuthoringRequest(
        f"The reviewed lecture material does not identify {operation}.{hint} "
        "Select a passage that teaches the requested operation."
    )
