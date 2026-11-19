# Chemistry difficulty review sheet

Rubric version: `chem-balance-v0.1`.

Proposed ratings are AI drafted and become reference labels only after
owner review. For each item, read the question and options first, then
compare your own rating with the ratings below it. Rater A drafted the
proposal. Rater B rated blind, without seeing rater A.

## alkane-combustion-01

Family: `alkane_combustion`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** An alkane burns completely in oxygen to give carbon dioxide and water. Balance the equation CH4 + O2 → CO2 + H2O. Use the smallest whole-number coefficients.

- A. CH4 + 2 O2 → CO2 + 2 H2O (correct)
- B. 2 CH4 + 4 O2 → 2 CO2 + 4 H2O
- C. CH4 + 3 O2 → CO2 + 2 H2O

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Methane combustion has three species and two elements, carbon then hydrogen fix the products in one pass, and the options are separated by a quick atom count.

Rater B level: **medium** (confidence 0.90)  
Rater B dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Rater B reason: Carbon fixes CO2 at 1, hydrogen fixes water at 2, and the four product oxygen atoms require 2 O2 without revisiting coefficients. B is an obvious doubling and C fails the combined oxygen count; this follows the medium anchor with smaller coefficients.

Your level:

Your dimensions:

Notes:

---

## alkane-combustion-02

Family: `alkane_combustion`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** An alkane burns completely in oxygen to give carbon dioxide and water. Balance the equation C4H10 + O2 → CO2 + H2O. Use the smallest whole-number coefficients.

- A. 4 C4H10 + 26 O2 → 16 CO2 + 20 H2O
- B. 2 C4H10 + 13 O2 → 8 CO2 + 10 H2O (correct)
- C. 2 C4H10 + 14 O2 → 8 CO2 + 10 H2O
- D. C4H10 + 13 O → 4 CO2 + 5 H2O

Correct option: **B**

Proposed level: **medium**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion. Propane and butane have four species and three elements, the coefficients must be found in order, and each option needs a full count of one element.

Rater B level: **hard** (confidence 0.94)  
Rater B dimensions: system_size=moderate, balancing_procedure=high, formula_structure=moderate, answer_discrimination=moderate

Rater B reason: Carbon and hydrogen first give 4 CO2 and 5 H2O, requiring 13/2 O2 and doubling the entire equation. The multi-digit hydrogen subscript adds formula demand; A is unreduced, C fails oxygen, and D changes O2 to O, making discrimination easier than in the hard anchor.

Your level:

Your dimensions:

Notes:

---

## alkane-combustion-03

Family: `alkane_combustion`  
Target kind: `coefficient`  
Split: `development`

**Question.** An alkane burns completely in oxygen to give carbon dioxide and water. When the equation C8H18 + O2 → CO2 + H2O is balanced using the smallest whole-number coefficients, what is the coefficient of O2?

- A. 25 (correct)
- B. 26
- C. 24
- D. 50

Correct option: **A**

Proposed level: **hard**  
Proposed dimensions: system_size=moderate, balancing_procedure=high, formula_structure=low, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. Ethane and octane both pass through a fractional oxygen intermediate that must be cleared by doubling, and the coefficient options need the reduction rule as well as an atom count.

Rater B level: **hard** (confidence 0.98)  
Rater B dimensions: system_size=moderate, balancing_procedure=high, formula_structure=moderate, answer_discrimination=high

Rater B reason: Carbon fixes 8 CO2 and hydrogen fixes 9 H2O, giving 25/2 O2 before doubling to 25. The multi-digit subscript and absent coefficient scaffold increase demand; 24 and 26 fail the derived oxygen requirement, while 50 represents an unreduced scaling.

Your level:

Your dimensions:

Notes:

---

## alcohol-combustion-01

Family: `alcohol_combustion`  
Target kind: `balanced_equation`  
Split: `held_out`

**Question.** An alcohol burns completely in oxygen to give carbon dioxide and water. Balance the equation C2H5OH + O2 → CO2 + H2O. Use the smallest whole-number coefficients.

- A. C2H5OH + 3 O2 → 2 CO2 + 3 H2O (correct)
- B. 2 C2H5OH + 6 O2 → 4 CO2 + 6 H2O
- C. C2H5OH + 4 O2 → 2 CO2 + 3 H2O

Correct option: **A**

Proposed level: **medium**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=moderate, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion. Ethanol has four species and three elements, and the hydroxy group must be read before carbon and hydrogen fix the products in order.

Rater B level: **medium** (confidence 0.95)  
Rater B dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Rater B reason: Carbon fixes 2 CO2 and the six hydrogens fix 3 H2O; subtracting the alcohol's oxygen leaves six oxygen atoms supplied by 3 O2. B is doubled and C fails the full oxygen count, closely matching ordered inspection in the medium anchor.

Your level:

Your dimensions:

Notes:

---

## alcohol-combustion-02

Family: `alcohol_combustion`  
Target kind: `balanced_equation`  
Split: `held_out`

**Question.** An alcohol burns completely in oxygen to give carbon dioxide and water. Balance the equation C4H9OH + O2 → CO2 + H2O. Use the smallest whole-number coefficients.

- A. 2 C4H9OH + 12 O2 → 8 CO2 + 10 H2O
- B. C4H9OH + 6 O2 → 4 CO2 + 5 H2O (correct)
- C. C4H9OH + 7 O2 → 4 CO2 + 5 H2O
- D. C4H9OH + 12 O → 4 CO2 + 5 H2O

Correct option: **B**

Proposed level: **hard**  
Proposed dimensions: system_size=moderate, balancing_procedure=high, formula_structure=moderate, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. Methanol needs a fractional oxygen intermediate cleared by doubling, while butanol is a longer ordered count, so the family varies within the hard band.

Rater B level: **medium** (confidence 0.95)  
Rater B dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Rater B reason: Carbon fixes 4 CO2 and hydrogen fixes 5 H2O, after which the alcohol's one oxygen leaves 12 oxygen atoms supplied by 6 O2. No fraction occurs; A is doubled, C fails oxygen, and D improperly changes the oxygen formula, so the slightly larger coefficient does not substantially exceed the medium anchor.

Your level:

Your dimensions:

Notes:

---

## alcohol-combustion-03

Family: `alcohol_combustion`  
Target kind: `coefficient`  
Split: `held_out`

**Question.** An alcohol burns completely in oxygen to give carbon dioxide and water. When the equation C3H7OH + O2 → CO2 + H2O is balanced using the smallest whole-number coefficients, what is the coefficient of O2?

- A. 9 (correct)
- B. 10
- C. 8
- D. 18

Correct option: **A**

Proposed level: **hard**  
Proposed dimensions: system_size=moderate, balancing_procedure=high, formula_structure=moderate, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. Propanol and butanol need a fractional intermediate and coefficients up to nine, and the coefficient options are separated by an atom count or the reduction rule.

Rater B level: **hard** (confidence 0.97)  
Rater B dimensions: system_size=moderate, balancing_procedure=high, formula_structure=low, answer_discrimination=high

Rater B reason: Carbon and hydrogen give 3 CO2 and 4 H2O; accounting for the alcohol's oxygen requires 9/2 O2, then doubling gives 9. The scalar options require deriving the complete balance: 8 and 10 fail oxygen, and 18 is an unreduced scaling.

Your level:

Your dimensions:

Notes:

---

## element-synthesis-01

Family: `element_synthesis`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** Two elements combine to form a single compound. Balance the equation H2 + Cl2 → HCl. Use the smallest whole-number coefficients.

- A. H2 + Cl2 → 2 HCl (correct)
- B. 2 H2 + 2 Cl2 → 4 HCl
- C. H2 + Cl2 → 3 HCl
- D. H2 + Cl2 → HCl

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Both reactions have three species and two elements, and a single pass fixes the product coefficient before the diatomic reactant.

Rater B level: **easy** (confidence 0.99)  
Rater B dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Hydrogen fixes 2 HCl and chlorine then agrees immediately in this three-species, two-element system. B is an obvious doubling, while C and D fail either quick atom count, directly matching the easy anchor.

Your level:

Your dimensions:

Notes:

---

## element-synthesis-02

Family: `element_synthesis`  
Target kind: `coefficient`  
Split: `development`

**Question.** Two elements combine to form a single compound. When the equation Mg + O2 → MgO is balanced using the smallest whole-number coefficients, what is the coefficient of O2?

- A. 1 (correct)
- B. 2
- C. 3

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. The asked diatomic coefficients are one or three, and every wrong option is rejected by one atom count.

Rater B level: **easy** (confidence 0.99)  
Rater B dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Starting with one O2 fixes 2 MgO and then 2 Mg in a single pass. O2 coefficients 2 and 3 only generate reducible multiples, so the small system and direct minimum-coefficient choice match the easy anchor.

Your level:

Your dimensions:

Notes:

---

## element-synthesis-03

Family: `element_synthesis`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** Two elements combine to form a single compound. Balance the equation P4 + O2 → P4O10. Use the smallest whole-number coefficients.

- A. P4 + 5 O2 → P4O10 (correct)
- B. 2 P4 + 10 O2 → 2 P4O10
- C. P4 + 5 O2 → 2 P4O10
- D. P4 + O2 → 5 P4O10

Correct option: **A**

Proposed level: **medium**  
Proposed dimensions: system_size=low, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion without its fourth species. Three synthesis reactions need ordered inspection because the product coefficient fixes the metal or phosphorus first, and the options need one full count.

Rater B level: **easy** (confidence 0.97)  
Rater B dimensions: system_size=low, balancing_procedure=low, formula_structure=moderate, answer_discrimination=low

Rater B reason: Phosphorus already gives a 1:1 ratio, and ten product oxygen atoms require 5 O2 without revision. The multi-digit subscript raises formula structure only; B is doubled and C and D fail phosphorus immediately.

Your level:

Your dimensions:

Notes:

---

## decomposition-01

Family: `decomposition`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** One compound breaks down into two simpler substances. Balance the equation MgCO3 → MgO + CO2. Use the smallest whole-number coefficients.

- A. MgCO3 → MgO + CO2 (correct)
- B. 2 MgCO3 → 2 MgO + 2 CO2
- C. MgCO3 → 2 MgO + CO2
- D. 2 MgCO3 → MgO + CO2

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Both carbonates already balance with every coefficient one, so one inspection pass is enough and the wrong options fail an atom count.

Rater B level: **easy** (confidence 0.91)  
Rater B dimensions: system_size=moderate, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: This three-species system has three elements, but Mg and C each fix unit product coefficients and oxygen already totals 3 on both sides. B is doubled, while C and D fail magnesium, so the complete MCQ remains as direct as the easy anchor.

Your level:

Your dimensions:

Notes:

---

## decomposition-02

Family: `decomposition`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** One compound breaks down into two simpler substances. Balance the equation KClO3 → KCl + O2. Use the smallest whole-number coefficients.

- A. 2 KClO3 → 2 KCl + 3 O2 (correct)
- B. 4 KClO3 → 4 KCl + 6 O2
- C. 2 KClO3 → 2 KCl + 4 O2
- D. 2 KClO3 → 3 KCl + 2 O2

Correct option: **A**

Proposed level: **medium**  
Proposed dimensions: system_size=low, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion at three species. Both chlorates need the potassium or sodium coefficient before oxygen, and one product option needs a full count.

Rater B level: **medium** (confidence 0.83)  
Rater B dimensions: system_size=moderate, balancing_procedure=high, formula_structure=low, answer_discrimination=low

Rater B reason: Matching K and Cl first gives 1 KCl and 3/2 O2, requiring doubling to 2, 2, 3. Unlike the hard anchor, this three-species system has no distributed oxygen sum: C and D fail a quick oxygen count and B is visibly doubled, lowering the complete MCQ to medium.

Your level:

Your dimensions:

Notes:

---

## decomposition-03

Family: `decomposition`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** One compound breaks down into two simpler substances. Balance the equation Ag2O → Ag + O2. Use the smallest whole-number coefficients.

- A. 2 Ag2O → 4 Ag + O2 (correct)
- B. 4 Ag2O → 8 Ag + 2 O2
- C. 2 Ag2O → 4 Ag + 2 O2
- D. 2 Ag2O → Ag + 4 O2

Correct option: **A**

Proposed level: **medium**  
Proposed dimensions: system_size=low, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion at three species. Silver oxide and hydrogen peroxide both need the oxide coefficient before oxygen, so the count is ordered rather than immediate.

Rater B level: **easy** (confidence 0.95)  
Rater B dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Starting with one O2 fixes 2 Ag2O and then 4 Ag directly, avoiding any need to revisit coefficients. B is doubled and both C and D fail oxygen immediately, matching the easy anchor's short inspection.

Your level:

Your dimensions:

Notes:

---

## hydrate-dehydration-01

Family: `hydrate_dehydration`  
Target kind: `balanced_equation`  
Split: `held_out`

**Question.** A hydrated salt loses its water of crystallisation on heating. Balance the equation CaSO4·2H2O → CaSO4 + H2O. Use the smallest whole-number coefficients.

- A. CaSO4·2H2O → CaSO4 + 2 H2O (correct)
- B. 2 CaSO4·2H2O → 2 CaSO4 + 4 H2O
- C. CaSO4·2H2O → CaSO4 + 3 H2O
- D. CaSO4·2H2O → 2 CaSO4 + H2O

Correct option: **A**

Proposed level: **hard**  
Proposed dimensions: system_size=high, balancing_procedure=moderate, formula_structure=high, answer_discrimination=moderate

Proposed reason: Closest anchor is the hard combustion. Both formulas carry a hydrate dot and a multi-digit water count, which is high formula structure, and the water coefficient needs the hydrate multiplication.

Rater B level: **easy** (confidence 0.88)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=high, answer_discrimination=low

Rater B reason: Calcium fixes the salt ratio at 1:1, and the hydrate directly supplies 2 H2O without revision. Despite four elements and hydrate notation, B is simply doubled and C and D fail hydrogen, so the structural shortcut keeps the task near the easy anchor.

Your level:

Your dimensions:

Notes:

---

## hydrate-dehydration-02

Family: `hydrate_dehydration`  
Target kind: `balanced_equation`  
Split: `held_out`

**Question.** A hydrated salt loses its water of crystallisation on heating. Balance the equation BaCl2·2H2O → BaCl2 + H2O. Use the smallest whole-number coefficients.

- A. 2 BaCl2·2H2O → 2 BaCl2 + 4 H2O
- B. BaCl2·2H2O → BaCl2 + 3 H2O
- C. BaCl2·2H2O → 2 BaCl2 + H2O
- D. BaCl2·2H2O → BaCl2 + 2 H2O (correct)

Correct option: **D**

Proposed level: **hard**  
Proposed dimensions: system_size=high, balancing_procedure=moderate, formula_structure=high, answer_discrimination=moderate

Proposed reason: Closest anchor is the hard combustion. Two hydrates with different water counts must be read as one formula each, and the product options are separated only by the multiplied water count.

Rater B level: **easy** (confidence 0.89)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=high, answer_discrimination=low

Rater B reason: Barium fixes a 1:1 salt ratio, and the two waters of crystallisation directly fix 2 H2O. The four elements and hydrate notation do not require coupled balancing: A is doubled and B and C fail a quick hydrogen count.

Your level:

Your dimensions:

Notes:

---

## hydrate-dehydration-03

Family: `hydrate_dehydration`  
Target kind: `coefficient`  
Split: `held_out`

**Question.** A hydrated salt loses its water of crystallisation on heating. When the equation Na2CO3·10H2O → Na2CO3 + H2O is balanced using the smallest whole-number coefficients, what is the coefficient of H2O?

- A. 11
- B. 10 (correct)
- C. 9
- D. 20

Correct option: **B**

Proposed level: **hard**  
Proposed dimensions: system_size=high, balancing_procedure=moderate, formula_structure=high, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. The asked water coefficients are ten and seven after multiplying the hydrate, so the learner must read the dot and then count hydrogen and oxygen.

Rater B level: **easy** (confidence 0.94)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=high, answer_discrimination=low

Rater B reason: Sodium fixes the unchanged salt at a 1:1 ratio, making the displayed ten waters directly determine the answer. The adjacent choices 9 and 11 miscount those units, and 20 doubles them; no full four-element balance is needed despite the hydrate notation.

Your level:

Your dimensions:

Notes:

---

## neutralisation-01

Family: `neutralisation`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** An acid and a base react to give a salt and water. Balance the equation HCl + NaOH → NaCl + H2O. Use the smallest whole-number coefficients.

- A. 2 HCl + 2 NaOH → 2 NaCl + 2 H2O
- B. HCl + NaOH → NaCl + H2O (correct)
- C. 2 HCl + NaOH → NaCl + H2O
- D. HCl + NaOH → 2 NaCl + H2O

Correct option: **B**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Hydrochloric acid and sodium hydroxide balance with every coefficient one, so inspection in one pass is enough.

Rater B level: **easy** (confidence 0.96)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Sodium and chlorine fix unit coefficients, and the two reactant hydrogens already match one water, requiring no revision. Although four elements make system size high, A is doubled and C and D fail chlorine immediately, preserving easy-anchor demand.

Your level:

Your dimensions:

Notes:

---

## neutralisation-02

Family: `neutralisation`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** An acid and a base react to give a salt and water. Balance the equation H2SO4 + KOH → K2SO4 + H2O. Use the smallest whole-number coefficients.

- A. 2 H2SO4 + 4 KOH → 2 K2SO4 + 4 H2O
- B. H2SO4 + 2 KOH → K2SO4 + 2 H2O (correct)
- C. H2SO4 + 3 KOH → K2SO4 + 2 H2O
- D. 2 H2SO4 + KOH → K2SO4 + 2 H2O

Correct option: **B**

Proposed level: **medium**  
Proposed dimensions: system_size=high, balancing_procedure=moderate, formula_structure=moderate, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion. The sulfate and hydroxide groups force the acid coefficient before water, and each wrong option needs one element counted.

Rater B level: **medium** (confidence 0.86)  
Rater B dimensions: system_size=high, balancing_procedure=moderate, formula_structure=low, answer_discrimination=low

Rater B reason: With sulfate matched 1:1, potassium fixes 2 KOH, and the four reactant hydrogens then require 2 H2O. This is ordered inspection across four species and four elements, although C and D fail potassium and A is visibly doubled, making the options weaker than the medium anchor.

Your level:

Your dimensions:

Notes:

---

## neutralisation-03

Family: `neutralisation`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** An acid and a base react to give a salt and water. Balance the equation H3PO4 + Ca(OH)2 → Ca3(PO4)2 + H2O. Use the smallest whole-number coefficients.

- A. 4 H3PO4 + 6 Ca(OH)2 → 2 Ca3(PO4)2 + 12 H2O
- B. 2 H3PO4 + 3 Ca(OH)2 → Ca3(PO4)2 + 6 H2O (correct)
- C. 3 H3PO4 + 3 Ca(OH)2 → Ca3(PO4)2 + 6 H2O
- D. 2 H3PO4 + 3 Ca(OH)2 → 6 Ca3(PO4)2 + H2O

Correct option: **B**

Proposed level: **hard**  
Proposed dimensions: system_size=high, balancing_procedure=moderate, formula_structure=high, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. Aluminium sulfate and calcium phosphate each need a group read twice, the coefficients reach six, and the balanced but scaled option must be rejected by the reduction rule.

Rater B level: **medium** (confidence 0.81)  
Rater B dimensions: system_size=high, balancing_procedure=moderate, formula_structure=high, answer_discrimination=low

Rater B reason: For one salt unit, phosphorus fixes 2 acid units and calcium fixes 3 base units; their 12 hydrogens then require 6 waters without back-tracking. Several parenthesised groups increase formula demand, but C and D fail phosphorus immediately and A is an obvious doubling, keeping this complete MCQ at medium.

Your level:

Your dimensions:

Notes:

---

## metal-acid-01

Family: `metal_acid`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** A metal displaces hydrogen from a dilute acid. Balance the equation Fe + HCl → FeCl2 + H2. Use the smallest whole-number coefficients.

- A. 2 Fe + 4 HCl → 2 FeCl2 + 2 H2
- B. 2 Fe + 2 HCl → FeCl2 + H2
- C. Fe + 2 HCl → FeCl2 + H2 (correct)
- D. Fe + 2 HCl → FeCl2 + 2 H

Correct option: **C**

Proposed level: **medium**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion. The chloride fixes the acid first and hydrogen fixes the gas second, so the inspection is ordered even though the coefficients stay small.

Rater B level: **easy** (confidence 0.96)  
Rater B dimensions: system_size=moderate, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Chlorine fixes 2 HCl, which directly supplies one H2 while iron stays 1:1. A is doubled, B fails iron, and D changes the hydrogen formula, so the fourth species adds little demand beyond the easy anchor.

Your level:

Your dimensions:

Notes:

---

## metal-acid-02

Family: `metal_acid`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** A metal displaces hydrogen from a dilute acid. Balance the equation Al + HCl → AlCl3 + H2. Use the smallest whole-number coefficients.

- A. 2 Al + 6 HCl → 2 AlCl3 + 3 H2 (correct)
- B. 4 Al + 12 HCl → 4 AlCl3 + 6 H2
- C. 3 Al + 6 HCl → 2 AlCl3 + 3 H2
- D. Al + 3 HCl → AlCl3 + 3 H

Correct option: **A**

Proposed level: **hard**  
Proposed dimensions: system_size=moderate, balancing_procedure=high, formula_structure=moderate, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. Aluminium with hydrochloric or sulfuric acid leaves a fractional hydrogen intermediate that must be cleared by doubling, and the sulfate option carries a group.

Rater B level: **medium** (confidence 0.85)  
Rater B dimensions: system_size=moderate, balancing_procedure=high, formula_structure=low, answer_discrimination=low

Rater B reason: For one AlCl3, chlorine fixes 3 HCl and hydrogen gives 3/2 H2, requiring doubling to 2, 6, 2, 3. Unlike the hard anchor's closer distractors, B is visibly doubled, C fails aluminium, and D changes H2 to H, lowering the complete MCQ to medium.

Your level:

Your dimensions:

Notes:

---

## metal-acid-03

Family: `metal_acid`  
Target kind: `coefficient`  
Split: `development`

**Question.** A metal displaces hydrogen from a dilute acid. When the equation Zn + HCl → ZnCl2 + H2 is balanced using the smallest whole-number coefficients, what is the coefficient of Zn?

- A. 2
- B. 3
- C. 1 (correct)

Correct option: **C**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. The asked metal coefficients are one or two, and the two perturbed options are separated by one atom count.

Rater B level: **easy** (confidence 0.98)  
Rater B dimensions: system_size=moderate, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Chlorine fixes 2 HCl, supplying one H2 and allowing the zinc ratio to remain 1:1. Zinc coefficients 2 and 3 merely scale this integer balance, so the requested slot is directly resolved with small coefficients.

Your level:

Your dimensions:

Notes:

---

## single-displacement-01

Family: `single_displacement`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** A more reactive element displaces a less reactive one from its compound. Balance the equation Fe + CuSO4 → FeSO4 + Cu. Use the smallest whole-number coefficients.

- A. 2 Fe + 2 CuSO4 → 2 FeSO4 + 2 Cu
- B. Fe + CuSO4 → 2 FeSO4 + Cu
- C. 2 Fe + CuSO4 → FeSO4 + Cu
- D. Fe + CuSO4 → FeSO4 + Cu (correct)

Correct option: **D**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Iron and copper sulfate balance with every coefficient one, so one pass and a quick count are enough.

Rater B level: **easy** (confidence 0.98)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Iron fixes a 1:1 ratio, and copper plus unchanged sulfate already balance with all coefficients 1. Despite four elements, A is doubled and B and C fail iron, making this a quick inspection task.

Your level:

Your dimensions:

Notes:

---

## single-displacement-02

Family: `single_displacement`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** A more reactive element displaces a less reactive one from its compound. Balance the equation Cl2 + KBr → KCl + Br2. Use the smallest whole-number coefficients.

- A. 2 Cl2 + 4 KBr → 4 KCl + 2 Br2
- B. Cl2 + 2 KBr → 3 KCl + Br2
- C. Cl2 + 2 KBr → 2 KCl + Br2 (correct)
- D. 2 Cl2 + KBr → 2 KCl + Br2

Correct option: **C**

Proposed level: **medium**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion. Aluminium displaces copper with coefficients up to three, and the halogen displacement needs the product coefficient before the halogen molecule.

Rater B level: **easy** (confidence 0.95)  
Rater B dimensions: system_size=moderate, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Chlorine fixes 2 KCl, potassium fixes 2 KBr, and bromine then matches one Br2 without revision. A is doubled and B and D fail chlorine, so the four-species equation still has easy-anchor inspection demand.

Your level:

Your dimensions:

Notes:

---

## single-displacement-03

Family: `single_displacement`  
Target kind: `coefficient`  
Split: `development`

**Question.** A more reactive element displaces a less reactive one from its compound. When the equation Na + H2O → NaOH + H2 is balanced using the smallest whole-number coefficients, what is the coefficient of Na?

- A. 3
- B. 1
- C. 4
- D. 2 (correct)

Correct option: **D**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Both alkali metals give a coefficient of two, and the options differ by one or by the reduction rule.

Rater B level: **medium** (confidence 0.80)  
Rater B dimensions: system_size=moderate, balancing_procedure=high, formula_structure=low, answer_discrimination=high

Rater B reason: Sodium and oxygen first give equal unit coefficients for Na, H2O and NaOH, leaving 1/2 H2 and requiring doubling. The choices require recognising that 1 and 3 cannot complete an integer balance and 4 is unreduced, but the tiny counts and direct 1:1 relationships make this less demanding than the hard combustion anchor.

Your level:

Your dimensions:

Notes:

---

## precipitation-01

Family: `precipitation`  
Target kind: `balanced_equation`  
Split: `held_out`

**Question.** Two soluble compounds react in solution to give an insoluble product and a soluble salt. Balance the equation AgNO3 + NaCl → AgCl + NaNO3. Use the smallest whole-number coefficients.

- A. AgNO3 + NaCl → AgCl + NaNO3 (correct)
- B. 2 AgNO3 + 2 NaCl → 2 AgCl + 2 NaNO3
- C. AgNO3 + NaCl → 2 AgCl + NaNO3
- D. 2 AgNO3 + NaCl → AgCl + NaNO3

Correct option: **A**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Silver nitrate and sodium chloride balance with every coefficient one, and the options fail a single atom count.

Rater B level: **easy** (confidence 0.97)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Silver and sodium fix unit product coefficients, while chloride and unchanged nitrate already match. Five elements increase nominal system size, but B is doubled and C and D fail silver immediately, keeping the task easy.

Your level:

Your dimensions:

Notes:

---

## precipitation-02

Family: `precipitation`  
Target kind: `balanced_equation`  
Split: `held_out`

**Question.** Two soluble compounds react in solution to give an insoluble product and a soluble salt. Balance the equation Pb(NO3)2 + KI → PbI2 + KNO3. Use the smallest whole-number coefficients.

- A. 2 Pb(NO3)2 + 4 KI → 2 PbI2 + 4 KNO3
- B. Pb(NO3)2 + 3 KI → PbI2 + 2 KNO3
- C. Pb(NO3)2 + 2 KI → PbI2 + 2 KNO3 (correct)
- D. 2 Pb(NO3)2 + KI → PbI2 + 2 KNO3

Correct option: **C**

Proposed level: **medium**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=moderate, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion. Lead iodide and iron hydroxide need the metal nitrate or chloride coefficient before the hydroxide or iodide, so the count is ordered.

Rater B level: **medium** (confidence 0.79)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=moderate, answer_discrimination=low

Rater B reason: For one PbI2, iodine fixes 2 KI, then potassium fixes 2 KNO3 and the parenthesised nitrate count agrees without revision. Five elements and one parenthesised group add bookkeeping, although A is doubled, B fails iodine and D fails lead, making this easier procedurally than the medium anchor.

Your level:

Your dimensions:

Notes:

---

## precipitation-03

Family: `precipitation`  
Target kind: `balanced_equation`  
Split: `held_out`

**Question.** Two soluble compounds react in solution to give an insoluble product and a soluble salt. Balance the equation Na3PO4 + CaCl2 → Ca3(PO4)2 + NaCl. Use the smallest whole-number coefficients.

- A. 4 Na3PO4 + 6 CaCl2 → 2 Ca3(PO4)2 + 12 NaCl
- B. 2 Na3PO4 + 3 CaCl2 → Ca3(PO4)2 + 6 NaCl (correct)
- C. 2 Na3PO4 + 3 CaCl2 → Ca3(PO4)2 + 7 NaCl
- D. 2 Na3PO4 + 3 CaCl2 → 6 Ca3(PO4)2 + NaCl

Correct option: **B**

Proposed level: **hard**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=high, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. Calcium phosphate carries a phosphate group with a coefficient of six for sodium chloride, and the balanced scaled option needs the reduction rule.

Rater B level: **medium** (confidence 0.87)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=moderate, answer_discrimination=low

Rater B reason: For one product salt, phosphorus fixes 2 Na3PO4, calcium fixes 3 CaCl2, and sodium then fixes 6 NaCl without revisiting coefficients. Five elements and one parenthesised group add work, but A is doubled and C and D fail sodium, supporting medium rather than hard.

Your level:

Your dimensions:

Notes:

---

## carbonate-acid-01

Family: `carbonate_acid`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** A carbonate or hydrogencarbonate reacts with an acid to give a salt, water and carbon dioxide. Balance the equation NaHCO3 + HCl → NaCl + H2O + CO2. Use the smallest whole-number coefficients.

- A. 2 NaHCO3 + 2 HCl → 2 NaCl + 2 H2O + 2 CO2
- B. 2 NaHCO3 + HCl → NaCl + H2O + CO2
- C. NaHCO3 + HCl → 2 NaCl + H2O + CO2
- D. NaHCO3 + HCl → NaCl + H2O + CO2 (correct)

Correct option: **D**

Proposed level: **easy**  
Proposed dimensions: system_size=low, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Proposed reason: Closest anchor is the easy synthesis. Sodium bicarbonate and hydrochloric acid already balance with every coefficient one, so inspection is immediate.

Rater B level: **easy** (confidence 0.91)  
Rater B dimensions: system_size=high, balancing_procedure=low, formula_structure=low, answer_discrimination=low

Rater B reason: Sodium, chlorine and carbon fix unit coefficients, after which hydrogen is 2:2 and oxygen is 3:3 with no changes. Although there are five species and five elements, A is doubled and B and C fail sodium, so the options preserve easy-anchor demand.

Your level:

Your dimensions:

Notes:

---

## carbonate-acid-02

Family: `carbonate_acid`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** A carbonate or hydrogencarbonate reacts with an acid to give a salt, water and carbon dioxide. Balance the equation MgCO3 + HCl → MgCl2 + H2O + CO2. Use the smallest whole-number coefficients.

- A. 2 MgCO3 + 4 HCl → 2 MgCl2 + 2 H2O + 2 CO2
- B. MgCO3 + 2 HCl → MgCl2 + H2O + CO2 (correct)
- C. MgCO3 + 3 HCl → MgCl2 + H2O + CO2
- D. MgCO3 + HCl → MgCl2 + 2 H2O + CO2

Correct option: **B**

Proposed level: **medium**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=low, answer_discrimination=moderate

Proposed reason: Closest anchor is the medium combustion. Five species and three elements need the acid coefficient before water and carbon dioxide, and every option needs a full count.

Rater B level: **medium** (confidence 0.84)  
Rater B dimensions: system_size=high, balancing_procedure=moderate, formula_structure=low, answer_discrimination=low

Rater B reason: Matching magnesium first lets chlorine fix 2 HCl, hydrogen fix one water, and carbon fix one CO2; oxygen is then checked across both products. Five species and five elements require more tracking, but A is doubled and C and D fail chlorine immediately.

Your level:

Your dimensions:

Notes:

---

## carbonate-acid-03

Family: `carbonate_acid`  
Target kind: `balanced_equation`  
Split: `development`

**Question.** A carbonate or hydrogencarbonate reacts with an acid to give a salt, water and carbon dioxide. Balance the equation K2CO3 + HNO3 → KNO3 + H2O + CO2. Use the smallest whole-number coefficients.

- A. K2CO3 + 2 HNO3 → 2 KNO3 + H2O + CO2 (correct)
- B. 2 K2CO3 + 4 HNO3 → 4 KNO3 + 2 H2O + 2 CO2
- C. K2CO3 + 3 HNO3 → 2 KNO3 + H2O + CO2
- D. K2CO3 + HNO3 → 2 KNO3 + 2 H2O + CO2

Correct option: **A**

Proposed level: **hard**  
Proposed dimensions: system_size=moderate, balancing_procedure=moderate, formula_structure=high, answer_discrimination=high

Proposed reason: Closest anchor is the hard combustion. Calcium or potassium nitrate carries a parenthesised group, the acid coefficient must be found first, and the scaled option needs the reduction rule.

Rater B level: **medium** (confidence 0.90)  
Rater B dimensions: system_size=high, balancing_procedure=moderate, formula_structure=low, answer_discrimination=low

Rater B reason: Potassium fixes 2 KNO3, nitrogen fixes 2 HNO3, and hydrogen and carbon fix one water and one CO2; oxygen finally totals 9 on each side. This five-species, five-element equation needs ordered inspection, although B is doubled and C and D fail nitrogen, keeping discrimination low.

Your level:

Your dimensions:

Notes:

---
