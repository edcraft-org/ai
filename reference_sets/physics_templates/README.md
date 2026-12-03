# Physics template difficulty reference set

Use **[dataset.json](dataset.json)** as the single current reference set for
physics template difficulty. It contains 30 concrete seed-0 questions drawn
from 10 template families, rated against the provisional
[`physics-1d-v0.1` rubric](../../docs/physics-difficulty-rubric.md) under the
`calculator-untimed-v0.1` assessment conditions.

The ratings in this checkout are **proposed and AI drafted**. They become
reference labels only after the project owner reviews the items and fills the
owner fields. They are not calibrated against learner responses, and they do not
establish independent reviewer agreement.

## Counts

| Difficulty | Questions |
| --- | ---: |
| Easy | 9 |
| Medium | 11 |
| Hard | 10 |

| Split | Families | Questions |
| --- | ---: | ---: |
| `development` | 7 | 21 |
| `held_out` | 3 | 9 |

Every family keeps all three of its questions in one split. Both splits cover
all three levels, so the held-out group is not restricted to one part of the
scale. The split is by family, not by question, which keeps variants of the same
template structure together. The development split contains seven questions at
each level.

## Family coverage

| Family | Target | Answer form | Split | Easy | Medium | Hard |
| --- | --- | --- | --- | ---: | ---: | ---: |
| `acceleration-single-force` | `acceleration` | `signed_component` | development | 3 | 0 | 0 |
| `acceleration-opposing-forces` | `acceleration` | `magnitude_and_direction` | development | 0 | 3 | 0 |
| `acceleration-three-forces` | `acceleration` | `signed_component` | development | 0 | 0 | 3 |
| `acceleration-from-net-force` | `acceleration` | `magnitude_and_direction` | development | 3 | 0 | 0 |
| `net-force-single` | `net_force` | `magnitude_and_direction` | held_out | 2 | 1 | 0 |
| `net-force-leftward` | `net_force` | `signed_component` | development | 1 | 2 | 0 |
| `mass-single` | `mass` | `magnitude` | held_out | 0 | 3 | 0 |
| `mass-two-forces` | `mass` | `magnitude` | development | 0 | 2 | 1 |
| `missing-force-single` | `missing_force` | `magnitude` | development | 0 | 0 | 3 |
| `missing-force-two-known` | `missing_force` | `magnitude` | held_out | 0 | 0 | 3 |

The set covers all four answer targets and all three answer forms. Each family
keeps one structural anchor, such as a net force supplied directly, two
collinear forces or an unknown force to isolate. Its three questions vary the
parameter values, the displayed precision and the option design while keeping
that structure. As a result, some families contribute all their questions at one
level. The set as a whole still spans easy, medium and hard, and both splits
cover every level.

## Fields

The dataset records its identifier, rubric version and assessment conditions
once, followed by `questions`. Each question contains:

| Field | Purpose |
| --- | --- |
| `question_id` | Stable identifier of the form `<family>-<nn>`. |
| `family` | Template family, used for the split. |
| `target` | One of `acceleration`, `net_force`, `mass` or `missing_force`. |
| `answer_form` | One of `signed_component`, `magnitude_and_direction` or `magnitude`. |
| `split` | `development` or `held_out`. |
| `template` | Complete `PhysicsTemplateSpec` with parameters, body and three distractors. |
| `instance` | Seed-0 production render with the question, four options, the correct option, the answer and the parameter combination. |
| `proposed_difficulty` | Proposed overall level, `easy`, `medium` or `hard`. |
| `proposed_dimensions` | Proposed ratings for model set-up, relation use, direction reasoning and answer discrimination. |
| `proposed_reason` | The nearest rubric anchor and the structural evidence for the proposal. |
| `owner_difficulty`, `owner_dimensions`, `owner_notes` | Null until the project owner reviews the item. |

Each distractor carries a misconception tag and a short reason. The tags are
hypotheses about likely errors, not evidence from learner responses. The
dimension names follow the rubric: `model_setup`, `relation_use`,
`direction_reasoning` and `answer_discrimination`.

## Construction

**[build_physics_reference_set.py](../../scripts/build_physics_reference_set.py)**
constructs every template in code. For each template the builder runs the three
production checks, `physics_verify_item`, `physics_validate_options` and
`physics_verify_text`, and stops if any check fails. It then renders the seed-0
question with `generate_physics_question` and stores that render beside the
template.

All arithmetic in the checks stays in exact fractions. Every declared parameter
domain has at most 27 combinations, so the property checker sweeps the whole
domain rather than sampling it. The builder makes no model, network, MCP or
worker call. Rebuilding is deterministic, and owner fields are preserved by
`question_id` so a review is not overwritten.

## Review status

One AI drafter proposed the ratings. No independent second rater has rated the
items, and no learner responses have been collected. The review sheet in this
directory gives the owner a place to record a level, dimension ratings and
notes. The proposed ratings remain advisory until that review is complete.

## Limits

- The rubric is provisional and uncalibrated. Its level boundaries are EdCraft
  conventions, not measured thresholds.
- The set models one body of constant positive mass on one horizontal axis under
  `F_net = m a`. Weight, gravity, friction coefficients, angles and other force
  families are outside the pilot.
- The dataset stores one seed-0 render per template. It is a representative
  expansion, not a sample of every question the template can generate.
- The checks establish exact answers and usable options over the declared
  parameter domains. They do not establish that the distractors are plausible to
  learners, and the misconception tags remain hypotheses.
- The stem check uses deny-lists for common unchecked claims. A claim worded
  outside those lists is not caught.
- The proposed levels follow structural anchors. A single high dimension does
  not by itself make an item hard, so level labels should be read with the
  recorded dimensions and reasons.

## Second AI rater

`astra-ratings.json` holds blind ratings from Codex `gpt-6-astra` (19 November 2026,
reasoning effort high, read-only, structured output), which did not see the
proposals. Its prompt is `astra-prompt.md`, which contains only the rubric and the
questions with their options and keys. Both raters are AI models, so their agreement
measures rubric consistency between models. It says nothing about human or learner
difficulty.

| Proposal (rater A) | Astra easy | Astra medium | Astra hard |
| --- | ---: | ---: | ---: |
| easy | 9 | 0 | 0 |
| medium | 4 | 7 | 0 |
| hard | 0 | 4 | 6 |

Exact agreement 0.73, adjacent agreement 1.00, quadratic-weighted kappa 0.79 and
Krippendorff's alpha (interval) 0.79. Per-dimension exact agreement: model set-up
1.00, relation use 0.90, direction reasoning 0.90 and answer discrimination 0.70.
Every disagreement is one level, and in every case Astra rated lower than the
proposal (4 medium to easy, 4 hard to medium). The owner's labels decide the
reference.

## Regenerating

```bash
uv run python scripts/build_physics_reference_set.py
uv run pytest -q tests/test_physics_reference_set.py
```

The first command rewrites `dataset.json` and `review-sheet.md` from the code in
the builder. The second command checks the stored dataset against a fresh
build, including the seed-0 renders and the three production checks.
