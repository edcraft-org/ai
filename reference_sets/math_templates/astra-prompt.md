You are an independent rater of mathematics multiple-choice question difficulty. Rate each of the 60 questions below using ONLY the rubric that follows. Work independently: you are not shown anyone else's ratings and must not guess them.

Rules:
- Assessment conditions: untimed paper practice without calculator, computer algebra system or AI assistant, with the relevant prerequisites understood.
- Rate the four dimensions (procedure_length, operation_type, conceptual_demand, answer_discrimination) as low, moderate, high, or unknown, following the rubric definitions.
- Number size and wording load are NOT dimensions. Do not let the size of the numbers decide a rating.
- Choose the overall level (easy, medium or hard) by comparison with the rubric's worked anchors, name the nearest anchor, give a confidence between 0 and 1, and a reason of at most three sentences naming the structural features that decide the level.
- Rate every question exactly once, using its question_id. Do not run commands or read files; everything you need is in this message.

=== RUBRIC (math-ir-v0.1) ===
# Provisional mathematics difficulty rubric

Rubric version: `math-ir-v0.1`.
Assessment conditions version: `paper-no-cas-v0.1`.

Use this rubric to check whether a reusable mathematics MCQ template matches the
user's requested difficulty. Assess the typical concrete expansion independently,
then compare its estimated level with the request. Levels describe EdCraft's
provisional task-demand conventions under the conditions below. They are
uncalibrated and have no reference labels behind them. A match means the template
is consistent with this provisional rubric, so results stay advisory evidence for
educator review and never override failed correctness checks.

## Assessment conditions and scope

Use paper without a calculator, computer algebra system or AI assistant. Assess an
untimed practice question with the relevant mathematical prerequisites understood.
There is no fixed learner cohort and no measured learner performance. Record any
aids, time limit or scaffolding as a different assessment condition.

A template is rated on concrete expansions of its declared parameter family. Pick
representative combinations that show the range of demand, including the boundary
values that the checks sample. Parameter values can change an operation or an
option, so rate the range you reviewed and report substantial variation. A sampled
match cannot establish that every expansion matches.

Technical correctness, educational difficulty and question quality are separate.
Distinct wrong answers do not establish plausible distractors. A correct template
can still carry weak options or unclear wording. Record those concerns separately.

## Dimensions and evidence to record

Rate each dimension `low`, `moderate` or `high`, or `unknown` when the evidence is
insufficient. These categories organise the explanation. Do not sum them or apply a
weighted formula to produce a difficulty score. Level boundaries here are EdCraft
conventions and they are not calibrated thresholds.

| Dimension | Low | Moderate | High |
| --- | --- | --- | --- |
| Procedure length | One step or direct recall. | A short sequence of standard steps, about two to four. | A long chain, or a step needing a choice of method. |
| Operation type | Basic arithmetic or linear manipulation. | Polynomials, powers, simple derivatives, or 2 by 2 determinants. | Trigonometric, logarithmic or exponential forms, chain or product rules, systems, or 3 by 3 matrices. |
| Conceptual demand | Routine procedure. | A procedure with a connection, for example recognising which technique applies. | Non-routine reasoning. |
| Answer discrimination | Wrong options fall to a quick check or a magnitude cue. | Eliminating options needs one specific rule. | Plausible options need several rules or a full solution. |

### Procedure length and operation type

Describe a correct solution for the chosen expansion. State the operations the
learner performs and whether a method choice is involved. The expression tree,
number of unknowns, matrix order and goal kind are evidence of the required
operations. Raw node count alone does not set difficulty because a long but routine
expression can stay easy.

Use `low` for direct recall or a single standard step, `moderate` for a short
sequence of standard steps, and `high` for a long chain or a step where the learner
must choose a technique. Give the deciding operations behind the rating.

### Conceptual demand

Identify the rules that shape the solution and how they depend on each other. For
example, recognising that a quadratic factorises is a connection, while following a
stated formula is routine. Use `low` for direct application, `moderate` for one
meaningful connection, and `high` for non-routine reasoning. Mere presence of a
familiar form does not settle the rating.

### Answer discrimination

For each distractor, explain the error rule the option hypothesis uses and the rule
that eliminates it. The misconception tag is a hypothesis. Without learner data it
is not proof that learners make that error. Assign the dimension from the easiest
defensible way to distinguish the correct answer from the actual options. Unclear or
misleading options need repair rather than a higher difficulty label.

Here discrimination means option-distinguishing demand. Statistical item
discrimination needs learner data and is deferred with calibration.

## Overall levels and uncertainty

| Level | Anchor description |
| --- | --- |
| `easy` | A short routine procedure with small, simple numbers. At most one dimension is moderate. Options fall to a basic check. |
| `medium` | A routine procedure of several steps, or one connection, with limited number or form demand. Eliminating options needs a specific rule. |
| `hard` | A long or multi-method procedure with high operation demand, or non-routine reasoning, with plausible options that need a full solution. |

Choose the closest worked anchor and explain the similarities and the material
differences. A single high dimension does not force `hard`. A shortcut or weak
options can lower the complete MCQ's demand. Unknown evidence is not defaulted to
medium.

Record confidence from 0 to 1 in the selected level. It is a self-estimate and it is
uncalibrated. For missing essential information use `estimated_difficulty: null`
with an unable-to-assess reason and confidence 0. A technically failed template is
ineligible for difficulty assessment.

## Worked anchors

These examples are reviewer training material. They are not held-out reference
items. The levels illustrate the rubric and nobody has rated them independently.

### Easy linear equation

Solve `2x + 3 = 11`. A: `4`, B: `5`, C: `7`, D: `14`.

Answer: A, `4`. Subtract three, then divide by two. All four dimensions are low.
The distractors use a missing division (7), an added instead of subtracted constant
(14) and a sign slip (5).

### Medium quadratic expansion

Expand `(x - 2)(x + 3)`. A: `x^2 + x - 6`, B: `x^2 - x - 6`, C: `x^2 + 5x - 6`,
D: `x^2 - 5x - 6`.

Answer: A. The procedure is a short sequence with a sign and a product, so procedure
length and operation type are moderate. Conceptual demand is low to moderate because
the distributive rule is routine. Answer discrimination is moderate because each
option needs the sign rules checked.

### Hard product derivative

Differentiate `x^2 sin(x)` with respect to `x`. A: `2x sin(x) + x^2 cos(x)`,
B: `2x cos(x)`, C: `x^2 cos(x)`, D: `2x sin(x) - x^2 cos(x)`.

Answer: A. The product rule couples two operation families, so operation type and
conceptual demand are high. Procedure length is moderate to high. Answer
discrimination is high because each option needs the rule and both derivatives
checked. A learner who recalls the product rule still needs to coordinate the two
terms.

## Reviewer procedure and records

1. Confirm the checks passed and the stem is clear. Repair ineligible cases first.
2. Hide the requested difficulty, generator identity and other ratings. Show the
   conditions, the concrete MCQ and the verified answer.
3. Explain the solution and each distractor, then record dimension ratings, nearest
   anchor, overall level, confidence and quality concerns independently.
4. Reveal the requested difficulty and apply the comparison rule to the frozen
   assessment. A mismatch remains advisory and never requests automatic revision.

Store records in versioned files. Preserve the rubric and conditions versions, the
reviewed parameter combinations, the dimension ratings with reasons, the closest
anchor, the estimated level or null, confidence, quality concerns, the unchanged
requested level and the match result. Increment the rubric version when dimensions,
anchors, level decisions or conditions change. Code, expression or option edits
invalidate the previous concrete assessment.

## Validation plan

The planned protocol follows the code rubric's structure. Target about 60 concrete
questions from at least 20 template families across the supported goal kinds and all
three requested levels. Split by family before tuning and keep variants of one
family together. Use two or three independent mathematics teachers or tutors, with
the author disclosed separately. Record ordinal Krippendorff's alpha for the overall
level, per-dimension exact agreement and a confusion matrix against the adjudicated
reference. Report bootstrap intervals that resample families and expect wide
intervals. Calibration against learner responses is deferred until response data
exists. This rubric carries no accepted accuracy threshold.

=== QUESTIONS (JSON) ===
[
 {
  "question_id": "arithmetic-evaluate-01",
  "question": "What is 23 + 18?",
  "options": [
   "A. 41",
   "B. 42",
   "C. 40",
   "D. 51"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "arithmetic-evaluate-02",
  "question": "What is 3*4 + 1?",
  "options": [
   "A. 13",
   "B. 15",
   "C. 12",
   "D. 11"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "arithmetic-evaluate-03",
  "question": "What is 1/2 + 1/4?",
  "options": [
   "A. 1/3",
   "B. 1/4",
   "C. 9/2",
   "D. 3/4"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "percentage-change-01",
  "question": "Find 10% of 80.",
  "options": [
   "A. 800",
   "B. 90",
   "C. 70",
   "D. 8"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "percentage-change-02",
  "question": "A 500 ml bottle is 20% full. How many millilitres does it contain?",
  "options": [
   "A. 100",
   "B. 480",
   "C. 10000",
   "D. 520"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "percentage-change-03",
  "question": "After a 10% discount a jacket costs 45 pounds. What was the price before the discount?",
  "options": [
   "A. 50",
   "B. 450/11",
   "C. 9/2",
   "D. 81/2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "powers-roots-01",
  "question": "Evaluate 5^2 + 7.",
  "options": [
   "A. 17",
   "B. 25",
   "C. 12",
   "D. 32"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "powers-roots-02",
  "question": "A right triangle has legs 3 and 8. How long is the hypotenuse?",
  "options": [
   "A. sqrt(73)",
   "B. 11",
   "C. 24",
   "D. 11/2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "powers-roots-03",
  "question": "Evaluate 16^(3/2).",
  "options": [
   "A. 2048",
   "B. 256",
   "C. 4",
   "D. 64"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "proportion-problem-01",
  "question": "A recipe uses 2 eggs for every 12 pancakes. How many eggs are needed for 36 pancakes?",
  "options": [
   "A. 3",
   "B. 72",
   "C. 4",
   "D. 6"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "proportion-problem-02",
  "question": "A car travels 60 miles in 2 hours. How far does it travel in 5 hours at the same speed?",
  "options": [
   "A. 120",
   "B. 150",
   "C. 65",
   "D. 600"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "proportion-problem-03",
  "question": "A tap fills a 240 litre tank in 120 minutes. A second tap fills it in 80 minutes. How long do both taps take together?",
  "options": [
   "A. 48",
   "B. 200",
   "C. 100",
   "D. 60"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "function-evaluation-01",
  "question": "If f(x) = 2x + 3, find f(5).",
  "options": [
   "A. 7",
   "B. 8",
   "C. 15",
   "D. 13"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "function-evaluation-02",
  "question": "If f(x) = x^2 - 3x + 1, find f(4).",
  "options": [
   "A. 29",
   "B. 5",
   "C. 4",
   "D. 17"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "function-evaluation-03",
  "question": "Evaluate (x squared minus 2 squared) divided by (x minus 2) when x = 5.",
  "options": [
   "A. 7",
   "B. 3",
   "C. 10",
   "D. 21"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "linear-equation-01",
  "question": "Solve 2*x = 6.",
  "options": [
   "A. 3",
   "B. 12",
   "C. -3",
   "D. 4"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "linear-equation-02",
  "question": "Solve 3*x + 2 = 7 for x.",
  "options": [
   "A. 5/3",
   "B. -5/3",
   "C. 5",
   "D. 3"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "linear-equation-03",
  "question": "Solve 3*x + 6 = 2*x + 14 for x.",
  "options": [
   "A. -8",
   "B. 8/5",
   "C. 8",
   "D. 20"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "quadratic-equation-01",
  "question": "Solve x^2 = 4 for x.",
  "options": [
   "A. {4}",
   "B. {-2, 2}",
   "C. {2}",
   "D. {-4}"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "quadratic-equation-02",
  "question": "Solve x^2 - 8*x + 15 = 0 for x.",
  "options": [
   "A. {-5, -3}",
   "B. {8}",
   "C. {3, 5}",
   "D. {15}"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "quadratic-equation-03",
  "question": "Solve 3*x^2 - 12*x + 9 = 0 for x.",
  "options": [
   "A. {1, 3}",
   "B. {-3, -1}",
   "C. {4}",
   "D. {3}"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "linear-system-01",
  "question": "Solve the system x + y = 1 and x - y = 3.",
  "options": [
   "A. (-1, 2)",
   "B. (2, 1)",
   "C. (1, 0)",
   "D. (2, -1)"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "linear-system-02",
  "question": "Solve the system 2*x + y = 2 and x + 3*y = -4.",
  "options": [
   "A. (2, 2)",
   "B. (-2, 2)",
   "C. (2, -2)",
   "D. (0, 0)"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "linear-system-03",
  "question": "Solve the system x + y + z = 7 and x - y = -2 and y + z = 5.",
  "options": [
   "A. (-2, 4, 1)",
   "B. (2, 4, 1)",
   "C. (4, 2, 1)",
   "D. (7, 0, 0)"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "simplify-expression-01",
  "question": "Simplify (x + 3)*(x + 4) - x^2.",
  "options": [
   "A. 7*x",
   "B. 12",
   "C. 7*x - 12",
   "D. 7*x + 12"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "simplify-expression-02",
  "question": "Simplify (x + 3)^2 - (x - 3)^2.",
  "options": [
   "A. 0",
   "B. 6*x",
   "C. 36",
   "D. 12*x"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "simplify-expression-03",
  "question": "Simplify (x^2 - 9)/(x - 3).",
  "options": [
   "A. x + 3",
   "B. x - 3",
   "C. x^2 + 3",
   "D. 3*x"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "algebraic-fraction-01",
  "question": "Simplify (x^2 + 3*x*y)/x.",
  "options": [
   "A. x + 3",
   "B. x*y",
   "C. x - 3*y",
   "D. x + 3*y"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "algebraic-fraction-02",
  "question": "Simplify (x^2 + 2*x)/x.",
  "options": [
   "A. x",
   "B. x + 2",
   "C. x + 4",
   "D. 2*x"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "algebraic-fraction-03",
  "question": "Simplify (x^2 - 1)/(x^2 - 4*x + 3).",
  "options": [
   "A. (x + 1)/(x - 3)",
   "B. (x - 1)/(x - 3)",
   "C. (x + 1)/(x + 3)",
   "D. (x - 1)/(x + 3)"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "exponent-laws-01",
  "question": "Evaluate 2^3*2^4.",
  "options": [
   "A. 128",
   "B. 4096",
   "C. 2",
   "D. 256"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "exponent-laws-02",
  "question": "Evaluate (3^2)^3/(3^4).",
  "options": [
   "A. 729",
   "B. 59049",
   "C. 1/9",
   "D. 9"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "exponent-laws-03",
  "question": "Evaluate (2^2*3^3)^2/(2^3*3^4).",
  "options": [
   "A. 144",
   "B. 9",
   "C. 162",
   "D. 18"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "factor-quadratic-01",
  "question": "Factor x^2 + 4*x + 3.",
  "options": [
   "A. (x - 3)*(x - 1)",
   "B. (x - 3)*(x + 1)",
   "C. (x + 3)*(x + 4)",
   "D. (x + 1)*(x + 3)"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "factor-quadratic-02",
  "question": "Factor x^2 - 9.",
  "options": [
   "A. (x - 3)*(x + 3)",
   "B. (x - 3)^2",
   "C. (x + 3)^2",
   "D. (x - 3)*(x + 4)"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "factor-quadratic-03",
  "question": "Factor 3*x^2 + 16*x + 21.",
  "options": [
   "A. (x + 3)*(3*x + 7)",
   "B. (x - 3)*(3*x - 7)",
   "C. 3*(x + 3)*(x + 7)",
   "D. (x + 3)*(x + 7)"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "factor-special-01",
  "question": "Factor x^2 + 6*x + 9.",
  "options": [
   "A. (x + 3)^2",
   "B. (x - 3)^2",
   "C. (x - 3)*(x + 3)",
   "D. (x + 6)^2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "factor-special-02",
  "question": "Factor x^3 - 1.",
  "options": [
   "A. (x + 1)*(x^2 - x + 1)",
   "B. (x - 1)^3",
   "C. (x - 1)*(x^2 + x + 1)",
   "D. (x - 1)*(x^2 + 1)"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "factor-special-03",
  "question": "Factor x^3 + 2*x^2 + 4*x + 8.",
  "options": [
   "A. (x - 2)*(x^2 + 4)",
   "B. (x + 2)*(x^2 + 4)",
   "C. (x + 4)*(x^2 + 2)",
   "D. (x + 2)*(x + 4)"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "expand-binomial-01",
  "question": "Expand (x + 1)*(x + 2).",
  "options": [
   "A. x^2 + 2",
   "B. x^2 + 3*x + 2",
   "C. x^2 - 3*x + 2",
   "D. x^2 + 3*x - 2"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "expand-binomial-02",
  "question": "Expand (x - 1)*(x + 3).",
  "options": [
   "A. x^2 + 4*x + 3",
   "B. x^2 + 2*x - 3",
   "C. x^2 + 2*x + 3",
   "D. x^2 - 2*x - 3"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "expand-binomial-03",
  "question": "Expand (x + 2)^3.",
  "options": [
   "A. x^3 + 6*x^2 + 12*x + 8",
   "B. x^3 + 8",
   "C. x^3 + 6*x^2 + 12*x - 8",
   "D. x^3 + 2*x^2 + 4*x + 8"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "expand-special-01",
  "question": "Expand (x + 3)^2.",
  "options": [
   "A. x^2 + 6*x + 9",
   "B. x^2 + 9",
   "C. x^2 + 3*x + 9",
   "D. x^2 + 6*x - 9"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "expand-special-02",
  "question": "Expand (x - 2)*(x + 2).",
  "options": [
   "A. x^2 + 4",
   "B. x^2 - 4*x + 4",
   "C. x^2 - 4",
   "D. x^2 - 4*x - 4"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "expand-special-03",
  "question": "Expand (3*x + 2)^2.",
  "options": [
   "A. 3*x^2 + 12*x + 4",
   "B. 9*x^2 + 4",
   "C. 9*x^2 + 12*x + 4",
   "D. 9*x^2 + 6*x + 4"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "derivative-polynomial-01",
  "question": "Differentiate 2*x^2 with respect to x.",
  "options": [
   "A. 2*x",
   "B. 4*x^2",
   "C. 4*x",
   "D. 2*x^2"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "derivative-polynomial-02",
  "question": "Differentiate 2*x^3 - 2*x^2 + 2 with respect to x.",
  "options": [
   "A. 6*x^3 - 4*x^2",
   "B. 2*x^2 - 2*x",
   "C. 6*x^2 - 4*x",
   "D. 6*x^2 + 4*x"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "derivative-polynomial-03",
  "question": "Find the second derivative of 3*x^4 + x^3 + x with respect to x.",
  "options": [
   "A. 12*x^3 + 3*x^2 + 1",
   "B. 36*x^3 + 6*x^2",
   "C. 36*x^2 + 6*x",
   "D. 36*x^2 - 6*x"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "derivative-rules-01",
  "question": "Differentiate 3*sin(x) with respect to x.",
  "options": [
   "A. 3*cos(x)",
   "B. 3*sin(x)",
   "C. -3*sin(x)",
   "D. cos(x)"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "derivative-rules-02",
  "question": "Differentiate sin(3*x) with respect to x.",
  "options": [
   "A. cos(3*x)",
   "B. -3*sin(3*x)",
   "C. 3*cos(3*x)",
   "D. 3*sin(3*x)"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "derivative-rules-03",
  "question": "Differentiate 2*x^2*sin(x) with respect to x.",
  "options": [
   "A. 4*x*cos(x)",
   "B. 2*x^2*cos(x) + 4*x*sin(x)",
   "C. 2*x^2*cos(x)",
   "D. -2*x^2*cos(x) + 4*x*sin(x)"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "integral-polynomial-01",
  "question": "Find the antiderivative of 2 with respect to x.",
  "options": [
   "A. 2",
   "B. x^2",
   "C. 4*x",
   "D. 2*x"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "integral-polynomial-02",
  "question": "Find the antiderivative of 3*x^2 with respect to x.",
  "options": [
   "A. x^3",
   "B. 3*x^2/2",
   "C. 3*x^3",
   "D. 3*x^3/2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "integral-polynomial-03",
  "question": "Find the antiderivative of (3*x + 2)^2 with respect to x.",
  "options": [
   "A. (3*x + 2)^3/3",
   "B. (3*x + 2)^3/9",
   "C. (3*x + 2)^3",
   "D. (3*x + 2)^2/2"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "integral-standard-01",
  "question": "Find the antiderivative of 2*cos(x) with respect to x.",
  "options": [
   "A. -2*sin(x)",
   "B. 2*cos(x)",
   "C. -2*cos(x)",
   "D. 2*sin(x)"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "integral-standard-02",
  "question": "Find the antiderivative of 2/x with respect to x.",
  "options": [
   "A. 2*log(Abs(x))",
   "B. 2*log(x)",
   "C. 2/x^2",
   "D. -2/x^2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "integral-standard-03",
  "question": "Find the antiderivative of 3*exp(2*x) with respect to x.",
  "options": [
   "A. 3*exp(2*x)/2",
   "B. 3*exp(2*x)",
   "C. 6*exp(2*x)",
   "D. 3*exp(x)/2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "determinant-matrix-01",
  "question": "Find the determinant of [[2, 1], [1, 3]].",
  "options": [
   "A. 7",
   "B. 5",
   "C. -1",
   "D. 6"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "determinant-matrix-02",
  "question": "Find the determinant of [[3, 1, 2], [0, 2, 2], [0, 1, 4]].",
  "options": [
   "A. 30",
   "B. 6",
   "C. 18",
   "D. 24"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "determinant-matrix-03",
  "question": "Find the determinant of [[2, 1, 1], [2, 2, 2], [1, 3, 4]].",
  "options": [
   "A. 14",
   "B. 6",
   "C. 16",
   "D. 2"
  ],
  "correct_option": "D"
 }
]