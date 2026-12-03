You are an independent rater of biology multiple-choice question difficulty. Rate each of the 30 questions below using ONLY the rubric that follows. Work independently: you are not shown anyone else's ratings and must not guess them.

Rules:
- Assessment conditions: untimed paper practice without a calculator or AI assistant, for a learner who knows Mendelian segregation, complete dominance and how to draw a Punnett square.
- Rate the four dimensions (cross_complexity, mapping_steps, conceptual_demand, answer_discrimination) as low, moderate, high, or unknown, following the rubric definitions.
- Number size and wording load are NOT dimensions. Do not let the size of the numbers or the invented organism names decide a rating.
- Choose the overall level (easy, medium or hard) by comparison with the rubric's worked anchors, name the nearest anchor, give a confidence between 0 and 1, and a reason of at most three sentences naming the structural features that decide the level.
- Rate every question exactly once, using its question_id. Do not run commands or read files; everything you need is in this message.

=== RUBRIC (bio-mono-v0.1) ===
# Provisional biology difficulty rubric

Rubric version: `bio-mono-v0.1`.
Assessment conditions version: `paper-no-calculator-v0.1`.

Use this rubric to check whether a reusable monohybrid inheritance MCQ template
matches the user's requested difficulty. Assess the typical concrete expansion
independently, then compare its estimated level with the request. Levels describe
EdCraft's provisional task-demand conventions under the conditions below. They are
uncalibrated and have no reference labels behind them. A match means the template
is consistent with this provisional rubric, so results stay advisory evidence for
educator review and never override failed correctness checks.

The source issue names the levels beginner, intermediate and advanced. EdCraft
shares one vocabulary across domains, so this rubric uses `easy` for beginner,
`medium` for intermediate and `hard` for advanced.

## Assessment conditions and scope

Use paper without a calculator or AI assistant. Assess an untimed practice
question for a learner who knows Mendelian segregation, complete dominance and how
to draw a Punnett square. There is no fixed learner cohort and no measured learner
performance. Record any aids, time limit or scaffolding as a different assessment
condition.

The pilot covers one autosomal gene with two alleles and complete dominance. A
template is rated on concrete expansions of its declared parameter family. Pick
representative crosses that show the range of demand, including the boundary
values that the checks sample. A parameter can change the cross, so rate the range
you reviewed and report substantial variation. A sampled match cannot establish
that every expansion matches.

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
| Cross complexity | At least one homozygous parent with a single outcome class. | One heterozygous parent. | Both parents heterozygous. |
| Mapping steps | Read a genotype probability from the square. | Map genotypes to phenotypes or scale to a count. | Restrict the sample space, then map and scale. |
| Conceptual demand | Direct segregation. | Dominance hides a genotype. | Conditional reasoning on a phenotype. |
| Answer discrimination | Wrong options fall to a sum-to-one check. | One rule separates them. | Options encode competing conditioning errors. |

### Cross complexity and mapping steps

Describe a correct solution for the chosen expansion. State the gametes, the
Punnett square and each step from the square to the answer. Crossing two
heterozygotes produces three genotype classes in unequal proportions, which is the
main source of cross complexity. Mapping steps count the moves after the square:
reading a cell proportion, grouping genotypes into phenotypes, scaling a
probability to an expected count, and restricting the sample space to a given
phenotype.

### Conceptual demand

Identify the ideas that shape the solution. Reading a genotype proportion is direct
segregation. Recognising that a dominant phenotype covers two genotypes is a
connection. Conditioning on a phenotype ("of the purple offspring") changes the
denominator and is the main high-demand idea in this pilot.

### Answer discrimination

For each distractor, explain the error rule the option hypothesis uses and the rule
that eliminates it. The misconception tag is a hypothesis. Without learner data it
is not proof that learners make that error. Assign the dimension from the easiest
defensible way to distinguish the correct answer from the actual options. Unclear or
misleading options need repair rather than a higher difficulty label.

## Overall levels and uncertainty

| Level | Anchor description |
| --- | --- |
| `easy` | A single reading from a simple square, usually with a homozygous parent. At most one dimension is moderate. Options fall to a basic check. |
| `medium` | A genotype-to-phenotype mapping or a scaled count from a heterozygous cross. Eliminating options needs a specific rule. |
| `hard` | Conditional reasoning on a phenotype, often scaled to a count, with options that encode competing conditioning errors. |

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

### Easy single heterozygote cross

In a hypothetical plant, purple petals (P) are completely dominant over white (p).
A `Pp` plant is crossed with a `pp` plant. What is the probability that an offspring
is `pp`? A: `1/2`, B: `1/4`, C: `3/4`, D: `1`.

Answer: A, `1/2`. Half of the gametes of the heterozygous parent carry `p` and every
gamete of the other parent does. Cross complexity is moderate and the other
dimensions are low. The distractors recall the `Pp` by `Pp` result (1/4), give the
dominant share of that cross (3/4) and ignore segregation (1).

### Medium phenotype probability

A `Pp` plant is crossed with a `Pp` plant. What is the probability that an offspring
has purple petals? A: `3/4`, B: `1/4`, C: `2/3`, D: `1/2`.

Answer: A, `3/4`. Both parents are heterozygous and the learner must group `PP` and
`Pp` into one phenotype, so cross complexity is high and mapping and conceptual
demand are moderate. The distractors forget the heterozygote (1/4), treat the three
genotype classes as equally likely (2/3) and give the `Pp` probability instead of the
phenotype (1/2).

### Hard conditional genotype

A `Pp` plant is crossed with a `Pp` plant. Of the offspring with purple petals, what
fraction are expected to be `Pp`? A: `2/3`, B: `1/2`, C: `1`, D: `1/3`.

Answer: A, `2/3`. The learner must restrict the sample space to purple offspring,
so mapping steps and conceptual demand are high. Answer discrimination is high
because the distractors encode competing conditioning errors: the unconditioned
probability (1/2), the reversed condition (1, every `Pp` plant is purple) and the
complementary class (1/3).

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
anchors, level decisions or conditions change. Template edits invalidate the
previous concrete assessment.

## Validation plan

The planned protocol follows the mathematics rubric. Target about 36 concrete
questions from 12 template families across probability, expected count and ratio
questions and all three requested levels. Split by family before tuning and keep
variants of one family together. Use two or three independent biology teachers or
tutors, with the author disclosed separately. Record ordinal Krippendorff's alpha
for the overall level, per-dimension exact agreement and a confusion matrix against
the adjudicated reference. Report bootstrap intervals that resample families and
expect wide intervals. Calibration against learner responses is deferred until
response data exists. This rubric carries no accepted accuracy threshold.

=== QUESTIONS (JSON) ===
[
 {
  "question_id": "conditional-genotype-count-01",
  "question": "In a hypothetical sedge called the marshquill, olive seed colour is completely dominant over white. One Yy individual is crossed with one Yy individual. Of 24 offspring that show olive seed colour, how many are expected to have genotype YY?",
  "options": [
   "A. 6",
   "B. 24",
   "C. 16",
   "D. 8"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "conditional-genotype-count-02",
  "question": "In a hypothetical frog called the fenjump, yellow belly colour is completely dominant over green. One Xx individual is crossed with one Xx individual. Of 36 offspring that show yellow belly colour, how many are expected to have genotype Xx?",
  "options": [
   "A. 18",
   "B. 36",
   "C. 24",
   "D. 12"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "conditional-genotype-count-03",
  "question": "In a hypothetical bee called the goldthorn, gold wing colour is completely dominant over brown. One Uu individual is crossed with one Uu individual. Of 12 offspring that show gold wing colour, how many are expected to have genotype Uu?",
  "options": [
   "A. 6",
   "B. 12",
   "C. 8",
   "D. 4"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "conditional-genotype-probability-01",
  "question": "In a hypothetical finch called the thornquill, amber beak colour is completely dominant over ivory. One Aa individual is crossed with one Aa individual. Of the offspring that show amber beak colour, what is the probability that an offspring has genotype AA?",
  "options": [
   "A. 1/4",
   "B. 1",
   "C. 1/3",
   "D. 2/3"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "conditional-genotype-probability-02",
  "question": "In a hypothetical vine called the mistbell, lobed leaf shape is completely dominant over oval. One Vv individual is crossed with one Vv individual. Of the offspring that show lobed leaf shape, what is the probability that an offspring has genotype Vv?",
  "options": [
   "A. 1/2",
   "B. 1",
   "C. 2/3",
   "D. 1/3"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "conditional-genotype-probability-03",
  "question": "In a hypothetical moth called the palehook, pale wing colour is completely dominant over dark. One Zz individual is crossed with one Zz individual. Of the offspring that show pale wing colour, what is the probability that an offspring has genotype ZZ?",
  "options": [
   "A. 1/3",
   "B. 1",
   "C. 1/4",
   "D. 2/3"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "expected-genotype-count-01",
  "question": "In a hypothetical beetle called the copperback, rust wing colour is completely dominant over grey. One KK individual is crossed with one kk individual. Of 8 offspring, how many are expected to have genotype Kk?",
  "options": [
   "A. 0",
   "B. 4",
   "C. 8",
   "D. 2"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "expected-genotype-count-02",
  "question": "In a hypothetical fly called the glasswing, striped wing pattern is completely dominant over plain. One Gg individual is crossed with one gg individual. Of 8 offspring, how many are expected to have genotype Gg?",
  "options": [
   "A. 4",
   "B. 8",
   "C. 2",
   "D. 6"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "expected-genotype-count-03",
  "question": "In a hypothetical snail called the rainbell, violet shell colour is completely dominant over cream. One Qq individual is crossed with one Qq individual. Of 12 offspring, how many are expected to have genotype Qq?",
  "options": [
   "A. 6",
   "B. 9",
   "C. 4",
   "D. 2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "expected-phenotype-count-01",
  "question": "In a hypothetical skink called the dunrock, sand scale colour is completely dominant over charcoal. One HH individual is crossed with one hh individual. Of 12 offspring, how many are expected to show sand scale colour?",
  "options": [
   "A. 0",
   "B. 6",
   "C. 3",
   "D. 12"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "expected-phenotype-count-02",
  "question": "In a hypothetical plant called the fogreed, silver stem colour is completely dominant over bronze. One Jj individual is crossed with one jj individual. Of 8 offspring, how many are expected to show bronze stem colour?",
  "options": [
   "A. 8",
   "B. 0",
   "C. 2",
   "D. 4"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "expected-phenotype-count-03",
  "question": "In a hypothetical fungus called the duskcap, domed cap shape is completely dominant over flat. One Nn individual is crossed with one Nn individual. Of 24 offspring, how many are expected to show flat cap shape?",
  "options": [
   "A. 18",
   "B. 8",
   "C. 2",
   "D. 6"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "genotype-probability-01",
  "question": "In a hypothetical flowering plant called the glimmerwort, purple petal colour is completely dominant over white. One PP individual is crossed with one pp individual. What is the probability that an offspring has genotype Pp?",
  "options": [
   "A. 1",
   "B. 0",
   "C. 1/4",
   "D. 1/2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "genotype-probability-02",
  "question": "In a hypothetical beetle called the dusk-shell, copper wing colour is completely dominant over slate. One WW individual is crossed with one Ww individual. What is the probability that an offspring has genotype Ww?",
  "options": [
   "A. 1/2",
   "B. 1",
   "C. 1/4",
   "D. 3/4"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "genotype-probability-03",
  "question": "In a hypothetical fern called the mistfern, curled frond shape is completely dominant over straight. One Ff individual is crossed with one Ff individual. What is the probability that an offspring has genotype Ff?",
  "options": [
   "A. 3/4",
   "B. 1/2",
   "C. 1/3",
   "D. 1"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "genotype-ratio-01",
  "question": "In a hypothetical vine called the threadbean, scarlet flower colour is completely dominant over cream. One Oo individual is crossed with one oo individual. What is the expected genotype ratio of the offspring?",
  "options": [
   "A. 1 scarlet : 1 cream",
   "B. 1 Oo : 1 oo",
   "C. 1 OO : 2 Oo : 1 oo",
   "D. 1 OO : 1 oo"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "genotype-ratio-02",
  "question": "In a hypothetical ant called the sunspur, black body colour is completely dominant over tan. One II individual is crossed with one Ii individual. What is the expected genotype ratio of the offspring?",
  "options": [
   "A. 1 II : 2 Ii : 1 ii",
   "B. 1 Ii : 1 ii",
   "C. 3 II : 1 Ii",
   "D. 1 II : 1 Ii"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "genotype-ratio-03",
  "question": "In a hypothetical plant called the dewbell, purple petal colour is completely dominant over white. One Pp individual is crossed with one Pp individual. What is the expected genotype ratio of the offspring?",
  "options": [
   "A. 1 PP : 2 Pp : 1 pp",
   "B. 3 purple : 1 white",
   "C. 1 PP : 1 Pp : 1 pp",
   "D. 1 PP : 2 pp"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "phenotype-probability-01",
  "question": "In a hypothetical grass called the quillgrass, smooth seed coat is completely dominant over wrinkled. One SS individual is crossed with one ss individual. What is the probability that an offspring shows smooth seed coat?",
  "options": [
   "A. 0",
   "B. 1/2",
   "C. 3/4",
   "D. 1"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "phenotype-probability-02",
  "question": "In a hypothetical fly called the amberwing, crimson eye colour is completely dominant over pale. One Ee individual is crossed with one Ee individual. What is the probability that an offspring shows pale eye colour?",
  "options": [
   "A. 1/4",
   "B. 3/4",
   "C. 1/3",
   "D. 1/2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "phenotype-probability-03",
  "question": "In a hypothetical moth called the thornback, banded wing pattern is completely dominant over plain. One Tt individual is crossed with one tt individual. What is the probability that an offspring shows plain wing pattern?",
  "options": [
   "A. 1",
   "B. 0",
   "C. 1/2",
   "D. 3/4"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "phenotype-ratio-01",
  "question": "In a hypothetical gecko called the duskvane, orange scale colour is completely dominant over grey. One Cc individual is crossed with one cc individual. What is the expected phenotype ratio of the offspring?",
  "options": [
   "A. 1 Cc : 1 cc",
   "B. 3 orange : 1 grey",
   "C. 1 orange : 3 grey",
   "D. 1 orange : 1 grey"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "phenotype-ratio-02",
  "question": "In a hypothetical orchid called the moonbell, purple petal colour is completely dominant over white. One Pp individual is crossed with one Pp individual. What is the expected phenotype ratio of the offspring?",
  "options": [
   "A. 1 PP : 2 Pp : 1 pp",
   "B. 3 purple : 1 white",
   "C. 1 purple : 1 white",
   "D. 1 purple : 3 white"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "phenotype-ratio-03",
  "question": "In a hypothetical wasp called the ashwing, silver wing colour is completely dominant over black. One Ww individual is crossed with one Ww individual. What is the expected phenotype ratio of the offspring?",
  "options": [
   "A. 1 WW : 2 Ww : 1 ww",
   "B. 1 silver : 2 black",
   "C. 3 silver : 1 black",
   "D. 2 silver : 1 black"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "self-cross-probability-01",
  "question": "In a hypothetical reed called the nightreed, red stem colour is completely dominant over buff. One RR individual is self-crossed. What is the probability that an offspring has genotype RR?",
  "options": [
   "A. 0",
   "B. 1",
   "C. 1/2",
   "D. 1/4"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "self-cross-probability-02",
  "question": "In a hypothetical newt called the reedswimmer, russet belly colour is completely dominant over cream. One Bb individual is self-crossed. Of the offspring that show russet belly colour, what is the probability that an offspring has genotype BB?",
  "options": [
   "A. 1/3",
   "B. 1/4",
   "C. 1",
   "D. 2/3"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "self-cross-probability-03",
  "question": "In a hypothetical cricket called the duskbell, ochre leg colour is completely dominant over ash. One Dd individual is self-crossed. Of the offspring that show ochre leg colour, what is the probability that an offspring has genotype Dd?",
  "options": [
   "A. 1/2",
   "B. 1",
   "C. 2/3",
   "D. 1/3"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "test-cross-probability-01",
  "question": "In a hypothetical snail called the marshbell, olive shell colour is completely dominant over sand. One Mm individual is crossed with one mm individual. What is the probability that an offspring has genotype mm?",
  "options": [
   "A. 1/4",
   "B. 1/2",
   "C. 3/4",
   "D. 1"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "test-cross-probability-02",
  "question": "In a hypothetical lizard called the sunshade, gold scale colour is completely dominant over dull. One Ll individual is crossed with one ll individual. What is the probability that an offspring shows gold scale colour?",
  "options": [
   "A. 0",
   "B. 1/2",
   "C. 1",
   "D. 3/4"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "test-cross-probability-03",
  "question": "In a hypothetical moss called the embercap, rounded cap shape is completely dominant over pointed. One Cc individual is crossed with one cc individual. What is the probability that an offspring shows pointed cap shape?",
  "options": [
   "A. 1",
   "B. 0",
   "C. 1/2",
   "D. 1/4"
  ],
  "correct_option": "C"
 }
]
