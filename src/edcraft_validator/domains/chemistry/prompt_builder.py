"""Build chemistry-domain prompts and the structured LLM request."""

from __future__ import annotations

from edcraft_validator.domains.chemistry.catalogue import Catalogue, load_catalogue
from edcraft_validator.domains.chemistry.chemistry_schemas import (
    ChemistryTemplateContent,
    ChemistryTemplateRequest,
)
from edcraft_validator.domains.chemistry.chemistry_types import (
    MAX_DISTRACTORS,
    MAX_REACTIONS,
    MIN_DISTRACTORS,
)
from edcraft_validator.domains.chemistry.options import format_equation
from edcraft_validator.llm.llm_contracts import (
    PlannedGenerationResponse,
    StructuredGenerationRequest,
)
from edcraft_validator.validation.distractor_pool import SURPLUS_RECIPES

CHEMISTRY_TEMPLATE_PROMPT_VERSION = "chemistry-template-v5"

CHEMISTRY_TEMPLATE_SYSTEM_PROMPT = """\
Generate one reusable chemistry balancing template and recommend its fixed
validation checks in the same structured response. Do not generate one concrete
question. The local application derives identity, difficulty and question type;
you author the reusable task and its wrong choices.

Return one item in the `item` field.

CATALOGUE AND REACTIONS
- Choose one family and 1 to 16 reaction ids ONLY from the catalogue listed
  in the user message. Never invent species or formulas, and never use a
  reaction from another family.
- `item.family` is the chosen family id. The `reaction` parameter's values are
  the chosen reaction ids in the order they should be expanded.
- Give the template variety. Each generated question uses one reaction from the
  list, so a template with one reaction repeats the same question for every
  seed. When the family lists several reactions that fit the request and the
  requested difficulty, declare several of them (at least three where the family
  has them, and all suitable ones is fine). Declare a single reaction only when
  the request names one specific reaction. Every listed reaction must still
  suit the request, and the pool must support one fixed set of distractors that
  works for all of them.
- The application recomputes the balance of every listed reaction from the
  embedded catalogue snapshot, so your recipes never supply coefficients or
  species.
- The application adds the chosen family's curated description as the context
  sentence before the question. You do not write that sentence or any other
  learner-facing prose.

TARGETS
- `item.target.kind` is `balanced_equation` or `coefficient`.
- `balanced_equation` asks the learner to balance the whole equation. It declares
  only the `reaction` parameter.
- `coefficient` asks for one coefficient. It declares the `reaction` parameter
  and exactly one `species` parameter whose values are slots such as
  `reactant:2` or `product:1`.
- Slots are one-indexed: `reactant:N` on the left and `product:N` on the right.
  Every slot you name, in parameters or recipes, must exist in every reaction of
  the family.
- The value `asked` is allowed only for the coefficient target and refers to the
  slot declared by the `species` parameter.

DISTRACTOR RECIPES
- `item.answer_recipe` is always `{"kind": "normalised_coefficients"}`.
- Provide exactly the stated number of candidate distractor recipes, including
  the surplus alternatives. Order them by plausible misconceptions. Each has
  one closed recipe kind, a
  `misconception` tag and an optional short `reason`:
  - `perturb_coefficient`: `slot` (a slot or `asked`) and `delta` in
    -2, -1, 1, 2. Misconception `unbalanced_element`.
  - `scale_balanced`: `factor` 2 or 3. Misconception
    `non_reduced_coefficients`.
  - `skeleton_coefficients`: no arguments. Misconception `unbalanced_skeleton`.
  - `swap_coefficients`: `slot_a` and `slot_b` (slots or `asked`, and they must
    differ). Misconception `misassigned_coefficients`.
  - `swap_species`: `variant`, one of the variants declared by every reaction in
    the domain. Misconception `wrong_species`.
- `swap_species` is available only for the equation target. Every reaction in the
  domain must declare the named variant.
- The application selects one fixed set of the requested size. Make sure that
  enough candidate recipes yield wrong and distinct options for every reaction
  and asked slot. Offer alternatives for recipes that may collide. For example, avoid
  `skeleton_coefficients` when a skeleton is already the reduced balance, and
  avoid perturbations that can reach zero or duplicate another option.

RENDERING
- The application renders the stem: the family description, then the task and the
  instruction "Use the smallest whole-number coefficients." Do not write any
  part of it.

CHECK PLAN
- Select a nonempty fixed subset of the available MCP tools using their supplied
  descriptions. Use each tool name at most once and do not invent names. Supply
  each selected check's model-owned arguments using its planning schema; use {}
  for checks without model-owned arguments.
- The application always runs chemistry_verify_balance and
  chemistry_verify_options, whether or not you select them. They recompute every
  balance and prove every option over the declared reaction grid.
- Select assess_template_difficulty and assess_template_relevance. They are
  advisory evidence for educator review and never block a technically checked
  template. The difficulty rubric is provisional and uncalibrated.
"""

RESPONSE_GUIDANCE = """\
Use native JSON values. Reaction values are catalogue ids such as "comb.methane".
Distractors are objects such as {"kind": "scale_balanced", "factor": 2,
"misconception": "non_reduced_coefficients"}.
"""


def build_chemistry_generation_request(
    request: ChemistryTemplateRequest,
) -> StructuredGenerationRequest[PlannedGenerationResponse[ChemistryTemplateContent]]:
    """Return the provider-independent chemistry proposal contract."""
    catalogue = load_catalogue()
    user_prompt = f"""\
Author request (preserve its meaning):
{request.prompt}

Requested difficulty: {request.difficulty}
Required usable distractors: {request.num_distractors}
Candidate distractor recipes to supply: {request.num_distractors + SURPLUS_RECIPES}
Supported distractor range: {MIN_DISTRACTORS} to {MAX_DISTRACTORS}

Catalogue version: {catalogue.catalogue_version}

Families and reactions (choose one family and 1 to {MAX_REACTIONS} reactions from it):
{render_catalogue(catalogue)}
"""

    return StructuredGenerationRequest(
        revise_from_authored_pool=True,
        messages=[
            {"role": "system", "content": CHEMISTRY_TEMPLATE_SYSTEM_PROMPT},
            {"role": "user", "content": f"{user_prompt}\n{RESPONSE_GUIDANCE}"},
        ],
        response_model=PlannedGenerationResponse[ChemistryTemplateContent],
        prompt_version=f"{CHEMISTRY_TEMPLATE_PROMPT_VERSION}+response-v1",
        schema_name="template_proposal_and_check_plan",
        check_argument_models=(),
    )


def render_catalogue(catalogue: Catalogue) -> str:
    """List every family and reaction so the model can only copy real ids."""
    lines: list[str] = []
    for family in catalogue.families:
        reactions = [
            reaction for reaction in catalogue.reactions if reaction.family == family.id
        ]
        lines.append(
            f"- {family.id} — {family.title} "
            f"({family.reactant_count} reactants -> "
            f"{family.product_count} products)"
        )
        for reaction in reactions:
            variants = ", ".join(sorted(reaction.variants)) or "none"
            skeleton = format_equation(
                reaction.reactants,
                reaction.products,
                [1] * (len(reaction.reactants) + len(reaction.products)),
            )
            lines.append(f"  - {reaction.id}: {skeleton} (variants: {variants})")
    return "\n".join(lines)


__all__ = [
    "CHEMISTRY_TEMPLATE_PROMPT_VERSION",
    "CHEMISTRY_TEMPLATE_SYSTEM_PROMPT",
    "RESPONSE_GUIDANCE",
    "build_chemistry_generation_request",
    "render_catalogue",
]
