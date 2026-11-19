# Chemistry difficulty review sheet

Rubric version: `chem-balance-v0.1`.

Proposed ratings are AI drafted and become reference labels only after
owner review. For each item, read the question and options first, then
compare your own rating with the proposal below it.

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

Your level:

Your dimensions:

Notes:

---
