You are an independent rater of chemistry multiple-choice question difficulty. Rate each of the 30 questions below using ONLY the rubric that follows. Work independently: you are not shown anyone else's ratings and must not guess them.

Rules:
- Assessment conditions: untimed paper practice without a calculator or AI assistant, with the relevant prerequisites (chemical formulae, conservation of atoms, balancing by inspection) understood.
- Rate the four dimensions (system_size, balancing_procedure, formula_structure, answer_discrimination) as low, moderate, high, or unknown, following the rubric definitions.
- Choose the overall level (easy, medium or hard) by comparison with the rubric's worked anchors, name the nearest anchor, give a confidence between 0 and 1, and a reason of at most three sentences naming the structural features that decide the level.
- Rate every question exactly once, using its question_id. Do not run commands or read files; everything you need is in this message.

=== RUBRIC ===
# Provisional chemistry difficulty rubric

Rubric version: `chem-balance-v0.1`.
Assessment conditions version: `paper-no-calculator-v0.1`.

Use this rubric to check whether a reusable chemistry balancing MCQ template
matches the user's requested difficulty. Assess the typical concrete expansion
independently, then compare its estimated level with the request. Levels describe
EdCraft's provisional task-demand conventions under the conditions below. They
are uncalibrated and have no reference labels behind them. A match means the
template is consistent with this provisional rubric, so results stay advisory
evidence for educator review and never override failed correctness checks.

## Assessment conditions and scope

Use paper without a calculator, computer algebra system or AI assistant. No
periodic-table lookup is needed: every formula and every atom count comes from
the displayed equation. Assess an untimed practice question with the relevant
chemical prerequisites understood. There is no fixed learner cohort and no
measured learner performance. Record any aids, time limit or scaffolding as a
different assessment condition.

A template is rated on concrete expansions of its declared reaction and slot
family. Pick representative combinations that show the range of demand,
including the reactions the checks sample. Reactions can change the number of
species, the element counts or the first fractional intermediate, so rate the
range you reviewed and report substantial variation. A sampled match cannot
establish that every expansion matches.

Technical correctness, educational difficulty and question quality are separate.
Distinct wrong answers do not establish plausible distractors. A correctly
balanced template can still carry weak options or unclear wording. Record those
concerns separately. This rubric is provisional, uncalibrated and advisory.

## Dimensions and evidence to record

Rate each dimension `low`, `moderate` or `high`, or `unknown` when the evidence is
insufficient. These categories organise the explanation. Do not sum them or apply
a weighted formula to produce a difficulty score. Level boundaries here are
EdCraft conventions and they are not calibrated thresholds.

| Dimension | Low | Moderate | High |
| --- | --- | --- | --- |
| System size | Three species, two elements. | Four species, three elements. | Five or more species, or four or more elements. |
| Balancing procedure | Inspection in one pass. | Ordered inspection where one element appears in two species on a side. | A fractional intermediate that must be cleared by doubling, or back-tracking. |
| Formula structure | Simple subscripts. | One parenthesised group or a multi-digit subscript. | Several groups or a hydrate. |
| Answer discrimination | Options fall to one atom count. | Eliminating needs a full count of one element. | Plausible options need every element counted or the reduction rule. |

### System size and balancing procedure

Balance a correct solution for the chosen expansion and count each element on
both sides. State which element fixes the first coefficient and whether the
learner must revisit an earlier choice. The number of species and distinct
elements is evidence of the required work. Raw species count alone does not set
difficulty because a short equation can still need a fractional step.

Use `low` for inspection in one pass, `moderate` for ordered inspection where one
element appears in two species on a side, and `high` for a fractional
intermediate that must be cleared by doubling, or for back-tracking. Give the
deciding counts behind the rating.

### Formula structure

Identify the formula shapes the learner must read. Simple subscripts keep the
atom count routine. One parenthesised group or a multi-digit subscript adds a
step, and several groups or a hydrate adds more. Formula length alone does not
settle the rating: a long formula with one repeated group can stay moderate.

Use `low` for simple subscripts, `moderate` for one parenthesised group or a
multi-digit subscript, and `high` for several groups or a hydrate.

### Answer discrimination

For each distractor, explain the error rule the option hypothesis uses and the
rule that eliminates it. The misconception tag is a hypothesis. Without learner
data it is not proof that learners make that error. Assign the dimension from the
easiest defensible way to distinguish the correct answer from the actual
options. Unclear or misleading options need repair rather than a higher
difficulty label.

Here discrimination means option-distinguishing demand. Statistical item
discrimination needs learner data and is deferred with calibration.

## Overall levels and uncertainty

| Level | Anchor description |
| --- | --- |
| `easy` | Short inspection with small coefficients. Options fail a quick count. |
| `medium` | Ordered inspection over four species, coefficients up to about 5. |
| `hard` | Requires clearing a fraction or handling groups, with balanced but unreduced options. |

Choose the closest worked anchor and explain the similarities and the material
differences. A single high dimension does not force `hard`. A shortcut or weak
options can lower the complete MCQ's demand. Unknown evidence is not defaulted to
medium.

### Level names

The originating issue names the levels beginner, intermediate and advanced. They
correspond to `easy`, `medium` and `hard` here, and the shared difficulty
vocabulary of every EdCraft domain uses the same three names. The issue's wording
is a synonym table, not a second scale.

Record confidence from 0 to 1 in the selected level. It is a self-estimate and it
is uncalibrated. For missing essential information use `estimated_difficulty:
null` with an unable-to-assess reason and confidence 0. A technically failed
template is ineligible for difficulty assessment.

## Worked anchors

These examples are reviewer training material. They are not held-out reference
items. The levels illustrate the rubric and nobody has rated them independently.

### Easy synthesis

`N2 + H2 → NH3`. A: `1, 3, 2`, B: `1, 3, 1`, C: `2, 6, 4`, D: `1, 1, 1`.

Answer: A, `1, 3, 2`. Three species and two elements keep system size low, and one
pass of inspection finds the coefficients, so balancing procedure is low. The
subscripts are simple and answer discrimination is low because option B fails the
hydrogen count and the others are obviously scaled or the skeleton.

### Medium combustion

`C3H8 + O2 → CO2 + H2O`. A: `1, 5, 3, 4`, B: `1, 5, 3, 5`, C: `2, 10, 6, 8`,
D: `1, 1, 1, 1`.

Answer: A, `1, 5, 3, 4`. Carbon fixes the carbon dioxide coefficient, then hydrogen
fixes water, then oxygen is checked last because it appears in two products on the
right. System size is moderate at four species and three elements, and the order
matters, so balancing procedure is moderate. Formula structure stays low. Answer
discrimination is moderate because each option needs a full count of one element:
option B fails oxygen, option C is balanced but not reduced, and option D is the
skeleton.

### Hard combustion

`C2H6 + O2 → CO2 + H2O`. A: `2, 7, 4, 6`, B: `1, 7, 2, 3`, C: `4, 14, 8, 12`,
D: `2, 7, 4, 5`.

Answer: A, `2, 7, 4, 6`. Carbon and hydrogen first give `1, 7/2, 2, 3`, so oxygen
gives a fractional intermediate that must be cleared by doubling. System size is
moderate at four species and three elements, but balancing procedure is high.
Formula structure stays low. Answer discrimination is high because option B is
unbalanced in oxygen, option C is balanced but not reduced, and option D differs
from the answer by one water, so every plausible option needs a full count or the
reduction rule.

## Reviewer procedure and records

1. Confirm the checks passed and the stem is clear. Repair ineligible cases first.
2. Hide the requested difficulty, generator identity and other ratings. Show the
   conditions, the concrete MCQ and the verified answer.
3. Explain the solution and each distractor, then record dimension ratings, nearest
   anchor, overall level, confidence and quality concerns independently.
4. Reveal the requested difficulty and apply the comparison rule to the frozen
   assessment. A mismatch remains advisory and never requests automatic revision.

Store records in versioned files. Preserve the rubric and conditions versions, the
reviewed reactions and asked slots, the dimension ratings with reasons, the
closest anchor, the estimated level or null, confidence, quality concerns, the
unchanged requested level and the match result. Increment the rubric version when
dimensions, anchors, level decisions or conditions change. Code, formula or option
edits invalidate the previous concrete assessment.

## Validation plan

Target about 60 concrete questions from at least 20 template families across the
catalogue's reaction families and all three requested levels. Split by family
before tuning and keep variants of one family together. Use two or three
independent chemistry teachers or tutors, with the author disclosed separately.
Record ordinal Krippendorff's alpha for the overall level, per-dimension exact
agreement and a confusion matrix against the adjudicated reference. Report
bootstrap intervals that resample families and expect wide intervals. Calibration
against learner responses is deferred until response data exists. This rubric
carries no accepted accuracy threshold.

=== QUESTIONS (JSON) ===
[
 {
  "question_id": "alkane-combustion-01",
  "question": "An alkane burns completely in oxygen to give carbon dioxide and water. Balance the equation CH4 + O2 → CO2 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. CH4 + 2 O2 → CO2 + 2 H2O",
   "B. 2 CH4 + 4 O2 → 2 CO2 + 4 H2O",
   "C. CH4 + 3 O2 → CO2 + 2 H2O"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "alkane-combustion-02",
  "question": "An alkane burns completely in oxygen to give carbon dioxide and water. Balance the equation C4H10 + O2 → CO2 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. 4 C4H10 + 26 O2 → 16 CO2 + 20 H2O",
   "B. 2 C4H10 + 13 O2 → 8 CO2 + 10 H2O",
   "C. 2 C4H10 + 14 O2 → 8 CO2 + 10 H2O",
   "D. C4H10 + 13 O → 4 CO2 + 5 H2O"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "alkane-combustion-03",
  "question": "An alkane burns completely in oxygen to give carbon dioxide and water. When the equation C8H18 + O2 → CO2 + H2O is balanced using the smallest whole-number coefficients, what is the coefficient of O2?",
  "options": [
   "A. 25",
   "B. 26",
   "C. 24",
   "D. 50"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "alcohol-combustion-01",
  "question": "An alcohol burns completely in oxygen to give carbon dioxide and water. Balance the equation C2H5OH + O2 → CO2 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. C2H5OH + 3 O2 → 2 CO2 + 3 H2O",
   "B. 2 C2H5OH + 6 O2 → 4 CO2 + 6 H2O",
   "C. C2H5OH + 4 O2 → 2 CO2 + 3 H2O"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "alcohol-combustion-02",
  "question": "An alcohol burns completely in oxygen to give carbon dioxide and water. Balance the equation C4H9OH + O2 → CO2 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 C4H9OH + 12 O2 → 8 CO2 + 10 H2O",
   "B. C4H9OH + 6 O2 → 4 CO2 + 5 H2O",
   "C. C4H9OH + 7 O2 → 4 CO2 + 5 H2O",
   "D. C4H9OH + 12 O → 4 CO2 + 5 H2O"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "alcohol-combustion-03",
  "question": "An alcohol burns completely in oxygen to give carbon dioxide and water. When the equation C3H7OH + O2 → CO2 + H2O is balanced using the smallest whole-number coefficients, what is the coefficient of O2?",
  "options": [
   "A. 9",
   "B. 10",
   "C. 8",
   "D. 18"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "element-synthesis-01",
  "question": "Two elements combine to form a single compound. Balance the equation H2 + Cl2 → HCl. Use the smallest whole-number coefficients.",
  "options": [
   "A. H2 + Cl2 → 2 HCl",
   "B. 2 H2 + 2 Cl2 → 4 HCl",
   "C. H2 + Cl2 → 3 HCl",
   "D. H2 + Cl2 → HCl"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "element-synthesis-02",
  "question": "Two elements combine to form a single compound. When the equation Mg + O2 → MgO is balanced using the smallest whole-number coefficients, what is the coefficient of O2?",
  "options": [
   "A. 1",
   "B. 2",
   "C. 3"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "element-synthesis-03",
  "question": "Two elements combine to form a single compound. Balance the equation P4 + O2 → P4O10. Use the smallest whole-number coefficients.",
  "options": [
   "A. P4 + 5 O2 → P4O10",
   "B. 2 P4 + 10 O2 → 2 P4O10",
   "C. P4 + 5 O2 → 2 P4O10",
   "D. P4 + O2 → 5 P4O10"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "decomposition-01",
  "question": "One compound breaks down into two simpler substances. Balance the equation MgCO3 → MgO + CO2. Use the smallest whole-number coefficients.",
  "options": [
   "A. MgCO3 → MgO + CO2",
   "B. 2 MgCO3 → 2 MgO + 2 CO2",
   "C. MgCO3 → 2 MgO + CO2",
   "D. 2 MgCO3 → MgO + CO2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "decomposition-02",
  "question": "One compound breaks down into two simpler substances. Balance the equation KClO3 → KCl + O2. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 KClO3 → 2 KCl + 3 O2",
   "B. 4 KClO3 → 4 KCl + 6 O2",
   "C. 2 KClO3 → 2 KCl + 4 O2",
   "D. 2 KClO3 → 3 KCl + 2 O2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "decomposition-03",
  "question": "One compound breaks down into two simpler substances. Balance the equation Ag2O → Ag + O2. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 Ag2O → 4 Ag + O2",
   "B. 4 Ag2O → 8 Ag + 2 O2",
   "C. 2 Ag2O → 4 Ag + 2 O2",
   "D. 2 Ag2O → Ag + 4 O2"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "hydrate-dehydration-01",
  "question": "A hydrated salt loses its water of crystallisation on heating. Balance the equation CaSO4·2H2O → CaSO4 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. CaSO4·2H2O → CaSO4 + 2 H2O",
   "B. 2 CaSO4·2H2O → 2 CaSO4 + 4 H2O",
   "C. CaSO4·2H2O → CaSO4 + 3 H2O",
   "D. CaSO4·2H2O → 2 CaSO4 + H2O"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "hydrate-dehydration-02",
  "question": "A hydrated salt loses its water of crystallisation on heating. Balance the equation BaCl2·2H2O → BaCl2 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 BaCl2·2H2O → 2 BaCl2 + 4 H2O",
   "B. BaCl2·2H2O → BaCl2 + 3 H2O",
   "C. BaCl2·2H2O → 2 BaCl2 + H2O",
   "D. BaCl2·2H2O → BaCl2 + 2 H2O"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "hydrate-dehydration-03",
  "question": "A hydrated salt loses its water of crystallisation on heating. When the equation Na2CO3·10H2O → Na2CO3 + H2O is balanced using the smallest whole-number coefficients, what is the coefficient of H2O?",
  "options": [
   "A. 11",
   "B. 10",
   "C. 9",
   "D. 20"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "neutralisation-01",
  "question": "An acid and a base react to give a salt and water. Balance the equation HCl + NaOH → NaCl + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 HCl + 2 NaOH → 2 NaCl + 2 H2O",
   "B. HCl + NaOH → NaCl + H2O",
   "C. 2 HCl + NaOH → NaCl + H2O",
   "D. HCl + NaOH → 2 NaCl + H2O"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "neutralisation-02",
  "question": "An acid and a base react to give a salt and water. Balance the equation H2SO4 + KOH → K2SO4 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 H2SO4 + 4 KOH → 2 K2SO4 + 4 H2O",
   "B. H2SO4 + 2 KOH → K2SO4 + 2 H2O",
   "C. H2SO4 + 3 KOH → K2SO4 + 2 H2O",
   "D. 2 H2SO4 + KOH → K2SO4 + 2 H2O"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "neutralisation-03",
  "question": "An acid and a base react to give a salt and water. Balance the equation H3PO4 + Ca(OH)2 → Ca3(PO4)2 + H2O. Use the smallest whole-number coefficients.",
  "options": [
   "A. 4 H3PO4 + 6 Ca(OH)2 → 2 Ca3(PO4)2 + 12 H2O",
   "B. 2 H3PO4 + 3 Ca(OH)2 → Ca3(PO4)2 + 6 H2O",
   "C. 3 H3PO4 + 3 Ca(OH)2 → Ca3(PO4)2 + 6 H2O",
   "D. 2 H3PO4 + 3 Ca(OH)2 → 6 Ca3(PO4)2 + H2O"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "metal-acid-01",
  "question": "A metal displaces hydrogen from a dilute acid. Balance the equation Fe + HCl → FeCl2 + H2. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 Fe + 4 HCl → 2 FeCl2 + 2 H2",
   "B. 2 Fe + 2 HCl → FeCl2 + H2",
   "C. Fe + 2 HCl → FeCl2 + H2",
   "D. Fe + 2 HCl → FeCl2 + 2 H"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "metal-acid-02",
  "question": "A metal displaces hydrogen from a dilute acid. Balance the equation Al + HCl → AlCl3 + H2. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 Al + 6 HCl → 2 AlCl3 + 3 H2",
   "B. 4 Al + 12 HCl → 4 AlCl3 + 6 H2",
   "C. 3 Al + 6 HCl → 2 AlCl3 + 3 H2",
   "D. Al + 3 HCl → AlCl3 + 3 H"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "metal-acid-03",
  "question": "A metal displaces hydrogen from a dilute acid. When the equation Zn + HCl → ZnCl2 + H2 is balanced using the smallest whole-number coefficients, what is the coefficient of Zn?",
  "options": [
   "A. 2",
   "B. 3",
   "C. 1"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "single-displacement-01",
  "question": "A more reactive element displaces a less reactive one from its compound. Balance the equation Fe + CuSO4 → FeSO4 + Cu. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 Fe + 2 CuSO4 → 2 FeSO4 + 2 Cu",
   "B. Fe + CuSO4 → 2 FeSO4 + Cu",
   "C. 2 Fe + CuSO4 → FeSO4 + Cu",
   "D. Fe + CuSO4 → FeSO4 + Cu"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "single-displacement-02",
  "question": "A more reactive element displaces a less reactive one from its compound. Balance the equation Cl2 + KBr → KCl + Br2. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 Cl2 + 4 KBr → 4 KCl + 2 Br2",
   "B. Cl2 + 2 KBr → 3 KCl + Br2",
   "C. Cl2 + 2 KBr → 2 KCl + Br2",
   "D. 2 Cl2 + KBr → 2 KCl + Br2"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "single-displacement-03",
  "question": "A more reactive element displaces a less reactive one from its compound. When the equation Na + H2O → NaOH + H2 is balanced using the smallest whole-number coefficients, what is the coefficient of Na?",
  "options": [
   "A. 3",
   "B. 1",
   "C. 4",
   "D. 2"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "precipitation-01",
  "question": "Two soluble compounds react in solution to give an insoluble product and a soluble salt. Balance the equation AgNO3 + NaCl → AgCl + NaNO3. Use the smallest whole-number coefficients.",
  "options": [
   "A. AgNO3 + NaCl → AgCl + NaNO3",
   "B. 2 AgNO3 + 2 NaCl → 2 AgCl + 2 NaNO3",
   "C. AgNO3 + NaCl → 2 AgCl + NaNO3",
   "D. 2 AgNO3 + NaCl → AgCl + NaNO3"
  ],
  "correct_option": "A"
 },
 {
  "question_id": "precipitation-02",
  "question": "Two soluble compounds react in solution to give an insoluble product and a soluble salt. Balance the equation Pb(NO3)2 + KI → PbI2 + KNO3. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 Pb(NO3)2 + 4 KI → 2 PbI2 + 4 KNO3",
   "B. Pb(NO3)2 + 3 KI → PbI2 + 2 KNO3",
   "C. Pb(NO3)2 + 2 KI → PbI2 + 2 KNO3",
   "D. 2 Pb(NO3)2 + KI → PbI2 + 2 KNO3"
  ],
  "correct_option": "C"
 },
 {
  "question_id": "precipitation-03",
  "question": "Two soluble compounds react in solution to give an insoluble product and a soluble salt. Balance the equation Na3PO4 + CaCl2 → Ca3(PO4)2 + NaCl. Use the smallest whole-number coefficients.",
  "options": [
   "A. 4 Na3PO4 + 6 CaCl2 → 2 Ca3(PO4)2 + 12 NaCl",
   "B. 2 Na3PO4 + 3 CaCl2 → Ca3(PO4)2 + 6 NaCl",
   "C. 2 Na3PO4 + 3 CaCl2 → Ca3(PO4)2 + 7 NaCl",
   "D. 2 Na3PO4 + 3 CaCl2 → 6 Ca3(PO4)2 + NaCl"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "carbonate-acid-01",
  "question": "A carbonate or hydrogencarbonate reacts with an acid to give a salt, water and carbon dioxide. Balance the equation NaHCO3 + HCl → NaCl + H2O + CO2. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 NaHCO3 + 2 HCl → 2 NaCl + 2 H2O + 2 CO2",
   "B. 2 NaHCO3 + HCl → NaCl + H2O + CO2",
   "C. NaHCO3 + HCl → 2 NaCl + H2O + CO2",
   "D. NaHCO3 + HCl → NaCl + H2O + CO2"
  ],
  "correct_option": "D"
 },
 {
  "question_id": "carbonate-acid-02",
  "question": "A carbonate or hydrogencarbonate reacts with an acid to give a salt, water and carbon dioxide. Balance the equation MgCO3 + HCl → MgCl2 + H2O + CO2. Use the smallest whole-number coefficients.",
  "options": [
   "A. 2 MgCO3 + 4 HCl → 2 MgCl2 + 2 H2O + 2 CO2",
   "B. MgCO3 + 2 HCl → MgCl2 + H2O + CO2",
   "C. MgCO3 + 3 HCl → MgCl2 + H2O + CO2",
   "D. MgCO3 + HCl → MgCl2 + 2 H2O + CO2"
  ],
  "correct_option": "B"
 },
 {
  "question_id": "carbonate-acid-03",
  "question": "A carbonate or hydrogencarbonate reacts with an acid to give a salt, water and carbon dioxide. Balance the equation K2CO3 + HNO3 → KNO3 + H2O + CO2. Use the smallest whole-number coefficients.",
  "options": [
   "A. K2CO3 + 2 HNO3 → 2 KNO3 + H2O + CO2",
   "B. 2 K2CO3 + 4 HNO3 → 4 KNO3 + 2 H2O + 2 CO2",
   "C. K2CO3 + 3 HNO3 → 2 KNO3 + H2O + CO2",
   "D. K2CO3 + HNO3 → 2 KNO3 + 2 H2O + CO2"
  ],
  "correct_option": "A"
 }
]
