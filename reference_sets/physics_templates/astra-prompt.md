You are an independent rater of physics multiple-choice question difficulty. Rate each of the 30 questions below using ONLY the rubric that follows. Work independently: you are not shown anyone else's ratings and must not guess them.

Rules:
- Assessment conditions: scientific calculator allowed, untimed, Newton's second law taught.
- Rate the four dimensions (model_setup, relation_use, direction_reasoning, answer_discrimination) as low, moderate, high, or unknown, following the rubric definitions.
- Number size and wording load are NOT dimensions. Do not let the size of the numbers decide a rating.
- Choose the overall level (easy, medium or hard) by comparison with the rubric's worked anchors, name the nearest anchor, give a confidence between 0 and 1, and a reason of at most three sentences naming the structural features that decide the level.
- Rate every question exactly once, using its question_id. Do not run commands or read files; everything you need is in this message.

=== RUBRIC (physics-1d-v0.1) ===
# Provisional physics difficulty rubric

Rubric version: `physics-1d-v0.1`.
Assessment conditions version: `calculator-untimed-v0.1`.

Use this rubric to check whether a reusable physics MCQ template matches the user's requested
difficulty. Assess the typical concrete expansion independently, then compare its estimated level
with the request. Levels are EdCraft's provisional task-demand conventions and they are
uncalibrated, with no reference labels behind them, so results stay advisory evidence for educator
review and never override failed correctness checks.

## Assessment conditions and scope

Use a scientific calculator, with no time limit, and assume Newton's second law has been taught.
Record any aids, time limit or scaffolding as a different assessment condition.

The pilot covers one body of constant positive mass on one horizontal axis, with `F_net = m a`, in
SI units. Targets are acceleration, net force, mass and a missing force. Weight, gravity, friction
coefficients and angles sit outside this family.

A calculator changes the keystrokes that a large value costs and it leaves the physics reasoning
unchanged, so number size is not a dimension here. Large values can still be `easy`.

A template is rated on concrete expansions of its declared parameter family, including boundary
values that the checks sample. A sampled match cannot establish that every expansion matches.

Technical correctness, educational difficulty and question quality are separate. Distinct wrong
answers do not establish plausible distractors, and a correct template can still carry weak options.

## Dimensions and evidence to record

Rate each dimension `low`, `moderate` or `high`, or `unknown` when the evidence is insufficient. Do
not sum them or apply a weighted formula to produce a difficulty score. Level boundaries are EdCraft
conventions and they are not calibrated thresholds.

| Dimension | Low | Moderate | High |
| --- | --- | --- | --- |
| Model set-up | Net force given directly. | Two collinear forces to combine. | Three forces, or an unknown force to isolate. |
| Relation use | Direct substitution for F or a. | One rearrangement, for example for m. | Rearrangement plus removal of known forces. |
| Direction reasoning | Everything along the positive direction. | One opposing force, direction stated. | Answer direction varies across the family or must be inferred from signs. |
| Answer discrimination | Options fall to a magnitude check. | Eliminating options needs one rule. | Plausible options need the full sign-aware solution. |

### Model set-up

Describe the force list that the stem supplies. Three forces, or an unknown force to isolate, add
bookkeeping before any relation is used. Record the number of forces and whether one is unknown.

### Relation use

State the algebraic steps between the given quantities and the target. One rearrangement, for
example for `m`, stays routine. Rearrangement plus removal of known forces couples the algebra with
the force list, so record the rearranged form.

### Direction reasoning

Record how the answer direction is settled. One opposing force needs the learner to keep the stated
direction through the arithmetic. When the answer direction varies across the family, or must be
inferred from signs, the reasoning is `high`.

### Answer discrimination

For each distractor, explain the error rule the option hypothesis uses and the rule that eliminates
it. The misconception tag is a hypothesis, and without learner data it is not proof that learners
make that error. Assign the dimension from the easiest defensible way to tell the correct answer
from the actual options. Here discrimination means option-distinguishing demand.

## Overall levels and uncertainty

| Level | Anchor description |
| --- | --- |
| `easy` | A single routine step with the net force or the relation supplied, whole-number values and no opposing force. At most one dimension is moderate. Options fall to a magnitude check. |
| `medium` | Two collinear forces to combine, or one rearrangement, with one opposing force whose direction the stem states. Eliminating options needs one rule. |
| `hard` | Three forces or an unknown force to isolate, with a rearrangement and sign-aware reasoning. Plausible options need the full sign-aware solution. |

Levels in this pilot follow the shared vocabulary. Issue #69 used beginner, intermediate and
advanced, and those labels map to `easy`, `medium` and `hard`. Use the shared terms in records.

Choose the closest worked anchor and explain the similarities and the material differences. A
single high dimension does not force `hard`. A shortcut or weak options can lower the complete
MCQ's demand, and unknown evidence is not defaulted to medium.

Record confidence from 0 to 1 in the selected level. It is a self-estimate and it is uncalibrated.
For missing essential information use `estimated_difficulty: null` with an unable-to-assess reason
and confidence 0. A failed template is ineligible for difficulty assessment.

## Reviewer procedure and records

1. Confirm the checks passed and the stem is clear. Repair ineligible cases first.
2. Hide the requested difficulty, generator identity and other ratings. Show the conditions.
3. Explain the solution and each distractor, then record dimension ratings, nearest anchor, overall
   level, confidence and quality concerns independently.
4. Reveal the requested difficulty and apply the comparison rule to the frozen assessment. A
   mismatch remains advisory and never requests automatic revision.

Store records in versioned files, with the rubric and conditions versions, the reviewed parameter
combinations, the dimension ratings with reasons, the closest anchor, the estimated level or null,
confidence and the match result. Increment the rubric version when dimensions, anchors or conditions
change. Code, value or option edits invalidate the previous assessment.

## Validation plan

Target about 60 concrete questions from at least 20 template families across the four target kinds
and all three requested levels. Split by family before tuning and keep variants of one family
together. Use two or three independent physics teachers, with the author disclosed separately.
Record ordinal Krippendorff's alpha for the overall level, per-dimension exact agreement and a
confusion matrix against the adjudicated reference. Calibration against learner responses is
deferred until response data exists.

## Worked anchors

These examples are reviewer training material, and nobody has rated them independently.

### Easy net force given

A net force of 12 N to the right acts on a 3 kg box. Find its acceleration. A: `4 m/s^2` to the
right, the key, from dividing 12 N by 3 kg. B: `36 m/s^2`, from multiplying instead of dividing.
C: `0.25 m/s^2`, from inverting the ratio. D: `15 m/s^2`, from adding the two numbers.

Answer: A. The solution is one substitution, so all four dimensions are low and the options fall to
a magnitude check.

### Medium two opposing forces

A 5 kg cart has 30 N to the right and 10 N to the left acting on it. Find its acceleration.
A: `4 m/s^2` to the right, the key, from a 20 N net force. B: `8 m/s^2` to the right, from adding
the opposing forces. C: `6 m/s^2` to the right, from ignoring the opposing force. D: `4 m/s^2` to
the left, from a direction sign error.

Answer: A. Model set-up and direction reasoning are moderate because two collinear forces must be
combined and the stated direction must survive the arithmetic. Relation use is low. Answer
discrimination is moderate because the shared magnitude in A and D needs the sign checked.

### Hard missing force

A 2 kg block accelerates at `3 m/s^2` to the left. A 10 N force acts to the right and an unknown
force acts to the left. Find the magnitude of the unknown force. A: `16 N`, the key, because
`m a = 6 N` to the left and `F_u - 10 = 6`. B: `4 N`, from ignoring the direction of the
acceleration. C: `6 N`, from reporting the net force. D: `13 N`, from adding the acceleration to a
force.

Answer: A. Model set-up is high because the unknown force must be isolated from three force terms.
Relation use is high because the learner rearranges for the unknown and then removes the known
force. Answer discrimination is high because B, C and D all look plausible until the sign-aware
solution is complete. Direction reasoning is moderate, since the stem names the side of each force.

## Limits

This rubric is provisional and it is uncalibrated. It has no learner data behind it, and its levels
are EdCraft conventions and they are not calibrated thresholds. The misconception tags in the
worked anchors are hypotheses about error rules, and no response data confirms that learners make
those errors. Ratings are advisory evidence for educator review and they never override failed
correctness checks. A template that fails a check is ineligible for whatever level it appears to
carry.

=== QUESTIONS (JSON) ===
[
 {
  "question_id": "acceleration-single-force-01",
  "question": "A 2 kg box has a net force of 20 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. 10.00 m/s²",
   "B. 40.00 m/s²",
   "C. 20.00 m/s²",
   "D. 5.00 m/s²"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "acceleration-single-force-02",
  "question": "A 4 kg box has a net force of 12 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. -3.00 m/s²",
   "B. 48.00 m/s²",
   "C. -6.00 m/s²",
   "D. -1.50 m/s²"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "acceleration-single-force-03",
  "question": "A 4 kg trolley has a net force of 10 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. 2.500 m/s²",
   "B. 40.000 m/s²",
   "C. 5.000 m/s²",
   "D. 1.250 m/s²"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "acceleration-opposing-forces-01",
  "question": "A 5 kg cart has a push of 20 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the magnitude and direction of the object's acceleration?",
  "options": [
   "A. 5.00 m/s² to the right",
   "B. 3.00 m/s² to the right",
   "C. 4.00 m/s² to the right",
   "D. 3.00 m/s² to the left"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "acceleration-opposing-forces-02",
  "question": "A 4 kg crate has a push of 20 N to the right and a drag of 10 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the magnitude and direction of the object's acceleration?",
  "options": [
   "A. 7.500 m/s² to the right",
   "B. 5.000 m/s² to the right",
   "C. 2.500 m/s² to the right",
   "D. 2.500 m/s² to the left"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "acceleration-opposing-forces-03",
  "question": "A 2 kg block has a push of 10 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the magnitude and direction of the object's acceleration?",
  "options": [
   "A. 7.50 m/s² to the right",
   "B. 10.00 m/s² to the right",
   "C. 2.50 m/s² to the left",
   "D. 2.50 m/s² to the right"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "acceleration-three-forces-01",
  "question": "A 2 kg crate has a push of 20 N to the right, a pull of 15 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. 20.00 m/s²",
   "B. 17.50 m/s²",
   "C. -15.00 m/s²",
   "D. 15.00 m/s²"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "acceleration-three-forces-02",
  "question": "A 5 kg crate has a push of 10 N to the right, a pull of 5 N to the right and a drag of 55 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. 14.00 m/s²",
   "B. 3.00 m/s²",
   "C. -8.00 m/s²",
   "D. 8.00 m/s²"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "acceleration-three-forces-03",
  "question": "A 2 kg crate has a push of 30 N to the right, a pull of 15 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. 20.00 m/s²",
   "B. 25.00 m/s²",
   "C. 22.50 m/s²",
   "D. -20.00 m/s²"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "acceleration-from-net-force-01",
  "question": "A 10 kg trolley has a net force of 20 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the magnitude and direction of the object's acceleration?",
  "options": [
   "A. 200.00 m/s² to the right",
   "B. 4.00 m/s² to the right",
   "C. 1.00 m/s² to the right",
   "D. 2.00 m/s² to the right"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "acceleration-from-net-force-02",
  "question": "A 2 kg trolley has a net force of 20 N to the left acting on it. Take left as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the magnitude and direction of the object's acceleration?",
  "options": [
   "A. 40.00 m/s² to the left",
   "B. 20.00 m/s² to the left",
   "C. 10.00 m/s² to the left",
   "D. 5.00 m/s² to the left"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "acceleration-from-net-force-03",
  "question": "A 3 kg trolley has a net force of 15 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the magnitude and direction of the object's acceleration?",
  "options": [
   "A. 5.000 m/s² to the right",
   "B. 45.000 m/s² to the right",
   "C. 10.000 m/s² to the right",
   "D. 2.500 m/s² to the right"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "net-force-single-01",
  "question": "A 5 kg trolley accelerates at 2 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. What is the magnitude and direction of the object's net force?",
  "options": [
   "A. 10.00 N to the left",
   "B. 20.00 N to the right",
   "C. 5.00 N to the right",
   "D. 10.00 N to the right"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "net-force-single-02",
  "question": "A 10 kg trolley accelerates at 3 m/s² to the left. Take right as the positive direction. All forces act along one horizontal line. What is the magnitude and direction of the object's net force?",
  "options": [
   "A. 30.00 N to the right",
   "B. 60.00 N to the left",
   "C. 15.00 N to the left",
   "D. 30.00 N to the left"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "net-force-single-03",
  "question": "A 4 kg trolley accelerates at 2.5 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. What is the magnitude and direction of the object's net force?",
  "options": [
   "A. 10.00 N to the right",
   "B. 10.00 N to the left",
   "C. 20.00 N to the right",
   "D. 5.00 N to the right"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "net-force-leftward-01",
  "question": "A 5 kg cart accelerates at 3 m/s² to the left. Take left as the positive direction. All forces act along one horizontal line. What is the object's net force along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. -15.00 N",
   "B. 30.00 N",
   "C. 7.50 N",
   "D. 15.00 N"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "net-force-leftward-02",
  "question": "A 4 kg cart accelerates at 1.5 m/s² to the left. Take right as the positive direction. All forces act along one horizontal line. What is the object's net force along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. 6.00 N",
   "B. -6.00 N",
   "C. -12.00 N",
   "D. -3.00 N"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "net-force-leftward-03",
  "question": "A 2 kg cart accelerates at 2 m/s² to the right. Take left as the positive direction. All forces act along one horizontal line. What is the object's net force along the positive direction? A negative value means it points the other way.",
  "options": [
   "A. -4.00 N",
   "B. 4.00 N",
   "C. -8.00 N",
   "D. -2.00 N"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "mass-single-01",
  "question": "A net force of 40 N to the right acts on an object that accelerates at 2 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the mass of the object?",
  "options": [
   "A. 20.000 kg",
   "B. 80.000 kg",
   "C. 0.050 kg",
   "D. 10.000 kg"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "mass-single-02",
  "question": "A net force of 12 N to the right acts on an object that accelerates at 3 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the mass of the object?",
  "options": [
   "A. 36.000 kg",
   "B. 0.250 kg",
   "C. 2.000 kg",
   "D. 4.000 kg"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "mass-single-03",
  "question": "A net force of 20 N to the right acts on an object that accelerates at 8 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the mass of the object?",
  "options": [
   "A. 160.000 kg",
   "B. 0.400 kg",
   "C. 1.250 kg",
   "D. 2.500 kg"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "mass-two-forces-01",
  "question": "A push of 20 N to the right and a drag of 5 N to the left act on an object that accelerates at 5 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the mass of the object?",
  "options": [
   "A. 5.00 kg",
   "B. 4.00 kg",
   "C. 12.50 kg",
   "D. 3.00 kg"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "mass-two-forces-02",
  "question": "A push of 40 N to the right and a drag of 15 N to the left act on an object that accelerates at 8 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the mass of the object?",
  "options": [
   "A. 3.125 kg",
   "B. 6.875 kg",
   "C. 5.000 kg",
   "D. 27.500 kg"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "mass-two-forces-03",
  "question": "A push of 10 N to the right and a drag of 35 N to the left act on an object that accelerates at 4 m/s² to the left. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the mass of the object?",
  "options": [
   "A. 11.25 kg",
   "B. 6.25 kg",
   "C. 2.50 kg",
   "D. 8.75 kg"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "missing-force-single-01",
  "question": "A 2 kg block accelerates at 2 m/s² to the left. A push of 10 N to the right acts on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?",
  "options": [
   "A. 4.00 N",
   "B. 14.00 N",
   "C. 6.00 N",
   "D. 18.00 N"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "missing-force-single-02",
  "question": "A 4 kg block accelerates at 3 m/s² to the left. A push of 15 N to the right acts on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?",
  "options": [
   "A. 12.00 N",
   "B. 3.00 N",
   "C. 39.00 N",
   "D. 27.00 N"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "missing-force-single-03",
  "question": "A 4 kg block accelerates at 3 m/s² to the left. A push of 30 N to the right acts on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?",
  "options": [
   "A. 12.00 N",
   "B. 18.00 N",
   "C. 54.00 N",
   "D. 42.00 N"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "missing-force-two-known-01",
  "question": "A 2 kg block accelerates at 2 m/s² to the left. A push of 20 N to the right and a pull of 5 N to the left act on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?",
  "options": [
   "A. 19.00 N",
   "B. 24.00 N",
   "C. 4.00 N",
   "D. 11.00 N"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "missing-force-two-known-02",
  "question": "A 2 kg block accelerates at 2 m/s² to the left. A push of 30 N to the right and a pull of 10 N to the left act on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?",
  "options": [
   "A. 34.00 N",
   "B. 4.00 N",
   "C. 16.00 N",
   "D. 24.00 N"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "missing-force-two-known-03",
  "question": "A 2 kg block accelerates at 1.5 m/s² to the left. A push of 45 N to the right and a pull of 5 N to the left act on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?",
  "options": [
   "A. 48.00 N",
   "B. 43.00 N",
   "C. 3.00 N",
   "D. 37.00 N"
  ],
  "correct_option": "B"
 }
]
