# Physics domain (pilot)

The physics domain authors reusable multiple-choice templates for Newton's second
law on one object moving along one horizontal line. It covers issues #69, #70
and #71. It is registered in the validator, and the backend shows it only when
`physics` is listed in `AI_AUTHORING_ENABLED_DOMAINS`.

## Scope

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

## Checks

All three checks are required and run in process over exact `Fraction`
arithmetic. Item and options use the shared Hypothesis property checker with its
default budget (32 examples, 128 calls, 30 s), boundary examples first, and every
combination when the declared domain has at most 32 combinations. Larger domains
are sampled, and the evidence reports examples checked against the declared size.

| Tool | What fails |
| --- | --- |
| `physics_verify_item` | A contradictory combination, an undefined recipe, a key with the wrong dimension, a key that differs from the canonical value, or a canonical value that is not exact at the display precision. |
| `physics_validate_options` | A distractor that is undefined, equals the key, duplicates another option by value or text, is not exact at the display precision, or is non-physical for a magnitude answer. A different dimension is recorded but allowed. |
| `physics_verify_text` | A missing, repeated or unknown placeholder, a character outside letters, spaces and `, . ; : ' ( )` (a hyphen only between letters), a number word, a free direction word (left, right), a motion state (at rest, constant velocity, motionless), an answer instruction (report, magnitude, unsigned), a question mark, a known force whose label is not just before its value, or a missing-force stem that never names the unknown force or puts its label before a given value. |

A combination is contradictory when a mass target has zero acceleration or an
acceleration opposite the net force, or when a missing force would be zero or
point against its stated direction. Budget exhaustion and unexpected exceptions
are `error`, never `passed`.

## Generation

Seeded generation picks a combination by a mixed-radix index, then reruns the
same key and option checks on it and skips any combination that fails, so a
sampled domain never emits an unchecked wrong question. No model, MCP or worker
call is made.

## Difficulty and relevance

The provisional rubric is [physics-difficulty-rubric.md](physics-difficulty-rubric.md)
(`physics-1d-v0.1`). Difficulty and relevance are advisory, as in the other
domains.

## Limits

- Free prose in the stem can still add an unchecked claim. The text check uses
  deny-lists for the commonest claims (numbers, directions, motion states, answer
  instructions), so a claim worded outside those lists is not caught. Force
  labels cannot name a combination (net, resultant, total).
- The checks cannot tell what a value describes beyond the label beside it. A
  stem can still give the mass of a payload inside a box and call it the
  object's mass. A blind parse-back by a second model, as the maths domain uses
  for prose, would address this and is an open question.
- Passing checks is evidence over the tested combinations. Generation rechecks
  each variant it emits.
- Misconception tags are hypotheses without learner data.
