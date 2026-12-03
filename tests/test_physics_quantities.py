"""The hand-written dimension table agrees with SymPy's SI dimension system."""

from __future__ import annotations

from sympy.physics.units import acceleration, force, mass
from sympy.physics.units.systems.si import dimsys_SI

from edcraft_validator.domains.physics.quantities import QUANTITY_DIMENSIONS


def _mlt(quantity) -> tuple[int, int, int]:
    dependencies = {
        str(base.name): int(power)
        for base, power in dimsys_SI.get_dimensional_dependencies(quantity).items()
    }
    return (
        dependencies.get("mass", 0),
        dependencies.get("length", 0),
        dependencies.get("time", 0),
    )


def test_force_is_mass_times_acceleration_in_sympy() -> None:
    assert dimsys_SI.equivalent_dims(force, mass * acceleration)


def test_table_matches_sympy_exponents() -> None:
    assert _mlt(mass) == QUANTITY_DIMENSIONS["mass"]
    assert _mlt(force) == QUANTITY_DIMENSIONS["force"]
    assert _mlt(acceleration) == QUANTITY_DIMENSIONS["acceleration"]
