# Chemistry template difficulty reference set

Use **[dataset.json](dataset.json)** as the single current reference set for
chemistry template difficulty. It contains 30 concrete seed-0 questions drawn
from the 10 catalogue reaction families, rated against the provisional
[`chem-balance-v0.1` rubric](../../docs/chemistry-difficulty-rubric.md) under
the paper conditions recorded in the dataset.

The ratings in this checkout are **proposed, AI drafted, awaiting owner review**.
They become reference labels only after the project owner reviews the items and
fills the owner fields. They are not calibrated against learner responses.

## Counts

| Difficulty | Questions |
| --- | ---: |
| Easy | 10 |
| Medium | 10 |
| Hard | 10 |

| Split | Families | Questions |
| --- | ---: | ---: |
| `development` | 7 | 21 |
| `held_out` | 3 | 9 |

Every family keeps all three of its items in one split. Both splits cover all
three levels, so the held-out group is not restricted to one part of the scale.
The split is by family, not by item, which keeps variants and asked slots of the
same reaction family together.

There are 24 balanced-equation items and 6 coefficient items. The coefficient
target is used where a single asked slot gives a clean discrimination question
without reducing the family to one reaction.

## Family coverage

| Family | Split | Easy | Medium | Hard | Target mix |
| --- | --- | ---: | ---: | ---: | --- |
| `alkane_combustion` | development | 1 | 1 | 1 | equation, equation, coefficient |
| `alcohol_combustion` | held_out | 0 | 1 | 2 | equation, equation, coefficient |
| `element_synthesis` | development | 2 | 1 | 0 | equation, coefficient, equation |
| `decomposition` | development | 1 | 2 | 0 | equation, equation, equation |
| `hydrate_dehydration` | held_out | 0 | 0 | 3 | equation, equation, coefficient |
| `neutralisation` | development | 1 | 1 | 1 | equation, equation, equation |
| `metal_acid` | development | 1 | 1 | 1 | equation, equation, coefficient |
| `single_displacement` | development | 2 | 1 | 0 | equation, equation, coefficient |
| `precipitation` | held_out | 1 | 1 | 1 | equation, equation, equation |
| `carbonate_acid` | development | 1 | 1 | 1 | equation, equation, equation |

Three families do not support the full easy, medium and hard range with these
reactions, so their three items repeat a level rather than forcing an item that
the rubric cannot defend:

- `alcohol_combustion` has no easy item because ethanol still needs ordered
  inspection and the other alcohols clear a fractional oxygen intermediate.
- `element_synthesis` and `single_displacement` have no hard item because every
  reaction has at most four species and the coefficients are found by ordered
  inspection with no fraction to clear and no group to expand.
- `decomposition` has no hard item because its reactions have at most three
  species and simple subscripts.
- `hydrate_dehydration` has no easy or medium item because the rubric rates a
  hydrate as high formula structure. All three items therefore sit in the hard
  band, with the coefficient item carrying the larger water counts.

## Fields

The dataset records its identifier, rubric version and assessment conditions
once, followed by `questions`. Each question contains:

| Field | Purpose |
| --- | --- |
| `question_id` | Stable identifier of the form `<family>-<nn>`. |
| `family` | Catalogue reaction family, used for the split. |
| `target_kind` | `balanced_equation` or `coefficient`. |
| `split` | `development` or `held_out`. |
| `template_id` | Stable production identity, `chemistry.reference.<question_id>`. |
| `template` | Complete `ChemistryTemplateSpec` with the item and its embedded catalogue snapshot. |
| `instance` | Seed-0 production render with the question, options and correct option. |
| `proposed_difficulty` | Proposed overall level, `easy`, `medium` or `hard`. |
| `proposed_dimensions` | Proposed ratings for system size, balancing procedure, formula structure and answer discrimination. |
| `proposed_reason` | The nearest rubric anchor and the structural evidence for the proposal. |
| `owner_difficulty`, `owner_dimensions`, `owner_notes` | Null until the project owner reviews the item. |

Each distractor recipe carries a misconception tag and is evaluated from the
embedded catalogue snapshot. The tags are hypotheses about likely errors, not
evidence from learner responses. The instance has three or four options because
some templates keep two distractors and others keep three.

## Construction and checks

[`scripts/build_chemistry_reference_set.py`](../../scripts/build_chemistry_reference_set.py)
builds every template in code and runs the production checks before writing
anything:

1. `check_balance` compares each embedded reaction with the live catalogue and
   recomputes the unique positive reduced balance.
2. `check_options` proves the key and every distractor for every declared
   reaction and asked slot. A small grid is enumerated completely and a larger
   grid is sampled with the production budget and seed 0.
3. The passing reports are finalised through
   `ChemistryDomain().finalize_checked_template`, so the saved coverage comes
   from the option check and evidence is packaged exactly as production does.
4. The seed-0 instance is rendered with `generate_chemistry_question`, the same
   path used in production. Generation makes no model, MCP or network call.

The script fails without writing the dataset if any check fails. It preserves
filled owner fields by `question_id`, so a rebuild does not overwrite review
work. Difficulty is judged from the structure of the task, not from the size of
the numbers alone.

## Review status

The rubric's validation plan asks for two or three independent chemistry
teachers or tutors. This set has one reviewer, the project owner, and no
independent human second rater. A blind second AI rater is described under
"Second AI rater". The proposed ratings were drafted with AI assistance and have
not been independently adjudicated by a human. `review-sheet.md` presents each
item, its options, the verified answer and the proposal so the owner can record a
level, dimensions and notes.

Until the owner fields are filled, treat these labels as advisory evidence for
educator review. Do not use them as measured learner difficulty or as an
accuracy threshold.

## Second AI rater

`astra-ratings.json` holds blind ratings from Codex `gpt-6-astra` (19 November 2026), which did
not see the proposals. Its prompt is `astra-prompt.md`, which carries only the rubric and the
questions with their options, and Codex ran from an empty directory so it could not read this
dataset. Both raters are AI models, so their agreement measures rubric consistency between
models, not human or learner difficulty.

| Proposal (rater A) | Astra easy | Astra medium | Astra hard |
| --- | ---: | ---: | ---: |
| easy | 8 | 2 | 0 |
| medium | 4 | 5 | 1 |
| hard | 3 | 5 | 2 |

Exact agreement 0.50, adjacent agreement 0.90, quadratic-weighted kappa 0.37 and
Krippendorff's alpha (interval) 0.34. Per-dimension exact agreement: system size 0.57,
balancing procedure 0.53, formula structure 0.67 and answer discrimination 0.40. Astra rated
15 items easy, 12 medium and 3 hard, against the proposal's 10 of each. It confirmed 2 of the
10 proposed hard items.

The largest disagreement is the three hydrate items. The proposal rated them hard because the
rubric scores a hydrate as high formula structure, while Astra rated all three easy because
the salt ratio is fixed at 1:1 and the water count is read directly from the formula. This
suggests the rubric's formula-structure dimension overweights hydrate notation. The owner's
labels decide the reference.

## Known limitations

- The balance check proves element conservation and a unique positive reduced
  solution. It does not prove that the reaction actually occurs under any
  condition.
- Distractor plausibility is judged from misconception tags and structural
  checks. The checker proves that an option is wrong and distinct, not that a
  learner would find it tempting.
- The set uses the typical concrete expansion of each declared reaction and slot
  family. It does not claim that every combination has the same demand.
- The held-out split has only three families and nine questions, so a held-out
  estimate is coarse and its intervals would be wide.
- Ratings are uncalibrated and rest on one reviewer. No learner response data is
  used.
- Some items have three options rather than four because a second distractor is
  the only one that stays wrong and distinct for every declared reaction.

## Regenerating

```bash
uv run python scripts/build_chemistry_reference_set.py
uv run pytest -q tests/test_chemistry_reference_set.py
```

The tests check the dataset shape, the production checks for all 30 templates,
the stored seed-0 instances against a fresh render, the level and split counts,
owner field preservation, identical regeneration and the review sheet.
