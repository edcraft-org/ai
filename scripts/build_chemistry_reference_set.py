"""Build the frozen chemistry difficulty reference set.

The script constructs each template in code, runs the production balance and
option checks, renders the seed-0 question with the production generator and
writes the dataset plus a human review sheet. It never overwrites owner ratings
that are already filled in.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from edcraft_validator.domains.chemistry.catalogue import (
    catalogue_sha256,
    load_catalogue,
)
from edcraft_validator.domains.chemistry.checks import check_balance, check_options
from edcraft_validator.domains.chemistry.chemistry_domain import ChemistryDomain
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateCandidate,
    ChemistryTemplateSpec,
    ValidatedChemistryTemplate,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    CHEMISTRY_BALANCE_TOOL,
    CHEMISTRY_OPTIONS_TOOL,
)
from edcraft_validator.validation.check_contracts import ToolEvidence, ToolFinding

ROOT = Path(__file__).resolve().parents[1]
DATASET_DIR = ROOT / "reference_sets" / "chemistry_templates"
DATASET_PATH = DATASET_DIR / "dataset.json"
REVIEW_PATH = DATASET_DIR / "review-sheet.md"
SECOND_RATER_PATH = DATASET_DIR / "astra-ratings.json"
RUBRIC_VERSION = "chem-balance-v0.1"
ASSESSMENT_CONDITIONS = (
    "Untimed paper practice without a calculator, computer algebra system or AI "
    "assistant, with the relevant chemical prerequisites understood. No "
    "periodic-table lookup is needed because every formula and atom count comes "
    "from the displayed equation. Difficulty is assessed on the typical concrete "
    "expansion of the declared reaction and asked-slot family."
)


def PERTURB(slot: str, delta: int) -> dict[str, Any]:
    return {
        "kind": "perturb_coefficient",
        "slot": slot,
        "delta": delta,
        "misconception": "unbalanced_element",
    }


SCALE = {
    "kind": "scale_balanced",
    "factor": 2,
    "misconception": "non_reduced_coefficients",
}
SKELETON = {
    "kind": "skeleton_coefficients",
    "misconception": "unbalanced_skeleton",
}


def SWAP(first: str, second: str) -> dict[str, Any]:
    return {
        "kind": "swap_coefficients",
        "slot_a": first,
        "slot_b": second,
        "misconception": "misassigned_coefficients",
    }


def SPECIES(variant: str) -> dict[str, Any]:
    return {
        "kind": "swap_species",
        "variant": variant,
        "misconception": "wrong_species",
    }


SPLITS = {
    "alkane_combustion": "development",
    "alcohol_combustion": "held_out",
    "element_synthesis": "development",
    "decomposition": "development",
    "hydrate_dehydration": "held_out",
    "neutralisation": "development",
    "metal_acid": "development",
    "single_displacement": "development",
    "precipitation": "held_out",
    "carbonate_acid": "development",
}


@dataclass(frozen=True)
class Item:
    family: str
    number: int
    level: str
    target_kind: str
    dimensions: dict[str, str]
    reason: str
    spec: ChemistryTemplateSpec

    @property
    def question_id(self) -> str:
        return f"{self.family.replace('_', '-')}-{self.number:02d}"

    @property
    def split(self) -> str:
        return SPLITS[self.family]

    @property
    def template_id(self) -> str:
        return f"chemistry.reference.{self.question_id}"


def _live_snapshot(family: str, reaction_ids: list[str]) -> dict[str, Any]:
    catalogue = load_catalogue()
    family_entry = catalogue.family(family)
    return {
        "catalogue_version": catalogue.catalogue_version,
        "catalogue_sha256": catalogue_sha256(),
        "family": {
            "id": family_entry.id,
            "title": family_entry.title,
            "description": family_entry.description,
        },
        "reactions": [
            catalogue.reaction(reaction_id).model_dump() for reaction_id in reaction_ids
        ],
    }


def _spec(
    family: str,
    reactions: list[str],
    distractors: list[dict[str, Any]],
    *,
    target: str = "balanced_equation",
    slots: list[str] | None = None,
) -> ChemistryTemplateSpec:
    parameters: list[dict[str, Any]] = [{"name": "reaction", "values": reactions}]
    if target == "coefficient":
        parameters.append({"name": "species", "values": list(slots or [])})
    return ChemistryTemplateSpec.model_validate(
        {
            "item": {
                "schema_version": "chem-balance/0.1",
                "family": family,
                "parameters": parameters,
                "target": {"kind": target},
                "answer_recipe": {"kind": "normalised_coefficients"},
                "distractors": distractors,
            },
            "catalogue": _live_snapshot(family, reactions),
        }
    )


def _item(
    family: str,
    number: int,
    level: str,
    *,
    target: str,
    dimensions: dict[str, str],
    reason: str,
    reactions: list[str],
    distractors: list[dict[str, Any]],
    slots: list[str] | None = None,
) -> Item:
    return Item(
        family=family,
        number=number,
        level=level,
        target_kind=target,
        dimensions=dimensions,
        reason=reason,
        spec=_spec(
            family,
            reactions,
            distractors,
            target=target,
            slots=slots,
        ),
    )


def all_items() -> list[Item]:
    """Return the 30 reference questions in family and number order."""
    items = [
        # alkane combustion (development)
        _item(
            "alkane_combustion",
            1,
            "easy",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Methane combustion has "
                "three species and two elements, carbon then hydrogen fix the "
                "products in one pass, and the options are separated by a quick "
                "atom count."
            ),
            reactions=["comb.methane"],
            distractors=[SCALE, PERTURB("reactant:2", 1)],
        ),
        _item(
            "alkane_combustion",
            2,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "low",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion. Propane and butane "
                "have four species and three elements, the coefficients must be "
                "found in order, and each option needs a full count of one "
                "element."
            ),
            reactions=["comb.propane", "comb.butane"],
            distractors=[
                SCALE,
                PERTURB("reactant:2", 1),
                SPECIES("O2_as_O"),
            ],
        ),
        _item(
            "alkane_combustion",
            3,
            "hard",
            target="coefficient",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "high",
                "formula_structure": "low",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. Ethane and octane both "
                "pass through a fractional oxygen intermediate that must be "
                "cleared by doubling, and the coefficient options need the "
                "reduction rule as well as an atom count."
            ),
            reactions=["comb.ethane", "comb.octane"],
            slots=["reactant:2"],
            distractors=[
                PERTURB("asked", 1),
                PERTURB("asked", -1),
                SCALE,
            ],
        ),
        # alcohol combustion (held out)
        _item(
            "alcohol_combustion",
            1,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "moderate",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion. Ethanol has four "
                "species and three elements, and the hydroxy group must be read "
                "before carbon and hydrogen fix the products in order."
            ),
            reactions=["burn.ethanol"],
            distractors=[SCALE, PERTURB("reactant:2", 1)],
        ),
        _item(
            "alcohol_combustion",
            2,
            "hard",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "high",
                "formula_structure": "moderate",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. Methanol needs a "
                "fractional oxygen intermediate cleared by doubling, while "
                "butanol is a longer ordered count, so the family varies within "
                "the hard band."
            ),
            reactions=["burn.methanol", "burn.butanol"],
            distractors=[
                SCALE,
                PERTURB("reactant:2", 1),
                SPECIES("O2_as_O"),
            ],
        ),
        _item(
            "alcohol_combustion",
            3,
            "hard",
            target="coefficient",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "high",
                "formula_structure": "moderate",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. Propanol and butanol "
                "need a fractional intermediate and coefficients up to nine, "
                "and the coefficient options are separated by an atom count or "
                "the reduction rule."
            ),
            reactions=["burn.propanol", "burn.butanol"],
            slots=["reactant:2"],
            distractors=[
                PERTURB("asked", 1),
                PERTURB("asked", -1),
                SCALE,
            ],
        ),
        # element synthesis (development)
        _item(
            "element_synthesis",
            1,
            "easy",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Both reactions have three "
                "species and two elements, and a single pass fixes the product "
                "coefficient before the diatomic reactant."
            ),
            reactions=["synth.hydrogen_chloride", "synth.sodium_chloride"],
            distractors=[
                SCALE,
                PERTURB("product:1", 1),
                SKELETON,
            ],
        ),
        _item(
            "element_synthesis",
            2,
            "easy",
            target="coefficient",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. The asked diatomic "
                "coefficients are one or three, and every wrong option is "
                "rejected by one atom count."
            ),
            reactions=["synth.ammonia", "synth.magnesium_oxide"],
            slots=["reactant:2"],
            distractors=[PERTURB("asked", 1), PERTURB("asked", 2)],
        ),
        _item(
            "element_synthesis",
            3,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "moderate",
                "formula_structure": "low",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion without its fourth "
                "species. Three synthesis reactions need ordered inspection "
                "because the product coefficient fixes the metal or phosphorus "
                "first, and the options need one full count."
            ),
            reactions=[
                "synth.aluminium_oxide",
                "synth.iron_oxide",
                "synth.phosphorus_oxide",
            ],
            distractors=[
                SCALE,
                PERTURB("product:1", 1),
                SWAP("reactant:2", "product:1"),
            ],
        ),
        # decomposition (development)
        _item(
            "decomposition",
            1,
            "easy",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Both carbonates already "
                "balance with every coefficient one, so one inspection pass is "
                "enough and the wrong options fail an atom count."
            ),
            reactions=["decomp.calcium_carbonate", "decomp.magnesium_carbonate"],
            distractors=[
                SCALE,
                PERTURB("product:1", 1),
                PERTURB("reactant:1", 1),
            ],
        ),
        _item(
            "decomposition",
            2,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "moderate",
                "formula_structure": "low",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion at three species. Both "
                "chlorates need the potassium or sodium coefficient before "
                "oxygen, and one product option needs a full count."
            ),
            reactions=[
                "decomp.potassium_chlorate",
                "decomp.sodium_chlorate",
            ],
            distractors=[
                SCALE,
                PERTURB("product:2", 1),
                SWAP("product:1", "product:2"),
            ],
        ),
        _item(
            "decomposition",
            3,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "moderate",
                "formula_structure": "low",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion at three species. "
                "Silver oxide and hydrogen peroxide both need the oxide "
                "coefficient before oxygen, so the count is ordered rather than "
                "immediate."
            ),
            reactions=["decomp.silver_oxide", "decomp.hydrogen_peroxide"],
            distractors=[
                SCALE,
                PERTURB("product:2", 1),
                SWAP("product:1", "product:2"),
            ],
        ),
        # hydrate dehydration (held out, all hard)
        _item(
            "hydrate_dehydration",
            1,
            "hard",
            target="balanced_equation",
            dimensions={
                "system_size": "high",
                "balancing_procedure": "moderate",
                "formula_structure": "high",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the hard combustion. Both formulas carry a "
                "hydrate dot and a multi-digit water count, which is high "
                "formula structure, and the water coefficient needs the hydrate "
                "multiplication."
            ),
            reactions=[
                "hydrate.copper_sulfate",
                "hydrate.calcium_sulfate",
            ],
            distractors=[
                SCALE,
                PERTURB("product:2", 1),
                SWAP("product:1", "product:2"),
            ],
        ),
        _item(
            "hydrate_dehydration",
            2,
            "hard",
            target="balanced_equation",
            dimensions={
                "system_size": "high",
                "balancing_procedure": "moderate",
                "formula_structure": "high",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the hard combustion. Two hydrates with "
                "different water counts must be read as one formula each, and "
                "the product options are separated only by the multiplied water "
                "count."
            ),
            reactions=[
                "hydrate.magnesium_sulfate",
                "hydrate.barium_chloride",
            ],
            distractors=[
                SCALE,
                PERTURB("product:2", 1),
                SWAP("product:1", "product:2"),
            ],
        ),
        _item(
            "hydrate_dehydration",
            3,
            "hard",
            target="coefficient",
            dimensions={
                "system_size": "high",
                "balancing_procedure": "moderate",
                "formula_structure": "high",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. The asked water "
                "coefficients are ten and seven after multiplying the hydrate, "
                "so the learner must read the dot and then count hydrogen and "
                "oxygen."
            ),
            reactions=[
                "hydrate.sodium_carbonate",
                "hydrate.iron_sulfate",
            ],
            slots=["product:2"],
            distractors=[
                PERTURB("asked", 1),
                PERTURB("asked", -1),
                SCALE,
            ],
        ),
        # neutralisation (development)
        _item(
            "neutralisation",
            1,
            "easy",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Hydrochloric acid and "
                "sodium hydroxide balance with every coefficient one, so "
                "inspection in one pass is enough."
            ),
            reactions=["neutral.hcl_naoh"],
            distractors=[
                SCALE,
                PERTURB("reactant:1", 1),
                PERTURB("product:1", 1),
            ],
        ),
        _item(
            "neutralisation",
            2,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "high",
                "balancing_procedure": "moderate",
                "formula_structure": "moderate",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion. The sulfate and "
                "hydroxide groups force the acid coefficient before water, and "
                "each wrong option needs one element counted."
            ),
            reactions=["neutral.h2so4_naoh", "neutral.h2so4_koh"],
            distractors=[
                SCALE,
                PERTURB("reactant:2", 1),
                SWAP("reactant:1", "reactant:2"),
            ],
        ),
        _item(
            "neutralisation",
            3,
            "hard",
            target="balanced_equation",
            dimensions={
                "system_size": "high",
                "balancing_procedure": "moderate",
                "formula_structure": "high",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. Aluminium sulfate and "
                "calcium phosphate each need a group read twice, the "
                "coefficients reach six, and the balanced but scaled option must "
                "be rejected by the reduction rule."
            ),
            reactions=["neutral.h2so4_aloh3", "neutral.h3po4_caoh2"],
            distractors=[
                SCALE,
                PERTURB("reactant:1", 1),
                SWAP("product:1", "product:2"),
            ],
        ),
        # metal and acid (development)
        _item(
            "metal_acid",
            1,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "low",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion. The chloride fixes the "
                "acid first and hydrogen fixes the gas second, so the inspection "
                "is ordered even though the coefficients stay small."
            ),
            reactions=["acid.magnesium_hcl", "acid.iron_hcl"],
            distractors=[
                SCALE,
                PERTURB("reactant:1", 1),
                SPECIES("H2_as_H"),
            ],
        ),
        _item(
            "metal_acid",
            2,
            "hard",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "high",
                "formula_structure": "moderate",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. Aluminium with "
                "hydrochloric or sulfuric acid leaves a fractional hydrogen "
                "intermediate that must be cleared by doubling, and the sulfate "
                "option carries a group."
            ),
            reactions=["acid.aluminium_hcl", "acid.aluminium_h2so4"],
            distractors=[
                SCALE,
                PERTURB("reactant:1", 1),
                SPECIES("H2_as_H"),
            ],
        ),
        _item(
            "metal_acid",
            3,
            "easy",
            target="coefficient",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. The asked metal "
                "coefficients are one or two, and the two perturbed options are "
                "separated by one atom count."
            ),
            reactions=["acid.aluminium_hcl", "acid.zinc_hcl"],
            slots=["reactant:1"],
            distractors=[PERTURB("asked", 1), PERTURB("asked", 2)],
        ),
        # single displacement (development)
        _item(
            "single_displacement",
            1,
            "easy",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Iron and copper sulfate "
                "balance with every coefficient one, so one pass and a quick "
                "count are enough."
            ),
            reactions=["displace.iron_copper_sulfate"],
            distractors=[
                SCALE,
                PERTURB("product:1", 1),
                PERTURB("reactant:1", 1),
            ],
        ),
        _item(
            "single_displacement",
            2,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "low",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion. Aluminium displaces "
                "copper with coefficients up to three, and the halogen "
                "displacement needs the product coefficient before the halogen "
                "molecule."
            ),
            reactions=[
                "displace.aluminium_copper_sulfate",
                "displace.chlorine_potassium_bromide",
            ],
            distractors=[
                SCALE,
                PERTURB("product:1", 1),
                SWAP("reactant:1", "reactant:2"),
            ],
        ),
        _item(
            "single_displacement",
            3,
            "easy",
            target="coefficient",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Both alkali metals give "
                "a coefficient of two, and the options differ by one or by the "
                "reduction rule."
            ),
            reactions=["displace.sodium_water", "displace.potassium_water"],
            slots=["reactant:1"],
            distractors=[
                PERTURB("asked", 1),
                PERTURB("asked", -1),
                SCALE,
            ],
        ),
        # precipitation (held out)
        _item(
            "precipitation",
            1,
            "easy",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Silver nitrate and "
                "sodium chloride balance with every coefficient one, and the "
                "options fail a single atom count."
            ),
            reactions=["precip.silver_chloride"],
            distractors=[
                SCALE,
                PERTURB("product:1", 1),
                PERTURB("reactant:1", 1),
            ],
        ),
        _item(
            "precipitation",
            2,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "moderate",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion. Lead iodide and iron "
                "hydroxide need the metal nitrate or chloride coefficient before "
                "the hydroxide or iodide, so the count is ordered."
            ),
            reactions=["precip.lead_iodide", "precip.iron_hydroxide"],
            distractors=[
                SCALE,
                PERTURB("reactant:2", 1),
                SWAP("reactant:1", "reactant:2"),
            ],
        ),
        _item(
            "precipitation",
            3,
            "hard",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "high",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. Calcium phosphate "
                "carries a phosphate group with a coefficient of six for sodium "
                "chloride, and the balanced scaled option needs the reduction "
                "rule."
            ),
            reactions=[
                "precip.calcium_phosphate",
                "precip.iron_hydroxide",
            ],
            distractors=[
                SCALE,
                PERTURB("product:2", 1),
                SWAP("product:1", "product:2"),
            ],
        ),
        # carbonate and acid (development)
        _item(
            "carbonate_acid",
            1,
            "easy",
            target="balanced_equation",
            dimensions={
                "system_size": "low",
                "balancing_procedure": "low",
                "formula_structure": "low",
                "answer_discrimination": "low",
            },
            reason=(
                "Closest anchor is the easy synthesis. Sodium bicarbonate and "
                "hydrochloric acid already balance with every coefficient one, "
                "so inspection is immediate."
            ),
            reactions=["carbonate.sodium_bicarbonate_hcl"],
            distractors=[
                SCALE,
                PERTURB("reactant:1", 1),
                PERTURB("product:1", 1),
            ],
        ),
        _item(
            "carbonate_acid",
            2,
            "medium",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "low",
                "answer_discrimination": "moderate",
            },
            reason=(
                "Closest anchor is the medium combustion. Five species and "
                "three elements need the acid coefficient before water and "
                "carbon dioxide, and every option needs a full count."
            ),
            reactions=[
                "carbonate.calcium_hcl",
                "carbonate.magnesium_hcl",
            ],
            distractors=[
                SCALE,
                PERTURB("reactant:2", 1),
                SWAP("reactant:2", "product:2"),
            ],
        ),
        _item(
            "carbonate_acid",
            3,
            "hard",
            target="balanced_equation",
            dimensions={
                "system_size": "moderate",
                "balancing_procedure": "moderate",
                "formula_structure": "high",
                "answer_discrimination": "high",
            },
            reason=(
                "Closest anchor is the hard combustion. Calcium or potassium "
                "nitrate carries a parenthesised group, the acid coefficient "
                "must be found first, and the scaled option needs the reduction "
                "rule."
            ),
            reactions=[
                "carbonate.calcium_hno3",
                "carbonate.potassium_hno3",
            ],
            distractors=[
                SCALE,
                PERTURB("reactant:2", 1),
                SWAP("reactant:2", "product:2"),
            ],
        ),
    ]
    return items


def check_template(item: Item) -> list[str]:
    """Return every production check failure for one item."""
    failures: list[str] = []
    balance = check_balance(item.spec)
    if balance["status"] != "passed":
        failures.append(
            "balance: "
            + "; ".join(
                f"{finding['code']}: {finding['message']}"
                for finding in balance["findings"]
            )
        )
    options = check_options(item.spec)
    if options["status"] != "passed":
        failures.append(
            "options: "
            + "; ".join(
                f"{finding['code']}: {finding['message']}"
                for finding in options["findings"]
            )
        )
    return failures


def _report_evidence(tool: str, report: dict[str, Any]) -> ToolEvidence:
    return ToolEvidence(
        tool=tool,
        version="0.1.0",
        status=report["status"],
        findings=[ToolFinding.model_validate(item) for item in report["findings"]],
        details={
            key: value
            for key, value in report.items()
            if key not in {"status", "findings"}
        },
    )


def validated_item(item: Item) -> ValidatedChemistryTemplate:
    balance = check_balance(item.spec)
    options = check_options(item.spec)
    if balance["status"] != "passed" or options["status"] != "passed":
        raise ValueError(f"{item.question_id} failed its production checks")
    candidate = ChemistryTemplateCandidate(
        item=item.spec.item,
        template_id=item.template_id,
        difficulty=item.level,
        catalogue=item.spec.catalogue,
    )
    return ChemistryDomain().finalize_checked_template(
        candidate,
        [
            _report_evidence(CHEMISTRY_BALANCE_TOOL, balance),
            _report_evidence(CHEMISTRY_OPTIONS_TOOL, options),
        ],
        advisory_checks=frozenset(),
    )


def seed_zero_instance(item: Item) -> dict[str, Any]:
    instance = ChemistryDomain().generate_question(validated_item(item), seed=0)
    letters = "ABCDE"
    if len(instance.choices) > len(letters):
        raise ValueError(f"{item.question_id} has too many options")
    return {
        "question": instance.question,
        "options": [
            {"id": letter, "value": choice}
            for letter, choice in zip(
                letters[: len(instance.choices)], instance.choices, strict=True
            )
        ],
        "correct_option": letters[instance.correct_index],
    }


def load_owner_fields() -> dict[str, dict[str, Any]]:
    if not DATASET_PATH.exists():
        return {}
    previous = json.loads(DATASET_PATH.read_text())
    return {
        entry["question_id"]: {
            "owner_difficulty": entry.get("owner_difficulty"),
            "owner_dimensions": entry.get("owner_dimensions"),
            "owner_notes": entry.get("owner_notes"),
        }
        for entry in previous.get("questions", [])
    }


def build_dataset(items: list[Item]) -> dict[str, Any]:
    owners = load_owner_fields()
    questions = []
    for entry in items:
        owner = owners.get(entry.question_id, {})
        questions.append(
            {
                "question_id": entry.question_id,
                "family": entry.family,
                "target_kind": entry.target_kind,
                "split": entry.split,
                "template_id": entry.template_id,
                "template": entry.spec.model_dump(mode="json"),
                "instance": seed_zero_instance(entry),
                "proposed_difficulty": entry.level,
                "proposed_dimensions": entry.dimensions,
                "proposed_reason": entry.reason,
                "owner_difficulty": owner.get("owner_difficulty"),
                "owner_dimensions": owner.get("owner_dimensions"),
                "owner_notes": owner.get("owner_notes"),
            }
        )
    return {
        "dataset_id": "chemistry-template-difficulty-2026-11-17-chem-balance-v0.1",
        "rubric_version": RUBRIC_VERSION,
        "assessment_conditions": ASSESSMENT_CONDITIONS,
        "review_metadata": {
            "status": "proposed, AI drafted, awaiting owner review",
            "reviewer_count": 1,
            "reviewer": "project owner",
            "independent_second_rater": False,
            "note": (
                "Proposed ratings are AI drafted. They become reference labels only "
                "after the project owner reviews and fills the owner fields."
            ),
        },
        "questions": questions,
    }


def _second_ratings() -> dict[str, dict[str, Any]]:
    """Blind ratings from the second AI rater, when they have been recorded."""
    if not SECOND_RATER_PATH.exists():
        return {}
    recorded = json.loads(SECOND_RATER_PATH.read_text())
    return {rating["question_id"]: rating for rating in recorded["ratings"]}


def render_review_sheet(dataset: dict[str, Any]) -> str:
    second = _second_ratings()
    lines = [
        "# Chemistry difficulty review sheet",
        "",
        "Rubric version: `chem-balance-v0.1`.",
        "",
        "Proposed ratings are AI drafted and become reference labels only after",
        "owner review. For each item, read the question and options first, then",
        "compare your own rating with the ratings below it. Rater A drafted the",
        "proposal. Rater B rated blind, without seeing rater A.",
        "",
    ]
    for entry in dataset["questions"]:
        lines.extend(
            [
                f"## {entry['question_id']}",
                "",
                f"Family: `{entry['family']}`  ",
                f"Target kind: `{entry['target_kind']}`  ",
                f"Split: `{entry['split']}`",
                "",
                f"**Question.** {entry['instance']['question']}",
                "",
            ]
        )
        for option in entry["instance"]["options"]:
            marker = (
                " (correct)"
                if option["id"] == entry["instance"]["correct_option"]
                else ""
            )
            lines.append(f"- {option['id']}. {option['value']}{marker}")
        lines.extend(
            [
                "",
                f"Correct option: **{entry['instance']['correct_option']}**",
                "",
                f"Proposed level: **{entry['proposed_difficulty']}**  ",
                "Proposed dimensions: "
                + ", ".join(
                    f"{name}={value}"
                    for name, value in entry["proposed_dimensions"].items()
                ),
                "",
                f"Proposed reason: {entry['proposed_reason']}",
                "",
            ]
        )
        rating = second.get(entry["question_id"])
        if rating is not None:
            lines.extend(
                [
                    f"Rater B level: **{rating['difficulty']}**"
                    f" (confidence {rating['confidence']:.2f})  ",
                    "Rater B dimensions: "
                    + ", ".join(
                        f"{name}={value}"
                        for name, value in rating["dimensions"].items()
                    ),
                    "",
                    f"Rater B reason: {rating['reason']}",
                    "",
                ]
            )
        lines.extend(
            [
                "Your level:",
                "",
                "Your dimensions:",
                "",
                "Notes:",
                "",
                "---",
                "",
            ]
        )
    return "\n".join(lines)


def main() -> None:
    items = all_items()
    failures: list[str] = []
    for entry in items:
        problems = check_template(entry)
        if problems:
            failures.append(f"{entry.question_id}: " + " | ".join(problems))
    if failures:
        raise SystemExit("template checks failed:\n" + "\n".join(failures))

    dataset = build_dataset(items)
    DATASET_DIR.mkdir(parents=True, exist_ok=True)
    DATASET_PATH.write_text(json.dumps(dataset, indent=2) + "\n")
    REVIEW_PATH.write_text(render_review_sheet(dataset))
    print(f"wrote {len(dataset['questions'])} questions to {DATASET_PATH}")
    print(f"wrote review sheet to {REVIEW_PATH}")


if __name__ == "__main__":
    main()
