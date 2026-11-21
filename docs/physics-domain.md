# Physics domain

New teacher requests use `physics-authored/1.0`. The model supplies named
numeric givens, their value sets, and steps that connect those givens through
supported physical laws. Steps can combine one-dimensional kinematics,
Newton's second law, momentum, impulse, kinetic energy, power, Hooke's law,
Ohm's law and steady-current power relationships. The application renders the
givens and assumptions for each step. An earlier result appears as a named
input when the next step needs it.

The required check derives the key with exact rational arithmetic and checks
units, physical input constraints, the proposed key, and distractor uniqueness
at the displayed precision. The model supplies `n + 3` distractor recipes. The
application selects a fixed usable set, checks sampled and boundary inputs,
and rechecks the selected variant on every seeded expansion. Difficulty and
relevance are advisory.

Requests that require an unsupported physical model, graph or original drawing
return a reason that identifies the missing independent check.
A requested unit conversion needs a separate check. A spring-force magnitude
cannot supply the signed resultant force required by a later calculation.
A clear request for a supported quantity must match the final checked step.
An uploaded lecture must name the selected quantity, rule or a recognised formula.
The optional exam gives a style reference. The teacher reviews the full meaning.

## Historical formats

The Physics domain authors reusable multiple-choice templates for the original
Newton's second law pilot and the revised Singapore H2 Physics 9478 syllabus.
The domain is
available when `physics` is listed in `AI_AUTHORING_ENABLED_DOMAINS`.

## H2 Physics 9478

The `physics-h2/1.0` schema binds a proposal to an audited family in
`h2_catalog.py`. Each family fixes the question wording, units, numerical axes,
answer form and canonical rule. The author supplies closed arithmetic recipes
over exactly those displayed numerical values, including any signs and unit
scales. Optional parameter restrictions must be nonempty subsets of the family
axes. The artefact includes a fingerprint of the catalogue entry and only the
`n` recipes kept from the `n + 3` authored distractors.

Requests that explicitly mention H2 or 9478 use a compact author response.
It carries the family ID, short arithmetic expressions and explanations. The
validator parses each expression into the same closed recipe tree before
checking or saving anything. Unknown operations, wrong keys and unusable pools
still produce revision evidence.

The `physics-h2-statements/1.0` schema selects an original scenario from the
reviewed outcome bank. Teachers can request an exact syllabus outcome, for
example “H2 Physics 9478 outcome 16(a), recognise symbols in the diagram”.
Each scenario fixes its context, four propositions, a truth reference, and
any graph, schematic or recorded observation table. Seeds determine scenario,
statement order, whether students select correct or incorrect statements,
and the correct option's position. The author proposes `n + 3` ways to change
the selected statement group. The usual selection keeps one fixed set of
`n` distinct changes. The stored fingerprint binds the artefact to the
specific scenario family and reference used at checking time.
The approval panel shows each scenario's stimulus alongside two examples drawn
from the retained masks. One asks for correct statements. The other asks for
incorrect statements in a different order. Each example includes its key and
wrong choices. Seeds can change the statement order, wording and displayed
options.
When the bank adds a scenario, a checked artefact can still resolve an archived
family with its exact fingerprint. New proposals select the current family.

Specific numerical requests can use a pinned `physics-h2-task/1.0` family. An
SI prefix warm-up supplies one reading and asks for its value in the
corresponding unprefixed SI unit (outcome 1(b)). A turntable question supplies a
radius and fraction of a turn and asks for the angle in radians and rim arc
length (outcome 7(a)). It needs at least two distractors so each coordinate alone
matches more than one option. Both families generate their own givens and check
every rendered case exactly. Requests with additional givens or constraints that
these families cannot satisfy go to review. The matcher recognizes a limited
instruction vocabulary, so unfamiliar phrasing may also go to review.

The four required Physics tools cover all H2 forms. Numeric item and option
checks use rational arithmetic and repeat at generation. Statement checks
validate the recorded family, displayed choice uniqueness and fidelity to the
reviewed text across a deterministic sample of up to 12 scenario, order and
polarity combinations per check, within a one-second time budget. XOR maps
each distinct nonzero distractor mask to a distinct wrong option for any key.
Scientific truth of
curated premises is reviewed separately from the deterministic checks.
The existing free-text path still uses blind parse-back.

The bank covers selected-response tasks across the twenty numbered topics.
It assesses recognition of correct diagrams, interpretation of apparatus and
experimental results, and identification of a valid derivation step.
Freehand drawings, extended derivations and hands-on measurement require
different assessment formats. A request the author cannot match ends in
Needs review with a scope explanation. Where a skill has one curated scenario, seeds
change the presentation, with the context and observations held fixed. The
numeric families also vary the values. Difficulty and relevance remain
advisory. H2 questions use the provisional [H2 Physics difficulty rubric](physics-h2-difficulty-rubric.md).
The one-dimensional pilot keeps its original rubric.

## Legacy scope

- One object of constant positive mass, one horizontal axis, `F_net = m a`.
- Targets: `acceleration`, `net_force`, `mass` and `missing_force`.
- SI units only: `kg`, `N` and `m/s^2`. There is no unit conversion.
- Out of scope: weight, gravity, vertical motion, friction coefficients,
  inclines, angles, two-dimensional forces, kinematics, rounding and symbolic
  answers. The schema rejects them with a stated reason.

## Template

A template (`schema_version: "physics-1d/0.1"`) declares parameters as
non-negative magnitudes with at most three decimals, the axis direction, the role
each parameter plays (mass, net force, known forces, acceleration), the unknown
force for `missing_force`, the stem with one `{name}` placeholder per parameter,
the answer form, the display precision, an answer recipe and distractor recipes.
Recipes are closed trees of `param`, `const` (dimensionless) and `add`, `sub`,
`mul`, `div`, `neg`. The model never supplies executable code.

A recipe value is the signed component along the positive axis for acceleration
and net force, and the positive magnitude for mass and missing force. The answer
form only changes how the value is shown:

| Answer form | Targets | Example |
| --- | --- | --- |
| `signed_component` | acceleration, net force | `-4.00 m/s²` |
| `magnitude_and_direction` | acceleration, net force | `4.00 m/s² to the left` |
| `magnitude` | mass, missing force | `16 N` |

The application writes the direction convention, the assumptions and the
question sentence, so the question asked always matches the target checked.

When the request asks for `n` distractors, the author supplies exactly `n + 3`
candidate recipes. EdCraft uses exact values and displayed labels on a limited
sample of parameter assignments to select one fixed set of `n`. A proposal goes
back for revision if the count is wrong or no fixed subset survives. The usual
Physics checks assess the selected recipes, and checked artifacts store only
those recipes. Existing approved artifacts keep their saved distractors.

## Checks

All four checks are required. Item, options and text run in process over exact
`Fraction` arithmetic. They use the shared Hypothesis property checker with its
default budget (32 examples, 128 calls, 30 s), boundary examples first, and every
combination when the declared domain has at most 32 combinations. Larger domains
are sampled, and the evidence reports examples checked against the declared size.
Text fidelity runs the deterministic anchors and a blind parse-back by a second
model over a small set of rendered variants.

| Tool | What fails |
| --- | --- |
| `physics_verify_item` | A contradictory combination, an undefined recipe, a key with the wrong dimension, a key that differs from the canonical value, or a canonical value that is not exact at the display precision. |
| `physics_validate_options` | A distractor that is undefined, equals the key, duplicates another option by value or text, is not exact at the display precision, or is non-physical for a magnitude answer. A different dimension is recorded but allowed. |
| `physics_verify_text` | A missing, repeated or unknown placeholder, a character outside letters, spaces and `, . ; : ' ( )` (a hyphen only between letters), a number word, a free direction word (left, right), a motion state (at rest, constant velocity, motionless), an answer instruction (report, magnitude, unsigned), a question mark, a known force whose label is not just before its value, or a missing-force stem that never names the unknown force or puts its label before a given value. |
| `physics_verify_text_fidelity` | The anchors fail, or the blind parse reads a different target, answer form, positive direction, mass, acceleration, net force or known forces from a rendered variant. A reading that is ambiguous or leaves a value unread is `inconclusive`, not a pass. |

A combination is contradictory when a mass target has zero acceleration or an
acceleration opposite the net force, or when a missing force would be zero or
point against its stated direction. Budget exhaustion and unexpected exceptions
are `error`, never `passed`.

## Text fidelity

The anchors are deterministic and run on the authored template text. They are the
same `text_findings` rules the text check reports, so a stem with a number, a
free direction word, a motion state or an unsupported answer instruction fails
here as well.

The blind parse-back renders at most three variants and asks a second model,
which never sees the template, the key or the distractors, to restate the text as
structured physics: the target, answer form, positive direction, mass,
acceleration, net force, every named force with its magnitude and side, the
unknown force's label, any motion claims and any additional rules or objects.
The plugin then compares each reading exactly with its variant:

- Target, answer form and positive direction must agree.
- Mass and acceleration must match by value in SI units, and the acceleration's
  side must agree with the declared axis.
- A stated net force must match the template's net force, and the known forces
  are compared as an unordered multiset of value and side.
- For `missing_force`, exactly one force must be named without a magnitude, and
  its label must be the one the question asks about and its side must agree.
- Any motion claim or additional rule that the template does not declare fails.

A concrete disagreement is `failed`. A reading that is ambiguous, or that leaves
a required value or side unstated, is `inconclusive`, and it is never silently
approved. A definite disagreement fails even when another value is unreadable. A template with no net force role may still pass when the text names
only its given forces, because the parser is told to report a net force only
when the text states one.

Variants are sampled rather than swept. Each parameter's values are sorted, and
the three rounds read the lowest, middle and highest value, staggered by
parameter position so a placeholder written into the wrong role is read off the
diagonal. Short lists repeat a sample, and duplicate variants are dropped, so
there are at most three readings. This keeps the pilot's judge cost bounded and
still covers both extremes, where a rendered value or direction is easiest to
misstate. The offline fixture runner replaces the model with an identity parser,
so it exercises the anchors and the comparison logic without a model call.

## Generation

Seeded generation picks a combination by a mixed-radix index, then reruns the
same key and option checks on it and skips any combination that fails, so a
sampled domain never emits an unchecked wrong question. No model, MCP or worker
call is made.

## Difficulty and relevance

The shared advisory checker selects the provisional rubric for the template's
variant. The one-dimensional pilot uses
[physics-difficulty-rubric.md](physics-difficulty-rubric.md) (`physics-1d-v0.1`).
Numeric and statement-set H2 questions use
[physics-h2-difficulty-rubric.md](physics-h2-difficulty-rubric.md)
(`physics-h2-9478-v0.1`). The H2 judge receives the rendered question, choices
and any visual stimulus without the requested difficulty or solution.

## Limits

- Free prose in the stem can still add an unchecked claim. The text check uses
  deny-lists for the commonest claims (numbers, directions, motion states, answer
  instructions), so a claim worded outside those lists is not caught. Force
  labels cannot name a combination (net, resultant, total).
- The checks cannot tell what a value describes beyond the label beside it. The
  blind parse-back catches a mass given for a payload inside a box, because the
  parser lists the extra object under additional rules, but it can still share a
  misreading with a learner when a label is genuinely ambiguous. A pass is
  evidence from a sampled model reading, not proof.
- Passing checks is evidence over the tested combinations. Generation rechecks
  each variant it emits.
- Misconception tags are hypotheses without learner data.
