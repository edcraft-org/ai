# Biology template difficulty reference set

Use **[dataset.json](dataset.json)** as the single current reference set for
biology template difficulty. It contains 30 concrete seed-0 questions drawn
from 10 monohybrid template families, rated against the provisional
[`bio-mono-v0.1` rubric](../../docs/biology-difficulty-rubric.md) under the
`paper-no-calculator-v0.1` assessment conditions.

The ratings in this checkout are **proposed and AI drafted**. They become
reference labels only after the project owner reviews the items and fills the
owner fields. They are not calibrated against learner responses.

## Counts

| Difficulty | Questions |
| --- | ---: |
| Easy | 10 |
| Medium | 12 |
| Hard | 8 |

| Split | Families | Questions |
| --- | ---: | ---: |
| `development` | 7 | 21 |
| `held_out` | 3 | 9 |

Every family keeps all three of its items in one split. Both splits cover all
three levels, so the held-out group is not restricted to one part of the scale.
The split is by family, which keeps variants of the same template
together.

## Family coverage

| Family | Question kind | Split | Easy | Medium | Hard |
| --- | --- | --- | ---: | ---: | ---: |
| `genotype-probability` | `probability` | development | 2 | 1 | 0 |
| `phenotype-probability` | `probability` | development | 1 | 2 | 0 |
| `test-cross-probability` | `probability` | development | 1 | 2 | 0 |
| `self-cross-probability` | `probability` | held_out | 1 | 0 | 2 |
| `expected-genotype-count` | `expected_count` | development | 1 | 2 | 0 |
| `expected-phenotype-count` | `expected_count` | development | 1 | 2 | 0 |
| `conditional-genotype-probability` | `probability` | development | 0 | 0 | 3 |
| `conditional-genotype-count` | `expected_count` | held_out | 0 | 0 | 3 |
| `genotype-ratio` | `ratio` | development | 2 | 1 | 0 |
| `phenotype-ratio` | `ratio` | held_out | 1 | 2 | 0 |

The set covers the three requested question kinds. No family contributes one
item at each level, because the rubric's level anchors are tied to the cross
structure and to conditioning rather than to the question kind alone.

- `conditional-genotype-probability` and `conditional-genotype-count` are
  entirely hard. Conditioning changes the denominator, so none of their items
  is a single reading from an unconditioned square.
- The unconditioned probability, count and ratio families top out at medium.
  Making one of their items hard would require adding a condition, which is the
  work of the two conditional families.
- `self-cross-probability` uses one easy item and two hard items without a
  medium item. A self-cross of a heterozygote has only two non-degenerate
  conditional genotype targets, and both are hard. The easy item self-crosses
  a homozygote, so every offspring has the parent genotype. An unconditioned
  heterozygous self-cross would repeat the medium `genotype-probability` item.
- `test-cross-probability` uses one easy item and two medium items without a
  hard item. Conditioning a test cross on a phenotype fixes the offspring
  genotype class, so the conditional form collapses to a certainty and is not a
  defensible hard item.
- `genotype-probability` and `genotype-ratio` use two easy items each. Two
  distinct homozygous-parent structures are included to keep easy coverage
  while the heterozygous forms supply the medium items.

## Fields

The dataset records its identifier, rubric version and assessment conditions
once, followed by `questions`. Each question contains:

| Field | Purpose |
| --- | --- |
| `question_id` | Stable identifier of the form `<family>-<nn>`. |
| `family` | Template family, used for the split. |
| `question_kind` | One of `probability`, `expected_count` or `ratio`. |
| `split` | `development` or `held_out`. |
| `template` | Complete `MonohybridTemplateSpec` with parameters, cross, question, text and exactly three distractors. |
| `instance` | Seed-0 `BiologyQuestionInstance` with the question, four choices, correct index, answer, parameters and the reviewer-only square evidence. |
| `proposed_difficulty` | Proposed overall level, `easy`, `medium` or `hard`. |
| `proposed_dimensions` | Proposed ratings for cross complexity, mapping steps, conceptual demand and answer discrimination. |
| `proposed_reason` | The nearest rubric anchor and the structural evidence for the proposal. |
| `owner_difficulty`, `owner_dimensions`, `owner_notes` | Null until the project owner reviews the item. |

Each distractor carries a misconception tag and a short reason. The tags are
hypotheses about likely errors without evidence from learner responses. Every
organism is hypothetical and every trait is invented for this set.

## Construction and checks

[`scripts/build_biology_reference_set.py`](../../scripts/build_biology_reference_set.py)
builds every template in code and runs the production checks before writing
anything:

1. `check_template(aspect="cross")` re-derives the key for the checked parameter
   domain and compares every claimed example with it.
2. `check_template(aspect="options")` computes every distractor for the same
   domain and applies the range, key-collision and pairwise-distinctness rules.
3. `biology_fidelity_plugin().check_anchors` runs the deterministic text rules
   on every representative variant.
4. `equivalent(subject, identity_reconstruction(subject))` runs the identity
   parse-back comparison offline, so a role or target error in the text is
   caught without a model call.
5. The seed-0 instance is rendered with `generate_biology_question`, the same
   path used in production.

The script fails without writing the dataset if any check fails. It preserves
filled owner fields by `question_id`, so a rebuild does not overwrite review
work. Difficulty is judged from the structure of the task rather than the size of
the numbers, which stay small by design.

## Review status

The rubric's validation plan asks for two or three independent biology teachers
or tutors. This set has one reviewer, the project owner, and no independent human
second rater. The proposed ratings were drafted with AI assistance and have not
been independently adjudicated. `review-sheet.md` presents each item, its
options, the verified answer and the proposal so the owner can record a level,
dimensions and notes.

Until the owner fields are filled, treat these labels as advisory evidence for
educator review. Do not use them as measured learner difficulty or as an
accuracy threshold.

## Known limitations

- The build is offline and makes no model calls. Prose fidelity therefore uses
  the deterministic anchor checks and the identity parse-back comparison only.
  The blind model parse-back step of the production fidelity gate is not run,
  so prose agreement is weaker than a production authoring pass would provide.
- The set samples the declared parameter families at representative
  combinations. It does not claim that every combination has the same demand.
- Several easy items use `fixed_value` distractors because the structural rules
  collapse to the key on a single-outcome cross. Those options are hypotheses
  about likely errors rather than learner evidence.
- Ratio questions cannot carry a condition in `bio-mono/0.1`, so the ratio
  families cannot contribute hard conditional items.
- Ratings are uncalibrated and rest on one reviewer.
- The split is by family, so the held-out group has only three families and its
  level counts are uneven.

## Regenerating

```bash
uv run python scripts/build_biology_reference_set.py
uv run pytest -q tests/test_biology_reference_set.py
```

The tests check the dataset shape, the production checks for all 30 templates,
the stored seed-0 instances against a fresh render, the level and split counts,
owner field preservation and the review sheet.

## Second AI rater

`astra-ratings.json` holds blind ratings from Codex `gpt-6-astra` (19 November
2026). It ran in an empty working directory and saw only the rubric and the
seed-0 questions with their options (`astra-prompt.md`), never the proposed
ratings. Both raters are AI models, so their agreement measures how
consistently two models apply this rubric. It is not evidence of human or
learner difficulty. `review-sheet.md` shows rater B beside each proposal.

| Proposal (rater A) | Codex easy | Codex medium | Codex hard |
| --- | ---: | ---: | ---: |
| easy | 7 | 3 | 0 |
| medium | 0 | 12 | 0 |
| hard | 0 | 0 | 8 |

Exact agreement 0.90, adjacent agreement 1.00, quadratic-weighted kappa 0.91
and Krippendorff's alpha (interval) 0.91 over 30 items. Per-dimension exact
agreement: cross complexity 0.97, mapping steps 0.83, conceptual demand 0.73
and answer discrimination 0.97. All three disagreements are proposed-easy ratio
items (`genotype-ratio-01`, `genotype-ratio-02`, `phenotype-ratio-01`) that
Codex rated medium because the options require telling genotype labels from
phenotype labels.

Agreement is much higher than for the mathematics set (exact 0.43). The pilot
domain is narrow and the rubric maps cross structure to a level almost
directly, which makes two AI raters likely to agree. Thirty items give wide
uncertainty, and the owner's labels decide the reference. The statistics are
computed by `scripts/reference_agreement.py`:

```bash
uv run python scripts/reference_agreement.py reference_sets/biology_templates/dataset.json reference_sets/biology_templates/astra-ratings.json
```
