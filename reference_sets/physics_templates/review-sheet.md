# Physics difficulty review sheet

Rubric version: `physics-1d-v0.1`.

Proposed ratings are AI drafted and become reference labels only after
owner review. For each item, read the question and options first, then
compare your own rating with the ratings below it. Rater A drafted the
proposal. Rater B rated blind, without seeing rater A.

## acceleration-single-force-01

Family: `acceleration-single-force`  
Target: `acceleration`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 2 kg box has a net force of 20 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.

- A. 10.00 m/s² (correct)
- B. 40.00 m/s²
- C. 20.00 m/s²
- D. 5.00 m/s²

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case. The net force is given directly, every answer is positive and whole or terminating, and the options fall to a magnitude check.

Rater B level: **easy** (confidence 0.99)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Rater B reason: The resultant is supplied, so a = 20/2 = 10 requires one direct substitution with positive direction. Multiplication, doubling and halving distractors fall to a magnitude check, matching the easy anchor.

Your level:

Your dimensions:

Notes:

---

## acceleration-single-force-02

Family: `acceleration-single-force`  
Target: `acceleration`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 4 kg box has a net force of 12 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.

- A. -3.00 m/s² (correct)
- B. 48.00 m/s²
- C. -6.00 m/s²
- D. -1.50 m/s²

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case with one moderate direction step. The stem states that the net force points against the positive axis, so the learner keeps a negative sign through one substitution, while the options still fall to a magnitude check.

Rater B level: **easy** (confidence 0.94)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=low

Rater B reason: The supplied leftward resultant gives a = -12/4 = -3, adding only a stated-direction conversion to the easy anchor. All option magnitudes differ, so the unsigned product and doubled or halved answers can be eliminated without resolving a same-magnitude sign pair.

Your level:

Your dimensions:

Notes:

---

## acceleration-single-force-03

Family: `acceleration-single-force`  
Target: `acceleration`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 4 kg trolley has a net force of 10 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.

- A. 2.500 m/s² (correct)
- B. 40.000 m/s²
- C. 5.000 m/s²
- D. 1.250 m/s²

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case with awkward magnitudes. The relation is supplied, the values stay exact at three decimals, and the three options differ from the key in magnitude.

Rater B level: **easy** (confidence 0.98)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Rater B reason: The supplied resultant gives a = 10/4 = 2.5 in one positive-direction substitution. Product, doubled and halved distractors require only a magnitude check; the noninteger result adds no structural demand under calculator conditions.

Your level:

Your dimensions:

Notes:

---

## acceleration-opposing-forces-01

Family: `acceleration-opposing-forces`  
Target: `acceleration`  
Answer form: `magnitude_and_direction`  
Split: `development`

**Question.** A 5 kg cart has a push of 20 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the magnitude and direction of the object's acceleration?

- A. 5.00 m/s² to the right
- B. 3.00 m/s² to the right (correct)
- C. 4.00 m/s² to the right
- D. 3.00 m/s² to the left

Correct option: **B**

Proposed level: **medium**  
Proposed dimensions: model_setup=moderate, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium two-force case. Two collinear forces must be combined, the stem states the drag direction, and the equal-magnitude sign-error option makes the learner check the direction.

Rater B level: **medium** (confidence 0.99)  
Rater B dimensions: model_setup=moderate, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: Two stated opposing forces give a = (20 - 5)/5 = 3 to the right, exactly matching the medium anchor's structure. The distractors add opposing forces, omit drag or reverse the correct direction; the shared magnitude requires a direction check.

Your level:

Your dimensions:

Notes:

---

## acceleration-opposing-forces-02

Family: `acceleration-opposing-forces`  
Target: `acceleration`  
Answer form: `magnitude_and_direction`  
Split: `development`

**Question.** A 4 kg crate has a push of 20 N to the right and a drag of 10 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the magnitude and direction of the object's acceleration?

- A. 7.500 m/s² to the right
- B. 5.000 m/s² to the right
- C. 2.500 m/s² to the right (correct)
- D. 2.500 m/s² to the left

Correct option: **C**

Proposed level: **medium**  
Proposed dimensions: model_setup=moderate, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium two-force case with awkward magnitudes. Two collinear forces must be combined, the drag direction is stated, and the options separate only after the subtraction and the sign are kept.

Rater B level: **medium** (confidence 0.99)  
Rater B dimensions: model_setup=moderate, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: Combining two opposing forces before substitution gives a = (20 - 10)/4 = 2.5 to the right. Adding forces, ignoring drag and reversing direction reproduce the medium anchor's distractor structure.

Your level:

Your dimensions:

Notes:

---

## acceleration-opposing-forces-03

Family: `acceleration-opposing-forces`  
Target: `acceleration`  
Answer form: `magnitude_and_direction`  
Split: `development`

**Question.** A 2 kg block has a push of 10 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the magnitude and direction of the object's acceleration?

- A. 7.50 m/s² to the right
- B. 10.00 m/s² to the right
- C. 2.50 m/s² to the left
- D. 2.50 m/s² to the right (correct)

Correct option: **D**

Proposed level: **medium**  
Proposed dimensions: model_setup=moderate, relation_use=low, direction_reasoning=high, answer_discrimination=high

Proposed reason: Nearest anchor is the medium two-force case with a direction that changes across the family. The learner must combine the forces, notice that the net force changes side, and use the sign-aware solution to discard the reversed option.

Rater B level: **medium** (confidence 0.98)  
Rater B dimensions: model_setup=moderate, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: The learner subtracts two opposing forces and divides by mass, obtaining 2.5 to the right. The options include adding forces, copying the push's numerical value and reversing the correct direction, so the same-magnitude pair needs the medium anchor's direction check.

Your level:

Your dimensions:

Notes:

---

## acceleration-three-forces-01

Family: `acceleration-three-forces`  
Target: `acceleration`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 2 kg crate has a push of 20 N to the right, a pull of 15 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.

- A. 20.00 m/s²
- B. 17.50 m/s²
- C. -15.00 m/s²
- D. 15.00 m/s² (correct)

Correct option: **D**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the hard three-force case. Three forces must be combined, the drag direction is stated, and the three options use different force combinations before the division by the mass.

Rater B level: **medium** (confidence 0.86)  
Rater B dimensions: model_setup=high, relation_use=low, direction_reasoning=high, answer_discrimination=moderate

Rater B reason: Three known forces give a = (20 + 15 - 5)/2 = 15, with the resultant's sign determined from their combination. Compared with the medium anchor, one extra known force adds bookkeeping, but no unknown-force isolation is needed; adding all magnitudes, omitting drag and reversing the sign are eliminated by the force sum and a direction check.

Your level:

Your dimensions:

Notes:

---

## acceleration-three-forces-02

Family: `acceleration-three-forces`  
Target: `acceleration`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 5 kg crate has a push of 10 N to the right, a pull of 5 N to the right and a drag of 55 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.

- A. 14.00 m/s²
- B. 3.00 m/s²
- C. -8.00 m/s² (correct)
- D. 8.00 m/s²

Correct option: **C**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=low, direction_reasoning=high, answer_discrimination=moderate

Proposed reason: Nearest anchor is the hard three-force case with a net force that always points against the positive axis. The learner combines three forces and keeps a negative sign through the division.

Rater B level: **medium** (confidence 0.85)  
Rater B dimensions: model_setup=high, relation_use=low, direction_reasoning=high, answer_discrimination=moderate

Rater B reason: The signed sum gives a = (10 + 5 - 55)/5 = -8, requiring inference of the resultant direction from three known forces. The extra force increases bookkeeping relative to the medium anchor, but relation use remains direct; adding magnitudes, ignoring drag and reversing the resultant sign explain the alternatives.

Your level:

Your dimensions:

Notes:

---

## acceleration-three-forces-03

Family: `acceleration-three-forces`  
Target: `acceleration`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 2 kg crate has a push of 30 N to the right, a pull of 15 N to the right and a drag of 5 N to the left acting on it. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the object's acceleration along the positive direction? A negative value means it points the other way.

- A. 20.00 m/s² (correct)
- B. 25.00 m/s²
- C. 22.50 m/s²
- D. -20.00 m/s²

Correct option: **A**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=low, direction_reasoning=high, answer_discrimination=high

Proposed reason: Nearest anchor is the hard three-force case with a net force that changes side across the family. The full sign-aware solution is needed because the reversed option repeats the correct magnitude.

Rater B level: **medium** (confidence 0.86)  
Rater B dimensions: model_setup=high, relation_use=low, direction_reasoning=high, answer_discrimination=moderate

Rater B reason: Three known forces yield a = (30 + 15 - 5)/2 = 20, and the answer sign follows from the resultant. This extends the medium anchor's force combination without unknown-force algebra; the alternatives add magnitudes, omit drag or reverse the correct sign.

Your level:

Your dimensions:

Notes:

---

## acceleration-from-net-force-01

Family: `acceleration-from-net-force`  
Target: `acceleration`  
Answer form: `magnitude_and_direction`  
Split: `development`

**Question.** A 10 kg trolley has a net force of 20 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the magnitude and direction of the object's acceleration?

- A. 200.00 m/s² to the right
- B. 4.00 m/s² to the right
- C. 1.00 m/s² to the right
- D. 2.00 m/s² to the right (correct)

Correct option: **D**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case. The net force is supplied, the answer is positive and the options differ in magnitude, so the learner needs one substitution and one magnitude check.

Rater B level: **easy** (confidence 0.99)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Rater B reason: The resultant is supplied directly, giving a = 20/10 = 2 to the right. All options share the stated direction, and multiplication, doubling and halving errors fall to a magnitude check.

Your level:

Your dimensions:

Notes:

---

## acceleration-from-net-force-02

Family: `acceleration-from-net-force`  
Target: `acceleration`  
Answer form: `magnitude_and_direction`  
Split: `development`

**Question.** A 2 kg trolley has a net force of 20 N to the left acting on it. Take left as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the magnitude and direction of the object's acceleration?

- A. 40.00 m/s² to the left
- B. 20.00 m/s² to the left
- C. 10.00 m/s² to the left (correct)
- D. 5.00 m/s² to the left

Correct option: **C**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case with the positive axis pointing left. Every answer is positive along that axis, so the direction wording adds no extra reasoning.

Rater B level: **easy** (confidence 0.99)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Rater B reason: Left is explicitly positive, so a = 20/2 = 10 is a direct positive-direction substitution. Every option points left, leaving only product, doubled and halved magnitudes to reject.

Your level:

Your dimensions:

Notes:

---

## acceleration-from-net-force-03

Family: `acceleration-from-net-force`  
Target: `acceleration`  
Answer form: `magnitude_and_direction`  
Split: `development`

**Question.** A 3 kg trolley has a net force of 15 N to the right acting on it. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the magnitude and direction of the object's acceleration?

- A. 5.000 m/s² to the right (correct)
- B. 45.000 m/s² to the right
- C. 10.000 m/s² to the right
- D. 2.500 m/s² to the right

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case with terminating fractions. The net force is supplied and the magnitude check still separates every option.

Rater B level: **easy** (confidence 0.99)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Rater B reason: The supplied resultant gives a = 15/3 = 5 to the right in one substitution. The product and factor-of-two distractors differ in magnitude, exactly matching the easy anchor's demand.

Your level:

Your dimensions:

Notes:

---

## net-force-single-01

Family: `net-force-single`  
Target: `net_force`  
Answer form: `magnitude_and_direction`  
Split: `held_out`

**Question.** A 5 kg trolley accelerates at 2 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. What is the magnitude and direction of the object's net force?

- A. 10.00 N to the left
- B. 20.00 N to the right
- C. 5.00 N to the right
- D. 10.00 N to the right (correct)

Correct option: **D**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case. The mass and the acceleration are supplied, the product is a whole number and the options fall to a magnitude check.

Rater B level: **easy** (confidence 0.94)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=moderate

Rater B reason: Finding F = 5 × 2 = 10 requires direct substitution with no force combination, like the easy anchor. Doubled and halved values fail the magnitude check, while the opposite-direction duplicate requires the single rule that net force follows acceleration.

Your level:

Your dimensions:

Notes:

---

## net-force-single-02

Family: `net-force-single`  
Target: `net_force`  
Answer form: `magnitude_and_direction`  
Split: `held_out`

**Question.** A 10 kg trolley accelerates at 3 m/s² to the left. Take right as the positive direction. All forces act along one horizontal line. What is the magnitude and direction of the object's net force?

- A. 30.00 N to the right
- B. 60.00 N to the left
- C. 15.00 N to the left
- D. 30.00 N to the left (correct)

Correct option: **D**

Proposed level: **medium**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium one-rule case. The acceleration points against the positive axis and the reversed option repeats the correct magnitude, so the direction rule is needed to eliminate it.

Rater B level: **easy** (confidence 0.81)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: F = 10 × 3 = 30 to the left remains a direct substitution, and the requested physical direction is supplied by the acceleration. Although the nonpositive direction and opposite-direction duplicate add a direction rule beyond the easy anchor, there is no force combination or required signed output; doubled and halved magnitudes are routine eliminations.

Your level:

Your dimensions:

Notes:

---

## net-force-single-03

Family: `net-force-single`  
Target: `net_force`  
Answer form: `magnitude_and_direction`  
Split: `held_out`

**Question.** A 4 kg trolley accelerates at 2.5 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. What is the magnitude and direction of the object's net force?

- A. 10.00 N to the right (correct)
- B. 10.00 N to the left
- C. 20.00 N to the right
- D. 5.00 N to the right

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case with terminating magnitudes. The relation is supplied and the options differ in magnitude.

Rater B level: **easy** (confidence 0.94)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=moderate

Rater B reason: Direct substitution gives F = 4 × 2.5 = 10 to the right, with no additional model construction. The opposite-direction duplicate adds one direction rule to the easy anchor, while doubled and halved options fall to magnitude checking.

Your level:

Your dimensions:

Notes:

---

## net-force-leftward-01

Family: `net-force-leftward`  
Target: `net_force`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 5 kg cart accelerates at 3 m/s² to the left. Take left as the positive direction. All forces act along one horizontal line. What is the object's net force along the positive direction? A negative value means it points the other way.

- A. -15.00 N
- B. 30.00 N
- C. 7.50 N
- D. 15.00 N (correct)

Correct option: **D**

Proposed level: **easy**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=low

Proposed reason: Nearest anchor is the easy net-force case with the positive axis pointing left. The acceleration is along that axis, so the signed component is positive and one product settles the answer.

Rater B level: **easy** (confidence 0.93)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=low, answer_discrimination=moderate

Rater B reason: Left is defined as positive, so F = 5 × 3 = +15 is one direct positive-direction substitution. The negative duplicate requires respecting the stated axis, while doubled and halved distractors fail by magnitude; this is a small discrimination increase over the easy anchor.

Your level:

Your dimensions:

Notes:

---

## net-force-leftward-02

Family: `net-force-leftward`  
Target: `net_force`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 4 kg cart accelerates at 1.5 m/s² to the left. Take right as the positive direction. All forces act along one horizontal line. What is the object's net force along the positive direction? A negative value means it points the other way.

- A. 6.00 N
- B. -6.00 N (correct)
- C. -12.00 N
- D. -3.00 N

Correct option: **B**

Proposed level: **medium**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium one-rule case. The acceleration points left while the positive axis points right, and the reversed option keeps the same magnitude, so the signed component and the sign rule are both needed.

Rater B level: **medium** (confidence 0.74)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: Direct substitution gives F = 4 × (-1.5) = -6, but the learner must encode the stated leftward acceleration against a right-positive axis. Unlike the easy anchor, the positive duplicate prevents magnitude-only selection, making the combined coordinate conversion and sign discrimination a borderline medium demand.

Your level:

Your dimensions:

Notes:

---

## net-force-leftward-03

Family: `net-force-leftward`  
Target: `net_force`  
Answer form: `signed_component`  
Split: `development`

**Question.** A 2 kg cart accelerates at 2 m/s² to the right. Take left as the positive direction. All forces act along one horizontal line. What is the object's net force along the positive direction? A negative value means it points the other way.

- A. -4.00 N (correct)
- B. 4.00 N
- C. -8.00 N
- D. -2.00 N

Correct option: **A**

Proposed level: **medium**  
Proposed dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium one-rule case. The acceleration points right while the positive axis points left, so the signed component is negative and the reversed option needs the same sign rule.

Rater B level: **medium** (confidence 0.74)  
Rater B dimensions: model_setup=low, relation_use=low, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: The rightward acceleration is negative on the stated left-positive axis, giving F = 2 × (-2) = -4. Direct relation use resembles the easy anchor, but coordinate conversion and a same-magnitude positive distractor make sign discrimination essential, placing this at the medium boundary.

Your level:

Your dimensions:

Notes:

---

## mass-single-01

Family: `mass-single`  
Target: `mass`  
Answer form: `magnitude`  
Split: `held_out`

**Question.** A net force of 40 N to the right acts on an object that accelerates at 2 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the mass of the object?

- A. 20.000 kg (correct)
- B. 80.000 kg
- C. 0.050 kg
- D. 10.000 kg

Correct option: **A**

Proposed level: **medium**  
Proposed dimensions: model_setup=low, relation_use=moderate, direction_reasoning=low, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium one-rearrangement case. The learner rearranges F = m a for the mass, and the inverted ratio is the single rule that removes one option.

Rater B level: **easy** (confidence 0.91)  
Rater B dimensions: model_setup=low, relation_use=moderate, direction_reasoning=low, answer_discrimination=low

Rater B reason: The resultant is supplied and both vectors are positive, so the only added demand over the easy anchor is rearranging to m = F/a = 20. Product, reciprocal and half-value distractors fall to magnitude checking, leaving just one moderate dimension.

Your level:

Your dimensions:

Notes:

---

## mass-single-02

Family: `mass-single`  
Target: `mass`  
Answer form: `magnitude`  
Split: `held_out`

**Question.** A net force of 12 N to the right acts on an object that accelerates at 3 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the mass of the object?

- A. 36.000 kg
- B. 0.250 kg
- C. 2.000 kg
- D. 4.000 kg (correct)

Correct option: **D**

Proposed level: **medium**  
Proposed dimensions: model_setup=low, relation_use=moderate, direction_reasoning=low, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium one-rearrangement case with larger multiples. The learner rearranges for the mass and uses the inverted-ratio option to test whether the division is the right way round.

Rater B level: **easy** (confidence 0.91)  
Rater B dimensions: model_setup=low, relation_use=moderate, direction_reasoning=low, answer_discrimination=low

Rater B reason: One routine rearrangement gives m = 12/3 = 4, with the resultant already supplied and no opposing directions. Compared with the easy anchor, only relation use increases; product, reciprocal and half-value alternatives are distinguished by magnitude.

Your level:

Your dimensions:

Notes:

---

## mass-single-03

Family: `mass-single`  
Target: `mass`  
Answer form: `magnitude`  
Split: `held_out`

**Question.** A net force of 20 N to the right acts on an object that accelerates at 8 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The net force given is the resultant of all horizontal forces on the object. What is the mass of the object?

- A. 160.000 kg
- B. 0.400 kg
- C. 1.250 kg
- D. 2.500 kg (correct)

Correct option: **D**

Proposed level: **medium**  
Proposed dimensions: model_setup=low, relation_use=moderate, direction_reasoning=low, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium one-rearrangement case with a wider pair of values. The relation is rearranged once and the options are separated by the direction of the division.

Rater B level: **easy** (confidence 0.90)  
Rater B dimensions: model_setup=low, relation_use=moderate, direction_reasoning=low, answer_discrimination=low

Rater B reason: Rearranging once gives m = 20/8 = 2.5, without force combination or sign reasoning. Product, reciprocal and half-value distractors require a magnitude check, and the noninteger quotient adds no structural demand under calculator conditions.

Your level:

Your dimensions:

Notes:

---

## mass-two-forces-01

Family: `mass-two-forces`  
Target: `mass`  
Answer form: `magnitude`  
Split: `development`

**Question.** A push of 20 N to the right and a drag of 5 N to the left act on an object that accelerates at 5 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the mass of the object?

- A. 5.00 kg
- B. 4.00 kg
- C. 12.50 kg
- D. 3.00 kg (correct)

Correct option: **D**

Proposed level: **medium**  
Proposed dimensions: model_setup=moderate, relation_use=high, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium two-force case with a rearrangement. The learner removes the drag from the push and then rearranges F = m a for the mass.

Rater B level: **medium** (confidence 0.96)  
Rater B dimensions: model_setup=moderate, relation_use=moderate, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: Two opposing forces must be combined before rearranging to m = (20 - 5)/5 = 3. Relative to the medium anchor, the target adds a routine rearrangement; subtraction rejects the summed-force and push-only alternatives, while 12.5 uses an incorrect divisor on the force sum.

Your level:

Your dimensions:

Notes:

---

## mass-two-forces-02

Family: `mass-two-forces`  
Target: `mass`  
Answer form: `magnitude`  
Split: `development`

**Question.** A push of 40 N to the right and a drag of 15 N to the left act on an object that accelerates at 8 m/s² to the right. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the mass of the object?

- A. 3.125 kg (correct)
- B. 6.875 kg
- C. 5.000 kg
- D. 27.500 kg

Correct option: **A**

Proposed level: **medium**  
Proposed dimensions: model_setup=moderate, relation_use=high, direction_reasoning=moderate, answer_discrimination=moderate

Proposed reason: Nearest anchor is the medium two-force case with awkward magnitudes. The net force is formed first, then the mass follows from one rearrangement.

Rater B level: **medium** (confidence 0.96)  
Rater B dimensions: model_setup=moderate, relation_use=moderate, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: The learner combines two stated opposing forces and rearranges to m = (40 - 15)/8 = 3.125. The alternatives use summed forces, ignore drag or divide the force sum by an incorrect value, so the medium anchor's subtraction rule plus routine rearrangement decides the answer.

Your level:

Your dimensions:

Notes:

---

## mass-two-forces-03

Family: `mass-two-forces`  
Target: `mass`  
Answer form: `magnitude`  
Split: `development`

**Question.** A push of 10 N to the right and a drag of 35 N to the left act on an object that accelerates at 4 m/s² to the left. Take right as the positive direction. All forces act along one horizontal line. The forces described are the only horizontal forces acting on the object. What is the mass of the object?

- A. 11.25 kg
- B. 6.25 kg (correct)
- C. 2.50 kg
- D. 8.75 kg

Correct option: **B**

Proposed level: **hard**  
Proposed dimensions: model_setup=moderate, relation_use=high, direction_reasoning=high, answer_discrimination=high

Proposed reason: Nearest anchor is the hard sign-aware case. The drag is larger than the push and the acceleration points left, so the learner must keep both negatives, remove the known forces and then rearrange for the mass.

Rater B level: **medium** (confidence 0.94)  
Rater B dimensions: model_setup=moderate, relation_use=moderate, direction_reasoning=moderate, answer_discrimination=moderate

Rater B reason: The two-force model gives m = (10 - 35)/(-4) = 6.25, with acceleration explicitly stated leftward. A magnitude-difference shortcut avoids any need to infer an unknown direction; the alternatives add magnitudes or use either force alone, keeping the demand near the medium anchor.

Your level:

Your dimensions:

Notes:

---

## missing-force-single-01

Family: `missing-force-single`  
Target: `missing_force`  
Answer form: `magnitude`  
Split: `development`

**Question.** A 2 kg block accelerates at 2 m/s² to the left. A push of 10 N to the right acts on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?

- A. 4.00 N
- B. 14.00 N (correct)
- C. 6.00 N
- D. 18.00 N

Correct option: **B**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Proposed reason: Nearest anchor is the hard missing-force case. The unknown drag must balance the known push and also supply the net force, while the acceleration points away from the positive axis.

Rater B level: **hard** (confidence 0.98)  
Rater B dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Rater B reason: Two physical forces include one unknown, requiring 10 - D = 2(-2) and hence D = 14, matching the hard anchor's isolation and sign-aware algebra. The alternatives report net force, reverse the acceleration contribution or double that contribution; both 14 and 18 exceed the push, so a direction-only inequality does not settle the answer.

Your level:

Your dimensions:

Notes:

---

## missing-force-single-02

Family: `missing-force-single`  
Target: `missing_force`  
Answer form: `magnitude`  
Split: `development`

**Question.** A 4 kg block accelerates at 3 m/s² to the left. A push of 15 N to the right acts on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?

- A. 12.00 N
- B. 3.00 N
- C. 39.00 N
- D. 27.00 N (correct)

Correct option: **D**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Proposed reason: Nearest anchor is the hard missing-force case with larger known forces. The learner adds the net force to the known push before isolating the unknown force.

Rater B level: **hard** (confidence 0.98)  
Rater B dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Rater B reason: The unknown in the two-force model must be isolated through 15 - D = 4(-3), giving D = 27. As in the hard anchor, net-force reporting and the wrong acceleration sign must be rejected, and the doubled-contribution option 39 prevents selection merely by requiring drag to exceed the push.

Your level:

Your dimensions:

Notes:

---

## missing-force-single-03

Family: `missing-force-single`  
Target: `missing_force`  
Answer form: `magnitude`  
Split: `development`

**Question.** A 4 kg block accelerates at 3 m/s² to the left. A push of 30 N to the right acts on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?

- A. 12.00 N
- B. 18.00 N
- C. 54.00 N
- D. 42.00 N (correct)

Correct option: **D**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Proposed reason: Nearest anchor is the hard missing-force case with a wider mass range. The unknown is isolated from one known force, and the net force is added with the correct sign.

Rater B level: **hard** (confidence 0.98)  
Rater B dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Rater B reason: The two-force equation 30 - D = 4(-3) requires isolation of the unknown and gives D = 42. Reporting 12 as the net force, subtracting to obtain 18 or doubling the acceleration contribution to obtain 54 are rejected through the complete signed relation, closely matching the hard anchor.

Your level:

Your dimensions:

Notes:

---

## missing-force-two-known-01

Family: `missing-force-two-known`  
Target: `missing_force`  
Answer form: `magnitude`  
Split: `held_out`

**Question.** A 2 kg block accelerates at 2 m/s² to the left. A push of 20 N to the right and a pull of 5 N to the left act on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?

- A. 19.00 N (correct)
- B. 24.00 N
- C. 4.00 N
- D. 11.00 N

Correct option: **A**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Proposed reason: Nearest anchor is the hard missing-force case with two known forces. The learner combines the push and the pull, adds the net force and then isolates the unknown drag.

Rater B level: **hard** (confidence 0.99)  
Rater B dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Rater B reason: Three physical forces include one unknown, requiring 20 - 5 - D = 2(-2) and D = 19. This adds a known-force removal to the hard anchor; ignoring the pull gives 24, reporting net force gives 4 and reversing the acceleration contribution gives 11.

Your level:

Your dimensions:

Notes:

---

## missing-force-two-known-02

Family: `missing-force-two-known`  
Target: `missing_force`  
Answer form: `magnitude`  
Split: `held_out`

**Question.** A 2 kg block accelerates at 2 m/s² to the left. A push of 30 N to the right and a pull of 10 N to the left act on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?

- A. 34.00 N
- B. 4.00 N
- C. 16.00 N
- D. 24.00 N (correct)

Correct option: **D**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Proposed reason: Nearest anchor is the hard missing-force case with larger known forces. Two known forces must be combined before the net force is added and the unknown isolated.

Rater B level: **hard** (confidence 0.99)  
Rater B dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Rater B reason: The learner must isolate an unknown among three forces using 30 - 10 - D = 2(-2), yielding D = 24. Compared with the hard anchor, the extra known force adds bookkeeping, and the alternatives correspond to ignoring that force, reporting net force or reversing the acceleration contribution.

Your level:

Your dimensions:

Notes:

---

## missing-force-two-known-03

Family: `missing-force-two-known`  
Target: `missing_force`  
Answer form: `magnitude`  
Split: `held_out`

**Question.** A 2 kg block accelerates at 1.5 m/s² to the left. A push of 45 N to the right and a pull of 5 N to the left act on it and an unknown drag acts on it. Take right as the positive direction. All forces act along one horizontal line. The drag force acts to the left. The forces described, including the drag force, are the only horizontal forces acting on the object. What is the magnitude of the drag force?

- A. 48.00 N
- B. 43.00 N (correct)
- C. 3.00 N
- D. 37.00 N

Correct option: **B**

Proposed level: **hard**  
Proposed dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Proposed reason: Nearest anchor is the hard missing-force case with terminating decimals. The learner combines two known forces, adds the net force and isolates the unknown drag.

Rater B level: **hard** (confidence 0.99)  
Rater B dimensions: model_setup=high, relation_use=high, direction_reasoning=moderate, answer_discrimination=high

Rater B reason: Three forces with one unknown require 45 - 5 - D = 2(-1.5), giving D = 43 through sign-aware isolation. The alternatives ignore the known leftward pull, report the net force or reverse the acceleration contribution, preserving the hard anchor's full-solution discrimination demand.

Your level:

Your dimensions:

Notes:

---
