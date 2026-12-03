# Chemistry domain

New teacher requests use `chemistry-authored/1.0`. The author model supplies the
student-facing wording, formulas, question target and any variable amounts or
counts. The application inserts the concrete givens into the wording. For each
variant, the **execution engine** runs the appropriate **operations** to derive
the **reference answer** from those givens and the target.

- Formal balancing derives the smallest positive coefficient vector from the
  displayed neutral reaction skeleton using exact atom conservation. The
  author can supply a fixed skeleton or construct a varying skeleton from
  formula fragments and subscripts that depend on a repeat count.
- Counting atoms parses the formula and multiplies the selected element count
  by the displayed number of formula units. A valid element absent from the
  formula has a count of zero.
- Theoretical yield checks the displayed balance, derives the limiting extent
  from two initial reactant amounts in `mol` or `mmol`, and multiplies it by
  the selected product coefficient. The stem stipulates that the displayed
  reaction goes to completion without side reactions.

Conservation establishes whether the displayed species can be balanced. Claims
about whether those reactants actually form those products require separate
chemical evidence. Tasks needing that evidence, original drawings, or other
unsupported operations return a reason that identifies the missing check.

The **correctness check** compares the author's proposed answer with the exact
reference answer. The application selects a fixed set of distinct wrong choices
from the author's `n + 3` recipes and checks the retained options for collisions
in both exact values and displayed answers. These checks cover sampled and
boundary inputs and run again for each seeded expansion. The teacher preview
shows the givens, assumptions, target and the execution engine's calculation so
the teacher can review the author's wording. Difficulty and relevance are advisory.
Uploaded lecture text must identify the chemical operation used in the question.
Exam text supplies the style reference. A correct fixed balancing exercise
does not by itself make a reusable template; the normal authoring route tests
for distinct problems before allowing approval.

## Historical formats

The `chem-concept/0.1` schema selects original textbook contexts from a
versioned catalogue. It has two contexts per family across all 13 numbered H2
9476 topics, with separate families for both aqueous-equilibrium and all ten
organic subsections. The content check authenticates the embedded contexts and
the options check verifies the fixed selected choices. This covers selected
MCQ outcomes in each topic. [SEAB 2026 H2 Chemistry 9476 syllabus](https://isomer-user-content.by.gov.sg/334/4dd1835f-d26b-4967-a4c5-657c92a60767/9476_y26_sy.pdf)

Vetted calculation contexts in `chem-h2-9476-concepts/0.3` derive their keys
from the classroom data before the catalogue is used. Explicit skills and
recognised calculation requests constrain the proposal to the applicable
cases. A matched request for both unknown-step and overall reduction
potentials requires both targets. For each hard case, learners apply
`ΔG° = −nFE°` to the successive reductions, then compare the derived
potential with another couple to determine the cathode. Two retained wrong
choices each agree with exactly one part of the key. Easy cell-voltage
questions supply both electrode roles and ask for the signed difference.

Medium solubility conversion uses pure water, stipulated assumptions and
balanced dissolution equations for calcium sulfate and calcium fluoride.
Conversion can require the solubility product or its inverse, depending on the
request. Precipitation cases instead give the dissolved ion concentrations to
calculate and compare the ionic product with `Ksp`. Four-option proposals
submit six vetted distractor indices and retain three. Paired questions also
support two distractors. Earlier saved snapshots continue to replay from their
embedded content.

A supplied numerical `Ksp` restricts eligible cases to that exact value across
decimal and scientific notation. A recognised precipitate name or formula
restricts the precipitation cases to that substance. Explicit inputs beyond the
verified cases produce an unsupported-request outcome.
For direct cell calculations, recognised electrode symbols and ion charges
restrict the available pairs. Values written in volts restrict the tabulated
potentials offered with those electrodes.

Catalogue `chem-h2-9476-concepts/0.4` adds cases that identify the conjugate
base of a named acid in a proton-transfer equation and derive a numerical
half-life from concentration and time. It also adds tabulated versions of the
successive reduction questions. The generated question carries both columns and
the review interface renders them as a table.

When Chemistry resolves the requested operation to specific verified cases,
the author receives those stems and the concept proposal schema. The usual
content and option checks still run. Requests that need the author to choose
the operation use the full catalogue and proposal schema.

The `chem-yield/0.1` schema calculates theoretical product amount in mmol from
two independently variable initial reactant amounts. The application recomputes
the balanced coefficients and derives the extent from the limiting reactant.
The key and wrong choices use rational arithmetic before rounding to two
decimal places. The options check also detects collisions at displayed
precision. Both H2 schemas keep the existing `n + 3` proposal and fixed `n`
artifact contract, with deterministic seeded generation from saved snapshots.

The author can report unsupported tasks explicitly, including directly marking
constructed drawings, open reasoning and practical performance. The rest of
this document describes the original reaction-balancing schema.

The `chem-balance/0.1` schema authors reusable multiple-choice templates about balancing
equations and reading single coefficients. The model chooses reactions from a
curated catalogue and writes distractor recipes. It never supplies species,
formulas or coefficients as answer data. The application recomputes every balance
from the embedded catalogue snapshot with exact arithmetic, then proves every
option.

Every template has a finite parameter grid made from its declared reactions and,
for a coefficient target, its asked slots. Validation checks that grid with the
shared Hypothesis property checker. A small grid is enumerated completely and a
larger grid is sampled within a fixed budget. The full product is never
materialised.

## Scope

The balancing schema supports two answer targets:

| Target | Learner task | Declared parameters |
| --- | --- | --- |
| `balanced_equation` | Balance the whole skeleton equation | one `reaction` parameter |
| `coefficient` | Give one coefficient in a balanced equation | one `reaction` parameter and one `species` parameter |

A template may declare one to sixteen reactions from a single catalogue family.
A coefficient template may declare one to eight slots. Slots are one-indexed,
such as `reactant:2` or `product:1`, and every declared slot must exist in every
declared reaction.

The domain does not support ionic half equations, charges, state symbols,
isotopes, electrons, mole calculations or free-form species. Those requests
reject at the schema or formula boundary instead of being approximated.

## Catalogue

The catalogue is bundled as
`src/edcraft_validator/domains/chemistry/reactions.json` and loaded once per
process. Its current version is `chem-catalogue-2026.11-pilot.2`. It holds ten
reaction families and 85 curated reactions:

| Family | Title | Reactants | Products |
| --- | --- | ---: | ---: |
| `alkane_combustion` | Complete combustion of alkanes | 2 | 2 |
| `alcohol_combustion` | Complete combustion of alcohols | 2 | 2 |
| `element_synthesis` | Synthesis from elements | 2 | 1 |
| `decomposition` | Decomposition | 1 | 2 |
| `hydrate_dehydration` | Dehydration of hydrated salts | 1 | 2 |
| `neutralisation` | Acid-base neutralisation | 2 | 2 |
| `metal_acid` | Metal and acid | 2 | 2 |
| `single_displacement` | Single displacement | 2 | 2 |
| `precipitation` | Precipitation | 2 | 2 |
| `carbonate_acid` | Carbonate and acid | 2 | 3 |

Loading validates the catalogue before any template can use it. Family and
reaction identifiers must be unique, every reaction must belong to a declared
family, the species counts must match the family, every family description must
be a single sentence without digits, every formula must parse, and every reaction
must balance uniquely with coefficients at most 99. The catalogue SHA-256 is
computed over canonical JSON with sorted keys.

A checked template embeds a snapshot of its family text and its reactions. A
proposal is checked against the live catalogue. A candidate, saved artifact and
generated question are checked against the snapshot only, so a later catalogue
edit cannot stop a saved template from loading. The stored `catalogue_version`
and `catalogue_sha256` identify the data used at approval time. The balance check
compares them with the current catalogue and fails with `CHEM_CATALOGUE_MISMATCH`
when they differ, so forged provenance is never echoed into evidence.

## Parser errors

Formulas use a strict school-chemistry grammar. It accepts element symbols,
positive integer subscripts, nested parenthesised groups up to depth three, and
hydrate parts separated by `·`, `.` or `*`. It rejects everything that is not a
neutral species with an exact element count:

| Code | Cause |
| --- | --- |
| `CHEM_FORMULA_EMPTY` | Empty text or any whitespace |
| `CHEM_FORMULA_TOO_LONG` | More than 64 characters |
| `CHEM_FORMULA_ELECTRON` | A bare `e` or `e-` |
| `CHEM_FORMULA_STATE_SYMBOL` | A trailing `(aq)`, `(s)`, `(l)` or `(g)` |
| `CHEM_FORMULA_CHARGE` | A charge sign or superscript |
| `CHEM_FORMULA_ISOTOPE` | An isotope label such as `13C` |
| `CHEM_FORMULA_DEPTH` | Groups nested more than three deep |
| `CHEM_FORMULA_UNKNOWN_ELEMENT` | A symbol not in the element table |
| `CHEM_FORMULA_COUNT_LIMIT` | A zero or leading-zero subscript, or one above 999 |
| `CHEM_FORMULA_SYNTAX` | Unbalanced or empty groups, a stray hydrate dot, or an unexpected character |

`D` and `T` are treated as hydrogen isotopes rather than element symbols. Formula
canonicalisation parses the text first and then normalises the hydrate dot, so
`CuSO4.5H2O` and `CuSO4·5H2O` have the same element counts and the same option
identity.

## Balancing

`balance_equation(reactants, products)` builds an element conservation matrix and
computes its nullspace over exact rationals. Exactly one independent balance must
exist. The null vector is scaled to the smallest positive whole-number
coefficients, and every coefficient must be between 1 and 99.

| Code | Cause |
| --- | --- |
| `CHEM_EMPTY_SIDE` | Either side has no species |
| `CHEM_SPECIES_LIMIT` | More than eight species in one equation |
| `CHEM_ELEMENT_LIMIT` | More than ten distinct elements |
| `CHEM_DUPLICATE_SPECIES` | Two species have identical element counts |
| `CHEM_NO_BALANCE` | No non-trivial balance exists |
| `CHEM_AMBIGUOUS_BALANCE` | More than one independent balance exists |
| `CHEM_NO_POSITIVE_BALANCE` | The only balance uses a zero or negative coefficient |
| `CHEM_COEFFICIENT_LIMIT` | A coefficient exceeds 99 |

Formula errors propagate from the parser. A balance proves conservation and
uniqueness under these limits. It does not prove that the reaction occurs under
any real condition, and the curated catalogue is what supplies chemical
relevance.

## Distractors

A template declares a `normalised_coefficients` answer recipe and one to ten
distractor recipes. Each recipe has a closed kind, a misconception tag and an
optional short reason. The misconception tag is a hypothesis about a likely
learner error, not measured evidence.

| Kind | Payload | Misconception tag |
| --- | --- | --- |
| `perturb_coefficient` | a slot or `asked`, with delta -2, -1, 1 or 2 | `unbalanced_element` |
| `scale_balanced` | factor 2 or 3 | `non_reduced_coefficients` |
| `skeleton_coefficients` | all coefficients set to one | `unbalanced_skeleton` |
| `swap_coefficients` | two distinct slots | `misassigned_coefficients` |
| `swap_species` | a variant declared by each reaction | `wrong_species` |

Every recipe is evaluated for every sampled reaction and asked slot. An option is
sound only when it is well formed, wrong and distinct:

- `CHEM_DISTRACTOR_CORRECT` means the option equals the key or is another valid
  reduced balance.
- `CHEM_DISTRACTOR_DUPLICATE` means another option has the same canonical value.
- `CHEM_DISTRACTOR_UNUSABLE` means the recipe cannot produce a valid option, for
  example a coefficient of zero or one above 99.

Duplicates are detected by comparing each option's coefficients and the parsed
composition of every species, so two recipes that look different but yield the
same option still collide, and a respelling such as `(O)` for `O` cannot make one
equation look like two choices. A `swap_species` option is balanced again for the changed skeleton, so a
variant that happens to preserve the key is rejected rather than accepted as a
wrong choice. A species change is judged by element composition, not spelling,
and every variant must change the composition of its slot. A respelling such as
`(O2)` for `O2` is therefore refused in the catalogue and in saved snapshots, and
would be proved correct rather than wrong.

For a request for `n` distractors, the author submits exactly `n + 3` candidate
recipes. An isolated worker tests sampled reactions and asked slots, then chooses
one fixed set of `n` recipes that are wrong and mutually distinct on those inputs.
The selected set runs through the required balance and options checks. A pool
with the wrong size or without a usable fixed set triggers revision. Checked
artifacts store the selected `n` recipes and use them for seeded generation.

## Variety

Each generated question uses one reaction from the template's list, so a template with
one reaction gives the same question for every seed. The prompt asks the model to declare
several suitable reactions, at least three where the family has them, and a single reaction
only when the request names one. A single-reaction template is still valid and is not
blocked. The review preview states plainly that every generated question uses the same
reaction, so the reviewer can decide.

## Context sentence

The model does not write a lead-in. A free sentence cannot be proved true, so the
stem's context sentence is the family's curated `description` from the catalogue.
The application owns that text and closes it to authoring: a proposal that still
sends `lead_in` is rejected with a schema error, because nothing the model writes
reaches the learner except its choice of reactions and recipes.

The catalogue guard requires every description to be one sentence with no digits,
so a curated typo cannot reach every stem in the family. The balance check also
compares the embedded family title and description with the live catalogue and
fails with `CHEM_FAMILY_MISMATCH` when they differ, so a tampered snapshot cannot
put rewritten prose in front of a learner.

The coefficient stem reads "When the equation ... is balanced using the smallest
whole-number coefficients, what is the coefficient of X?", so it never claims
that the displayed skeleton is already balanced.

## Coverage

`check_balance` and `check_options` use the production `PropertyCheckSettings`
with 32 examples, 128 execution calls, a 30 second budget and seed 0. Each check
builds a grid in declaration order.

- The balance grid has one axis, the reaction ids.
- The option grid has the reaction axis and, for a coefficient target, the
  species-slot axis.

The shared property runner enumerates a grid that fits the budget and samples a
larger grid. Chemistry passes no explicit boundary examples, so the runner uses
its ordinary coverage rules. When the grid fits, `whole_domain` is true and every
combination is checked. When it does not fit, the full product is never built and
`whole_domain` is false. Exhausting the call or wall-clock budget is a failure,
not a partial pass.

The checked summary records `checking_mode`, `examples_checked`, `execution_calls`,
`max_examples`, `max_execution_calls`, `timeout_seconds`, `seed`,
`whole_domain` and `declared_domain_size`. For a coefficient template the
declared domain size is reactions multiplied by slots. The saved coverage comes
from the option check, because that check covers the whole grid while the balance
check covers reactions only. A saved summary never claims more coverage than the
option check provided.

The frozen edge fixture `edge-sampled-coefficient-grid` declares all fifteen
`element_synthesis` reactions and three asked slots, which is 45 combinations.
Sampling checks a subset and records `whole_domain: false`, so the fixture shows
how a large coefficient grid reports partial coverage without overstating it.

## Tools and evidence

Two blocking tools are registered with the `domain:chemistry` tag:

| Tool | Required | What it proves |
| --- | --- | --- |
| `chemistry_verify_balance` | always | Every snapshot reaction matches the live catalogue and balances uniquely |
| `chemistry_verify_options` | always | The key is the reduced balance and every distractor is well formed, wrong and distinct |

Each tool copies its request into a disposable interpreter with a 20 second
default deadline and a 60 second maximum. The boundary carries JSON only, and no
model-authored code is executed. SymPy has no cancellation API, so process
isolation supplies the hard time and memory limit.

Evidence names its tool and version `0.1.0`, its status, its findings, its timing
and a details object. The details keep at most 64 rows, the property coverage
fields and the catalogue identity. A worker timeout, worker failure or malformed
worker response becomes `VALIDATION_TIMEOUT`, `VALIDATION_WORKER_ERROR` or
`VALIDATION_RESPONSE_MALFORMED`. A failed report without findings becomes
`VALIDATION_FAILED`.

`ChemistryDomain.finalize_checked_template` packages the evidence the two
isolated checks returned. It verifies that both required checks passed, reads the
coverage from the option evidence and binds the catalogue identity. It does not
run either check again in the application process. Every saved evidence item is
bound to the candidate's template SHA-256.

## Generation

`generate_chemistry_question(validated, seed)` is deterministic and performs no
model, MCP or catalogue read. It enumerates the template's parameter combinations
in declaration order, chooses a starting combination with `seeded_index`, and
tries successive combinations until one yields a sound question.

For the chosen combination the generator recomputes the balance from the embedded
snapshot, evaluates the answer recipe and every distractor, and rejects the
combination when an option is unusable, duplicates the key or repeats another
option. Text rendering and option ordering are seeded by the template identity and
the requested seed, so the same artifact and seed always produce the same
question.

An equation target returns rendered equation choices plus structured equation
data for the frontend. A coefficient target returns numeric choices. Each
instance carries the template id, seed, chosen parameters, reaction id, question,
choices, correct index and answer. It is always marked `requires_manual_review`.
A template with no usable combination produces no question.

## Rubric

The [Chemistry difficulty rubric](chemistry-difficulty.md) (version
`chemistry-h2-v2`) assesses the chemical concepts, reasoning steps, evidence
interpretation and choices. The learner has access to the usual calculator and
data booklet subject to any restrictions in the question. For templates, the
reviewer assesses the typical variant and records material variation.

The reference set in [`reference_sets/chemistry_templates`](../reference_sets/chemistry_templates/README.md)
contains 30 seed-0 questions built deterministically by
`scripts/build_chemistry_reference_set.py`. It has 24 balanced-equation items and
6 coefficient items, with 10 questions at each proposed level. Seven families
form the development split with 21 questions, and three families form the
held-out split with 9 questions. All proposed levels are marked "proposed, AI
drafted, awaiting owner review", and the owner fields stay empty until the
project owner reviews them.

The difficulty and relevance assessments are shared advisory capabilities. A
mismatch or unavailable verdict stays visible in review evidence and never turns
a technically correct template into a technical failure. Relevance uses a text
projection of the learner-facing task without answers, coefficients or
distractors.

## Visibility

The learner sees only the generated question: the rendered stem, its choices and
the correct index when a caller reveals it. Coefficients and species that the
learner must infer are not shown in the stem beyond the skeleton equation.

The reviewer sees the candidate, the catalogue snapshot, the two required check
reports and the advisory difficulty and relevance evidence. The blinded
difficulty payload removes the template id, the requested difficulty, the family
id and the family title. The relevance projection keeps the snapshot family title
and description, the target and the reaction skeletons, and it removes
coefficients, answers and distractors.

Model proposals are untrusted input. A proposal is validated against the live
catalogue before checks run. A saved artifact is validated against its embedded
snapshot. No stage trusts a model-supplied coefficient, formula or catalogued
identity.

## Evaluation assets

`scripts/evaluate_chemistry_fixtures.py` runs the frozen fixtures under
`tests/fixtures/chemistry_eval` through the production checks offline. The set has
31 fixtures:

| Category | Count | Purpose |
| --- | ---: | --- |
| `correct` | 12 | Passing templates across all ten families and two coefficient templates |
| `incorrect` | 6 | Templates that must reject because an option or snapshot is wrong |
| `equivalent` | 3 | Cases where canonical identity decides the outcome |
| `unsupported` | 6 | Bare equations that must reject at the formula or balance boundary |
| `edge` | 4 | Coefficient limits, unusable perturbations, sampled grids and one-reaction collisions |

The runner uses the production `PropertyCheckSettings()` and seed 0, calls
`check_balance` and `check_options` directly, uses `balance_equation` for equation
fixtures, finalises passing templates through
`ChemistryDomain().finalize_checked_template`, and regenerates seeds 0, 1 and 42
twice to check determinism. It blocks `socket.socket.connect`, writes one JSONL
record per fixture and exits with status 1 on any mismatch.

```bash
uv run python scripts/evaluate_chemistry_fixtures.py --output /tmp/chem_fixtures.jsonl
uv run python scripts/build_chemistry_reference_set.py
uv run pytest -q tests/test_chemistry_eval_fixtures.py tests/test_chemistry_reference_set.py
```

The authoring evaluation adds `--domain chemistry` cases in
`scripts/chemistry_authoring_cases.json` and a chemistry correction drill in
`scripts/evaluate_authoring_loop.py`. Those cases require a provider, so they are
not part of the offline fixture run.

## Limitations

- The catalogue is curated and small. A chemically valid reaction outside it is
  unsupported, and the model cannot invent species or formulas.
- Charged species, ionic half equations, electrons, isotopes and state symbols
  are outside the formula grammar. Requests for them reject rather than being
  rewritten automatically.
- Balance checking proves element conservation and a unique positive balance
  under the 99 coefficient limit. It does not prove reaction feasibility,
  conditions, yield or mechanism.
- A coefficient above 99 is rejected even when the chemistry is otherwise valid.
  Hydrates with very large water counts can therefore fall outside the limit.
- Distractor soundness is structural. The checks prove that an option is wrong
  and distinct, not that a learner would find it tempting or that its
  misconception tag is common.
- A large grid is sampled. Coverage fields state whether the whole domain was
  checked, so a sampled pass is not evidence that every combination passes.
- The difficulty rubric has no learner calibration, and the reference set has one
  reviewer and no independent second rater. Its levels are proposals for owner
  review, not accuracy thresholds.
- The reported coverage and catalogue identity describe one approval moment. A
  later catalogue edit does not invalidate saved artifacts, so the embedded
  snapshot must be read with the artifact.
