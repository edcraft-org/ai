"""Physics execution engine for a plan of physical law operations."""

from dataclasses import dataclass
from fractions import Fraction
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field

from edcraft_validator.domains.execution_engine import ComputeResult
from edcraft_validator.domains.physics.authored_laws import (
    PHYSICS_OPERATIONS,
    AuthoredUnit,
)
from edcraft_validator.validation.validation_contracts import ValidationFailure

Name = Annotated[str, Field(pattern=r"^[A-Za-z][A-Za-z0-9_]{0,15}$")]


class Step(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)

    name: Name
    law: Literal[
        "newton_acceleration",
        "newton_force",
        "final_velocity",
        "displacement",
        "momentum",
        "impulse",
        "kinetic_energy",
        "average_power",
        "spring_force",
        "ohmic_current",
        "electrical_power",
        "resistive_power",
    ]
    inputs: list[Name] = Field(min_length=1, max_length=4)


@dataclass(frozen=True)
class PhysicsProblem:
    given_units: dict[str, AuthoredUnit]
    steps: tuple[Step, ...]

    def __post_init__(self) -> None:
        if not 1 <= len(self.steps) <= 5:
            raise ValidationFailure(
                "Expected 1 to 5 law steps.", code="PHYSICS_AUTHORED_INVALID_STEP"
            )
        units = dict(self.given_units)
        for step in self.steps:
            law = PHYSICS_OPERATIONS[step.law]
            if step.name in units or len(step.inputs) != len(law.inputs):
                raise ValidationFailure(
                    f"Give step {step.name!r} a unique name and "
                    f"{len(law.inputs)} inputs.",
                    code="PHYSICS_AUTHORED_INVALID_STEP",
                )
            for name, quantity in zip(step.inputs, law.inputs, strict=True):
                if units.get(name) != quantity.unit:
                    raise ValidationFailure(
                        f"Step {step.name!r} requires {quantity.name} in "
                        f"{quantity.unit}; input {name!r} has unit "
                        f"{units.get(name)!r} or is undeclared.",
                        code="PHYSICS_AUTHORED_UNIT_MISMATCH",
                    )
            units[step.name] = law.output.unit
        needed = {self.steps[-1].name}
        for step in reversed(self.steps):
            if step.name not in needed:
                raise ValidationFailure(
                    f"Step {step.name!r} must contribute to the final result.",
                    code="PHYSICS_AUTHORED_UNUSED_STEP",
                )
            needed.update(step.inputs)
        unused = sorted(self.given_units.keys() - needed)
        if unused:
            raise ValidationFailure(
                f"Undisplayed inputs: {', '.join(unused)}.",
                code="PHYSICS_AUTHORED_UNUSED_INPUT",
            )
        spring_magnitudes = {
            step.name for step in self.steps if step.law == "spring_force"
        }
        for step in self.steps:
            if step.law in {"newton_acceleration", "impulse"} and (
                step.inputs[0] in spring_magnitudes
            ):
                raise ValidationFailure(
                    f"Step {step.name!r} requires a signed resultant force. The spring "
                    "calculation gives only a magnitude. Supply the signed resultant "
                    "force as a separate given.",
                    code="PHYSICS_AUTHORED_FORCE_ASSUMPTION",
                )


@dataclass(frozen=True)
class PhysicsQuantity:
    value: Fraction
    unit: AuthoredUnit


def compute(
    problem: PhysicsProblem, givens: dict[str, Fraction]
) -> ComputeResult[PhysicsQuantity, dict[str, Fraction]]:
    if givens.keys() != problem.given_units.keys():
        raise ValidationFailure(
            "Expected exactly the declared givens.",
            code="PHYSICS_AUTHORED_UNIT_MISMATCH",
        )
    values = dict(givens)
    for step in problem.steps:
        law = PHYSICS_OPERATIONS[step.law]
        arguments = [values[name] for name in step.inputs]
        for argument, quantity in zip(arguments, law.inputs, strict=True):
            outside = (quantity.positive and argument <= 0) or (
                quantity.nonnegative and argument < 0
            )
            if outside:
                sign = "positive" if quantity.positive else "nonnegative"
                raise ValidationFailure(
                    f"Step {step.name!r} needs {sign} {quantity.name}; "
                    f"got {argument} {quantity.unit}.",
                    code="PHYSICS_AUTHORED_OUTSIDE_LAW_DOMAIN",
                )
        values[step.name] = law.execute(*arguments)
    target = problem.steps[-1]
    answer = PhysicsQuantity(
        values[target.name], PHYSICS_OPERATIONS[target.law].output.unit
    )
    return ComputeResult(answer=answer, steps=values)
