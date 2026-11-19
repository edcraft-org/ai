"""Catalogue loading and integrity tests for the chemistry domain."""

import re

import pytest

from edcraft_validator.domains.chemistry.balance import balance_equation
from edcraft_validator.domains.chemistry.catalogue import (
    FamilyEntry,
    catalogue_sha256,
    load_catalogue,
)
from edcraft_validator.domains.chemistry.formula import (
    canonical_formula,
    parse_formula,
)

KNOWN_COEFFICIENTS = {
    "comb.methane": (1, 2, 1, 2),
    "comb.ethane": (2, 7, 4, 6),
    "comb.propane": (1, 5, 3, 4),
    "comb.octane": (2, 25, 16, 18),
    "synth.ammonia": (1, 3, 2),
    "synth.aluminium_oxide": (4, 3, 2),
    "synth.iron_oxide": (4, 3, 2),
    "neutral.h3po4_caoh2": (2, 3, 1, 6),
    "hydrate.copper_sulfate": (1, 1, 5),
    "acid.aluminium_h2so4": (2, 3, 1, 3),
    "precip.calcium_phosphate": (2, 3, 1, 6),
    "carbonate.calcium_hcl": (1, 2, 1, 1, 1),
}


def test_catalogue_loads_with_versions_and_lookups() -> None:
    catalogue = load_catalogue()

    assert catalogue.catalogue_version == "chem-catalogue-2026.11-pilot.1"
    assert catalogue.family("alkane_combustion").reactant_count == 2
    assert catalogue.reaction("comb.methane").reactants == ["CH4", "O2"]

    with pytest.raises(KeyError):
        catalogue.family("unknown_family")
    with pytest.raises(KeyError):
        catalogue.reaction("comb.unknown")


def test_catalogue_sha256_is_stable_and_hexadecimal() -> None:
    first = catalogue_sha256()
    second = catalogue_sha256()

    assert first == second
    assert re.fullmatch(r"[0-9a-f]{64}", first)


def test_every_family_holds_one_to_sixteen_consistent_reactions() -> None:
    catalogue = load_catalogue()

    family_ids = {family.id for family in catalogue.families}
    assert family_ids == {
        "alkane_combustion",
        "alcohol_combustion",
        "element_synthesis",
        "decomposition",
        "hydrate_dehydration",
        "neutralisation",
        "metal_acid",
        "single_displacement",
        "precipitation",
        "carbonate_acid",
    }

    for family in catalogue.families:
        reactions = [
            reaction for reaction in catalogue.reactions if reaction.family == family.id
        ]
        assert 1 <= len(reactions) <= 16
        for reaction in reactions:
            assert len(reaction.reactants) == family.reactant_count
            assert len(reaction.products) == family.product_count
            assert re.fullmatch(r"[a-z][a-z0-9_]*(\.[a-z0-9_]+)*", reaction.id)


def test_every_reaction_balances_uniquely() -> None:
    catalogue = load_catalogue()

    for reaction in catalogue.reactions:
        result = balance_equation(reaction.reactants, reaction.products)
        assert result.nullity == 1
        assert len(result.coefficients) == (
            len(reaction.reactants) + len(reaction.products)
        )


def test_every_variant_parses_and_differs_from_its_slot() -> None:
    catalogue = load_catalogue()
    variant_count = 0

    for reaction in catalogue.reactions:
        for variant in reaction.variants.values():
            variant_count += 1
            side, _, index_text = variant.slot.partition(":")
            formulas = reaction.reactants if side == "reactant" else reaction.products
            original = formulas[int(index_text) - 1]

            assert parse_formula(variant.formula)
            assert canonical_formula(variant.formula) != canonical_formula(original)

    assert variant_count > 0


@pytest.mark.parametrize(("reaction_id", "expected"), KNOWN_COEFFICIENTS.items())
def test_known_coefficients(reaction_id: str, expected: tuple[int, ...]) -> None:
    reaction = load_catalogue().reaction(reaction_id)

    result = balance_equation(reaction.reactants, reaction.products)

    assert result.coefficients == expected


def test_every_family_description_is_a_single_sentence_without_digits() -> None:
    for family in load_catalogue().families:
        assert family.description.endswith(".")
        assert not any(character.isdigit() for character in family.description)
        assert not any(character in family.description[:-1] for character in ".!?")


def test_precipitation_description_covers_base_reactions() -> None:
    family = load_catalogue().family("precipitation")

    assert family.description == (
        "Two soluble compounds react in solution to give an insoluble product "
        "and a soluble salt."
    )


@pytest.mark.parametrize(
    "description",
    [
        "A reaction happens. Then it stops.",
        "One compound gives 2 products.",
        "No full stop here",
    ],
)
def test_family_description_guard_rejects_typos(description: str) -> None:
    with pytest.raises(ValueError, match="family description"):
        FamilyEntry(
            id="neutralisation",
            title="Acid-base neutralisation",
            reactant_count=2,
            product_count=2,
            description=description,
        )
