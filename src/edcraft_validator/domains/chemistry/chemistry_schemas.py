"""Request, proposal, template and question schemas for chemistry."""

from __future__ import annotations

import re
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from edcraft_validator.artifact_contracts import ValidatedTemplateArtifact
from edcraft_validator.domains.chemistry.catalogue import (
    ReactionEntry,
    SpeciesVariant,
    load_catalogue,
    require_distinct_variants,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_CHECKING_MODE,
    CHEMISTRY_FORMAT_VERSION,
    CHEMISTRY_VALIDATOR_VERSION,
    MAX_FORMULA_LENGTH,
    MAX_LEAD_IN_LENGTH,
    MAX_REACTIONS,
    MAX_SPECIES,
    Difficulty,
)
from edcraft_validator.domains.chemistry.formula import FormulaError, parse_formula
from edcraft_validator.domains.chemistry.slots import ASKED, SLOT_PATTERN, slot_formula
from edcraft_validator.domains.domain_support import TemplateRequest
from edcraft_validator.validation.property_summary import PropertyCheckSummary

ChemistryTemplateRequest = TemplateRequest

Slot = Annotated[str, Field(pattern=SLOT_PATTERN)]
Formula = Annotated[str, Field(min_length=1, max_length=MAX_FORMULA_LENGTH)]
_SHARED_HEX_PATTERN = r"^[0-9a-f]{64}$"
_FORBIDDEN_LEAD_IN_CHARACTERS = frozenset("()[]{}+=<>^_*·→⇌")
_NUMBER_WORDS = (
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty "
    "hundred once twice thrice triple half halve"
)
_CLAIM_WORDS = (
    "coefficient coefficients ratio ratios smallest largest greatest least "
    "fewest answer answers option options choice choices correct incorrect wrong"
)
_FORBIDDEN_LEAD_IN_WORDS = frozenset((_NUMBER_WORDS + " " + _CLAIM_WORDS).split())


class _Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class ReactionParameter(_Record):
    """The catalogue reactions a template expands over."""

    name: Literal["reaction"]
    values: list[str] = Field(min_length=1, max_length=MAX_REACTIONS)

    @field_validator("values")
    @classmethod
    def require_unique_values(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("reaction parameter values must be unique")
        return values


class SpeciesParameter(_Record):
    """The asked slot of a coefficient-target item."""

    name: Literal["species"]
    values: list[Slot] = Field(min_length=1, max_length=MAX_SPECIES)

    @field_validator("values")
    @classmethod
    def require_unique_values(cls, values: list[str]) -> list[str]:
        if len(values) != len(set(values)):
            raise ValueError("species parameter values must be unique")
        return values


Parameter = Annotated[ReactionParameter | SpeciesParameter, Field(discriminator="name")]


class BalancedEquationTarget(_Record):
    kind: Literal["balanced_equation"]


class CoefficientTarget(_Record):
    kind: Literal["coefficient"]


ChemistryTarget = Annotated[
    BalancedEquationTarget | CoefficientTarget, Field(discriminator="kind")
]


class NormalisedCoefficientsRecipe(_Record):
    kind: Literal["normalised_coefficients"]


class _Distractor(_Record):
    reason: str | None = Field(default=None, max_length=200)


class PerturbCoefficient(_Distractor):
    kind: Literal["perturb_coefficient"]
    slot: Slot | Literal["asked"]
    delta: Literal[-2, -1, 1, 2]
    misconception: Literal["unbalanced_element"]

    @field_validator("delta", mode="before")
    @classmethod
    def reject_boolean_delta(cls, value: object) -> object:
        # Literal accepts True as 1, so JSON booleans are refused explicitly.
        if isinstance(value, bool):
            raise ValueError("delta must be an integer, not a boolean")
        return value


class ScaleBalanced(_Distractor):
    kind: Literal["scale_balanced"]
    factor: Literal[2, 3]
    misconception: Literal["non_reduced_coefficients"]


class SkeletonCoefficients(_Distractor):
    kind: Literal["skeleton_coefficients"]
    misconception: Literal["unbalanced_skeleton"]


class SwapCoefficients(_Distractor):
    kind: Literal["swap_coefficients"]
    slot_a: Slot | Literal["asked"]
    slot_b: Slot | Literal["asked"]
    misconception: Literal["misassigned_coefficients"]


class SwapSpecies(_Distractor):
    kind: Literal["swap_species"]
    variant: str = Field(min_length=1, max_length=64)
    misconception: Literal["wrong_species"]


DistractorRecipe = Annotated[
    PerturbCoefficient
    | ScaleBalanced
    | SkeletonCoefficients
    | SwapCoefficients
    | SwapSpecies,
    Field(discriminator="kind"),
]


class ChemistryItemSpec(_Record):
    """One model-authored chemistry item over a declared parameter grid."""

    schema_version: Literal["chem-balance/0.1"]
    family: str = Field(min_length=1)
    parameters: list[Parameter] = Field(min_length=1)
    target: ChemistryTarget
    lead_in: str | None = Field(default=None, max_length=MAX_LEAD_IN_LENGTH)
    answer_recipe: NormalisedCoefficientsRecipe
    distractors: list[DistractorRecipe] = Field(min_length=1, max_length=10)

    @field_validator("lead_in", mode="before")
    @classmethod
    def strip_lead_in(cls, value: object) -> object:
        if isinstance(value, str):
            return value.strip()
        return value

    @model_validator(mode="after")
    def require_consistent_chemistry(self) -> ChemistryItemSpec:
        reaction_parameters = [
            parameter
            for parameter in self.parameters
            if isinstance(parameter, ReactionParameter)
        ]
        species_parameters = [
            parameter
            for parameter in self.parameters
            if isinstance(parameter, SpeciesParameter)
        ]
        if len(reaction_parameters) != 1:
            raise ValueError("item must declare exactly one reaction parameter")

        coefficient_target = self.target.kind == "coefficient"
        if coefficient_target and len(species_parameters) != 1:
            raise ValueError(
                "coefficient target requires exactly one species parameter"
            )
        if not coefficient_target and species_parameters:
            raise ValueError("equation target must not declare a species parameter")

        for recipe in self.distractors:
            if isinstance(recipe, SwapCoefficients) and recipe.slot_a == recipe.slot_b:
                raise ValueError("swap_coefficients slots must differ")
            if isinstance(recipe, SwapSpecies) and coefficient_target:
                raise ValueError(
                    "swap_species distractors are only valid for the equation target"
                )
        slots = _named_slots(self)
        if not coefficient_target and ASKED in slots:
            raise ValueError("asked is only valid for the coefficient target")

        if self.lead_in is not None:
            _validate_lead_in(self.lead_in)
        return self


def reaction_ids(item: ChemistryItemSpec) -> list[str]:
    """The declared values of the item's reaction parameter."""
    return next(
        parameter.values
        for parameter in item.parameters
        if isinstance(parameter, ReactionParameter)
    )


def item_slots(item: ChemistryItemSpec) -> list[str]:
    """Every concrete slot the item names, excluding ``asked``."""
    return [slot for slot in _named_slots(item) if slot != ASKED]


def _named_slots(item: ChemistryItemSpec) -> list[str]:
    """Every slot the item names in its parameters and recipes, ``asked`` included."""
    slots = [
        slot
        for parameter in item.parameters
        if isinstance(parameter, SpeciesParameter)
        for slot in parameter.values
    ]
    for recipe in item.distractors:
        if isinstance(recipe, PerturbCoefficient):
            slots.append(recipe.slot)
        elif isinstance(recipe, SwapCoefficients):
            slots.extend((recipe.slot_a, recipe.slot_b))
    return slots


def require_reactions_fit_item(
    item: ChemistryItemSpec,
    reactions: list[ReactionSnapshot] | list[ReactionEntry],
) -> None:
    """Check the item against the reactions it expands over.

    Proposals are checked against the live catalogue. Candidates and saved
    artifacts are checked against their embedded snapshot, so a later catalogue
    edit never stops a saved template from loading.
    """
    ids = [reaction.id for reaction in reactions]
    if ids != reaction_ids(item):
        raise ValueError(
            "catalogue reactions must match the reaction parameter values in order"
        )
    for reaction in reactions:
        if reaction.family != item.family:
            raise ValueError(
                f"reaction {reaction.id!r} belongs to family "
                f"{reaction.family!r}, not {item.family!r}"
            )
        for slot in item_slots(item):
            if slot_formula(slot, reaction.reactants, reaction.products) is None:
                raise ValueError(
                    f"slot {slot!r} is out of range for family {item.family!r}"
                )
        for recipe in item.distractors:
            if (
                isinstance(recipe, SwapSpecies)
                and recipe.variant not in reaction.variants
            ):
                raise ValueError(
                    f"variant {recipe.variant!r} is not declared by "
                    f"reaction {reaction.id!r}"
                )


def _catalogue_reactions(item: ChemistryItemSpec) -> list[ReactionEntry]:
    """Resolve the proposal's reaction ids in the live catalogue."""
    catalogue = load_catalogue()
    try:
        catalogue.family(item.family)
    except KeyError as error:
        raise ValueError(f"unknown family {item.family!r}") from error
    reactions = []
    for reaction_id in reaction_ids(item):
        try:
            reactions.append(catalogue.reaction(reaction_id))
        except KeyError as error:
            raise ValueError(f"unknown reaction {reaction_id!r}") from error
    return reactions


def _validate_lead_in(value: str) -> None:
    """Keep the lead-in to context the checker never needs to see.

    The guard is lexical. It blocks digits, notation, formula words and words
    that make claims about coefficients, numbers or answers, because a lead-in
    applies to every reaction in the domain and is never proved.
    """
    if not value:
        raise ValueError("lead_in must not be blank")
    if any(character.isdigit() for character in value):
        raise ValueError("lead_in must not contain digits")
    forbidden = sorted(
        {character for character in value if character in _FORBIDDEN_LEAD_IN_CHARACTERS}
    )
    if forbidden:
        raise ValueError(
            "lead_in must not contain the characters " + " ".join(forbidden)
        )
    for word in re.findall(r"[A-Za-z]+", value):
        if word.lower() in _FORBIDDEN_LEAD_IN_WORDS:
            raise ValueError(
                "lead_in must not mention coefficients, numbers or answers "
                f"(found {word!r})"
            )
        if _looks_like_formula(word):
            raise ValueError(
                f"lead_in must not contain chemical formulas (found {word!r})"
            )


def _looks_like_formula(word: str) -> bool:
    """A formula-shaped word that also parses, so ``GCSE`` stays allowed."""
    uppercase = sum(character.isupper() for character in word)
    adjacent = any(
        lower.islower() and upper.isupper()
        for lower, upper in zip(word, word[1:], strict=False)
    )
    if uppercase < 2 and not adjacent:
        return False
    try:
        parse_formula(word)
    except FormulaError:
        return False
    return True


class ReactionSnapshot(_Record):
    """A catalogue reaction copied into a template or artifact.

    Sizes are limited at the boundary so an oversized snapshot is refused as
    invalid input instead of failing later in the isolated worker.
    """

    id: str = Field(min_length=1, max_length=64)
    family: str = Field(min_length=1, max_length=64)
    name: str = Field(min_length=1, max_length=120)
    reactants: list[Formula] = Field(min_length=1, max_length=MAX_SPECIES)
    products: list[Formula] = Field(min_length=1, max_length=MAX_SPECIES)
    source: str = Field(min_length=1, max_length=300)
    variants: dict[str, SpeciesVariant] = Field(default_factory=dict, max_length=8)

    @model_validator(mode="after")
    def require_usable_variants(self) -> ReactionSnapshot:
        require_distinct_variants(self.reactants, self.products, self.variants)
        return self


class CatalogueSnapshot(_Record):
    """The validated formula data a checked template embeds."""

    catalogue_version: str = Field(min_length=1, max_length=64)
    catalogue_sha256: str = Field(pattern=_SHARED_HEX_PATTERN)
    reactions: list[ReactionSnapshot] = Field(min_length=1, max_length=MAX_REACTIONS)


class ChemistryTemplateSpec(_Record):
    """What the chemistry validation tools check."""

    item: ChemistryItemSpec
    catalogue: CatalogueSnapshot

    @model_validator(mode="after")
    def require_snapshot_fits_item(self) -> ChemistryTemplateSpec:
        require_reactions_fit_item(self.item, self.catalogue.reactions)
        return self


class ChemistryTemplateContent(_Record):
    """What the model proposes, checked against the live catalogue."""

    item: ChemistryItemSpec

    @model_validator(mode="after")
    def require_catalogue_reactions(self) -> ChemistryTemplateContent:
        require_reactions_fit_item(self.item, _catalogue_reactions(self.item))
        return self


class ChemistryTemplateCandidate(_Record):
    """Provider-neutral reusable chemistry template contract.

    It is checked against its embedded snapshot only, so saved templates do not
    depend on the current catalogue.
    """

    item: ChemistryItemSpec
    template_id: str = Field(pattern=r"^[a-z0-9][a-z0-9._-]*$")
    difficulty: Difficulty
    question_type: Literal["mcq"] = "mcq"
    catalogue: CatalogueSnapshot

    @model_validator(mode="after")
    def require_snapshot_fits_item(self) -> ChemistryTemplateCandidate:
        require_reactions_fit_item(self.item, self.catalogue.reactions)
        return self

    def template_spec(self) -> ChemistryTemplateSpec:
        return ChemistryTemplateSpec(item=self.item, catalogue=self.catalogue)


class ChemistryValidationSummary(PropertyCheckSummary):
    """Sampled-domain evidence for a checked chemistry template."""

    validator_version: Literal["mcp-chemistry-template-v1"] = (
        CHEMISTRY_VALIDATOR_VERSION
    )
    checking_mode: Literal["property_based"] = CHEMISTRY_CHECKING_MODE
    catalogue_version: str = Field(min_length=1)
    catalogue_sha256: str = Field(pattern=_SHARED_HEX_PATTERN)


class ValidatedChemistryTemplate(ValidatedTemplateArtifact):
    """A chemistry template whose recipes passed property-based checks."""

    model_config = ConfigDict(extra="forbid", strict=True)

    format_version: Literal["1.0.0"] = CHEMISTRY_FORMAT_VERSION
    template: ChemistryTemplateCandidate
    validation: ChemistryValidationSummary


class EquationTerm(_Record):
    coefficient: int = Field(ge=1)
    formula: str = Field(min_length=1)


class StructuredEquation(_Record):
    reactants: list[EquationTerm]
    products: list[EquationTerm]


class ChemistryQuestionInstance(_Record):
    """A reproducible question expanded from a validated chemistry template."""

    template_id: str = Field(min_length=1)
    artifact_id: str | None = None
    seed: int
    parameters: dict[str, str]
    reaction_id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    choices: list[str] = Field(min_length=2)
    correct_index: int = Field(ge=0)
    answer: str = Field(min_length=1)
    requires_manual_review: Literal[True] = True
    choices_structured: list[StructuredEquation] | None = None

    @model_validator(mode="after")
    def validate_choices(self) -> ChemistryQuestionInstance:
        if self.correct_index >= len(self.choices):
            raise ValueError("correct_index must identify one choice")
        if len(self.choices) != len(set(self.choices)):
            raise ValueError("choices must be distinct")
        if self.choices[self.correct_index] != self.answer:
            raise ValueError("answer must equal the choice at correct_index")
        if self.choices_structured is not None and len(self.choices_structured) != len(
            self.choices
        ):
            raise ValueError("choices_structured must match choices")
        return self


__all__ = [
    "BalancedEquationTarget",
    "CatalogueSnapshot",
    "ChemistryItemSpec",
    "ChemistryQuestionInstance",
    "ChemistryTarget",
    "ChemistryTemplateCandidate",
    "ChemistryTemplateContent",
    "ChemistryTemplateRequest",
    "ChemistryTemplateSpec",
    "ChemistryValidationSummary",
    "CoefficientTarget",
    "DistractorRecipe",
    "EquationTerm",
    "NormalisedCoefficientsRecipe",
    "Parameter",
    "PerturbCoefficient",
    "ReactionParameter",
    "ReactionSnapshot",
    "ScaleBalanced",
    "SkeletonCoefficients",
    "Slot",
    "SpeciesParameter",
    "SpeciesVariant",
    "StructuredEquation",
    "SwapCoefficients",
    "SwapSpecies",
    "ValidatedChemistryTemplate",
]
