"""JSON-only entry point for isolated math validation."""

from __future__ import annotations

import json
import sys
from fractions import Fraction
from typing import Any, get_args

from edcraft_validator.domains.math.ir.schema import MathItemSpec, MathTemplateSpec
from edcraft_validator.domains.math.math_types import MAX_IR_VARIANTS
from edcraft_validator.domains.math.question_generator import (
    UnverifiableReference,
    generate_ir_question_in_worker,
)
from edcraft_validator.domains.math.validation.harness import (
    Aspect,
    select_distractors,
    validate_item,
    validate_template,
)


def main() -> int:
    try:
        payload = json.load(sys.stdin)
        response = _run(payload)
    except Exception as exc:  # noqa: BLE001 - the boundary reports all failures
        json.dump(
            {"error": {"type": type(exc).__name__, "message": str(exc)}},
            sys.stdout,
        )
        return 0

    json.dump(response, sys.stdout, allow_nan=False)
    return 0


def _run(payload: dict[str, Any]) -> dict[str, Any]:
    operation = payload.get("operation")
    if operation in {"generate_question", "preview_question"}:
        template = MathTemplateSpec.model_validate(payload["template"])
        try:
            question = generate_ir_question_in_worker(
                template,
                template_id=payload["template_id"],
                artifact_id=payload["artifact_id"],
                seed=payload["seed"],
                teacher_preview=operation == "preview_question",
            )
        except UnverifiableReference as exc:
            return {"status": "unverifiable", "reason": str(exc)}
        if question is None:
            return {"status": "exhausted"}
        return {"status": "generated", "question": question.model_dump(mode="json")}
    if operation == "select_distractors":
        template = MathTemplateSpec.model_validate(payload["template"])
        return {"selected": select_distractors(template, payload["required"])}
    aspect = payload.get("aspect", "correctness")
    if aspect not in get_args(Aspect):
        raise ValueError(f"unknown validation aspect {aspect!r}")

    if operation == "validate_item":
        spec = MathItemSpec.model_validate(payload["spec"])
        report = validate_item(
            spec, params=_params(payload.get("params")), aspect=aspect
        )
        return {"report": report.model_dump(mode="json")}

    if operation == "validate_template":
        template = MathTemplateSpec.model_validate(payload["template"])
        report = validate_template(
            template,
            max_variants=int(payload.get("max_variants", MAX_IR_VARIANTS)),
            seed=int(payload.get("seed", 0)),
            aspect=aspect,
        )
        return {"report": report.model_dump(mode="json")}

    raise ValueError(f"unknown validation operation {operation!r}")


def _params(value: object) -> dict[str, Fraction] | None:
    if value is None:
        return None
    if not isinstance(value, dict):
        raise ValueError("params must be an object")
    return {str(name): Fraction(str(amount)) for name, amount in value.items()}


if __name__ == "__main__":
    raise SystemExit(main())
