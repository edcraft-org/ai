"""Allowlisted physical laws for authored numerical questions.

Each law declares the quantities it consumes, its conditions of validity, and
its own exact solver. The teacher preview shows these for wording review.
"""

from collections.abc import Callable
from dataclasses import dataclass
from fractions import Fraction
from typing import Literal

from edcraft_validator.domains.execution_engine import Operation

AuthoredUnit = Literal[
    "kg", "N", "m/s²", "m/s", "m", "s", "kg m/s", "N s", "J", "W", "V", "A", "Ω", "N/m"
]


@dataclass(frozen=True)
class InputQuantity:
    name: str
    unit: AuthoredUnit
    positive: bool = False
    nonnegative: bool = False


@dataclass(frozen=True, kw_only=True)
class PhysicsOperation(Operation[InputQuantity, Callable[..., Fraction]]):
    """A physical law with its assumptions and display equation."""

    condition: str
    equation: str


MASS = InputQuantity("mass", "kg", positive=True)
NET_FORCE = InputQuantity("signed net force", "N")
INITIAL_VELOCITY = InputQuantity("signed initial velocity", "m/s")
ACCELERATION = InputQuantity("signed acceleration", "m/s²")
TIME = InputQuantity("elapsed time", "s", nonnegative=True)
CURRENT = InputQuantity("current magnitude", "A", nonnegative=True)
RESISTANCE = InputQuantity("resistance", "Ω", positive=True)

PHYSICS_OPERATIONS = {
    "newton_acceleration": PhysicsOperation(
        inputs=(NET_FORCE, MASS),
        output=ACCELERATION,
        condition="Consider motion along one axis with the given resultant force.",
        equation="a = F_net / m",
        execute=lambda force, mass: force / mass,
    ),
    "newton_force": PhysicsOperation(
        inputs=(MASS, ACCELERATION),
        output=NET_FORCE,
        condition="Consider motion along one axis with the given acceleration.",
        equation="F_net = m × a",
        execute=lambda mass, acceleration: mass * acceleration,
    ),
    "final_velocity": PhysicsOperation(
        inputs=(INITIAL_VELOCITY, ACCELERATION, TIME),
        output=InputQuantity("signed final velocity", "m/s"),
        condition="Consider straight-line motion with constant acceleration.",
        equation="v = u + a × t",
        execute=lambda initial, acceleration, time: initial + acceleration * time,
    ),
    "displacement": PhysicsOperation(
        inputs=(INITIAL_VELOCITY, ACCELERATION, TIME),
        output=InputQuantity("signed displacement", "m"),
        condition="Consider straight-line motion with constant acceleration.",
        equation="s = u × t + a × t² / 2",
        execute=lambda initial, acceleration, time: (
            initial * time + acceleration * time**2 / 2
        ),
    ),
    "momentum": PhysicsOperation(
        inputs=(MASS, InputQuantity("signed velocity", "m/s")),
        output=InputQuantity("signed momentum", "kg m/s"),
        condition="Consider linear motion along one axis.",
        equation="p = m × v",
        execute=lambda mass, velocity: mass * velocity,
    ),
    "impulse": PhysicsOperation(
        inputs=(InputQuantity("signed average resultant force", "N"), TIME),
        output=InputQuantity("signed impulse", "N s"),
        condition=(
            "Consider the resultant force along one axis over the stated interval."
        ),
        equation="J = F_avg × t",
        execute=lambda force, time: force * time,
    ),
    "kinetic_energy": PhysicsOperation(
        inputs=(MASS, InputQuantity("signed velocity", "m/s")),
        output=InputQuantity("translational kinetic energy", "J", nonnegative=True),
        condition="Consider nonrelativistic motion in one dimension.",
        equation="E_k = m × v² / 2",
        execute=lambda mass, velocity: mass * velocity**2 / 2,
    ),
    "average_power": PhysicsOperation(
        inputs=(
            InputQuantity("energy transferred", "J", nonnegative=True),
            InputQuantity("elapsed time", "s", positive=True),
        ),
        output=InputQuantity("average power", "W", nonnegative=True),
        condition="Consider energy transfer over the stated interval.",
        equation="P_avg = E / t",
        execute=lambda energy, time: energy / time,
    ),
    "spring_force": PhysicsOperation(
        inputs=(
            InputQuantity("spring constant", "N/m", positive=True),
            InputQuantity("extension", "m", nonnegative=True),
        ),
        output=InputQuantity("force magnitude", "N", nonnegative=True),
        condition=(
            "Consider a spring held at the stated extension "
            "within its proportional limit."
        ),
        equation="F = k × x",
        execute=lambda stiffness, extension: stiffness * extension,
    ),
    "ohmic_current": PhysicsOperation(
        inputs=(
            InputQuantity("potential difference magnitude", "V", nonnegative=True),
            RESISTANCE,
        ),
        output=InputQuantity("current magnitude", "A", nonnegative=True),
        condition="Consider an ohmic resistor at constant temperature.",
        equation="I = V / R",
        execute=lambda voltage, resistance: voltage / resistance,
    ),
    "electrical_power": PhysicsOperation(
        inputs=(
            InputQuantity("potential difference magnitude", "V", nonnegative=True),
            CURRENT,
        ),
        output=InputQuantity("electrical power absorbed", "W", nonnegative=True),
        condition="Consider a passive component in a steady direct-current circuit.",
        equation="P = V × I",
        execute=lambda voltage, current: voltage * current,
    ),
    "resistive_power": PhysicsOperation(
        inputs=(CURRENT, RESISTANCE),
        output=InputQuantity("electrical power dissipated", "W", nonnegative=True),
        condition="Consider an ohmic resistor carrying a steady direct current.",
        equation="P = I² × R",
        execute=lambda current, resistance: current**2 * resistance,
    ),
}
