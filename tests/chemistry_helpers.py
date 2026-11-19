"""Shared chemistry-domain fixtures for unit, tool and workflow tests."""

from __future__ import annotations

from typing import Any

from edcraft_validator.domains.chemistry.catalogue import (
    catalogue_sha256,
    load_catalogue,
)
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateSpec,
    ReactionSnapshot,
)

_SCHEMA_VERSION = "chem-balance/0.1"


def snapshot_entry(reaction_id: str) -> dict[str, Any]:
    """Return one catalogue reaction shaped like a ``ReactionSnapshot`` payload."""
    reaction = load_catalogue().reaction(reaction_id)
    return {
        "id": reaction.id,
        "family": reaction.family,
        "name": reaction.name,
        "reactants": list(reaction.reactants),
        "products": list(reaction.products),
        "source": reaction.source,
        "variants": {
            name: variant.model_dump() for name, variant in reaction.variants.items()
        },
    }


def family_snapshot(family_id: str) -> dict[str, Any]:
    """Return one catalogue family shaped like a ``FamilySnapshot`` payload."""
    family = load_catalogue().family(family_id)
    return {
        "id": family.id,
        "title": family.title,
        "description": family.description,
    }


def catalogue_snapshot(*reaction_ids: str) -> dict[str, Any]:
    """Return a ``CatalogueSnapshot`` payload for the given reaction ids."""
    catalogue = load_catalogue()
    family = catalogue.reaction(reaction_ids[0]).family
    return {
        "catalogue_version": catalogue.catalogue_version,
        "catalogue_sha256": catalogue_sha256(),
        "family": family_snapshot(family),
        "reactions": [snapshot_entry(reaction_id) for reaction_id in reaction_ids],
    }


def reaction_snapshot(reaction_id: str) -> ReactionSnapshot:
    """Return the catalogue reaction as a validated snapshot model."""
    return ReactionSnapshot.model_validate(snapshot_entry(reaction_id))


def build_chemistry_spec(
    family: str,
    reaction_ids: list[str],
    *,
    target: str = "balanced_equation",
    slots: list[str] | None = None,
    distractors: list[dict[str, Any]] | None = None,
    catalogue: dict[str, Any] | None = None,
) -> ChemistryTemplateSpec:
    """Build a validated spec, deriving the snapshot from the live catalogue."""
    parameters: list[dict[str, Any]] = [
        {"name": "reaction", "values": list(reaction_ids)}
    ]
    if target == "coefficient":
        parameters.append({"name": "species", "values": list(slots or [])})

    item = {
        "schema_version": _SCHEMA_VERSION,
        "family": family,
        "parameters": parameters,
        "target": {"kind": target},
        "answer_recipe": {"kind": "normalised_coefficients"},
        "distractors": list(distractors or []),
    }
    return ChemistryTemplateSpec.model_validate(
        {
            "item": item,
            "catalogue": catalogue
            if catalogue is not None
            else catalogue_snapshot(*reaction_ids),
        }
    )


__all__ = [
    "build_chemistry_spec",
    "catalogue_snapshot",
    "family_snapshot",
    "reaction_snapshot",
    "snapshot_entry",
]
