"""JSON-only entry point for isolated chemistry validation."""

from __future__ import annotations

import json
import sys
from typing import Any

from edcraft_validator.domains.chemistry.checks import check_balance, check_options
from edcraft_validator.domains.chemistry.chemistry_schemas import ChemistryTemplateSpec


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
    if operation not in {"balance", "options"}:
        raise ValueError(f"unknown validation operation {operation!r}")

    spec = ChemistryTemplateSpec.model_validate(payload["template"])
    if operation == "balance":
        return {"report": check_balance(spec)}
    return {"report": check_options(spec)}


if __name__ == "__main__":
    raise SystemExit(main())
