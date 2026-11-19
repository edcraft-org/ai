# Singapore H2 Biology catalogue

Request Biology as the authoring domain and describe the H2 concept and skill.
For example, ask for a practice family on offspring probabilities from
independently assorting dihybrid crosses. The provider selects matching cases
from the source-controlled catalogue. Review a seeded preview and approve the
exact artifact before generating a batch.

The `bio-h2/1` proposal names between one and twelve case IDs from one topic and
lists ordered distractor slots. Slot zero is the correct answer. Slots one
through six resolve to wrong choices curated for each case. As in monohybrid
authoring, the model proposes three extra recipes and the application chooses a
fixed valid subset. The application adds the exact selected-content digest.
The shared validation check names remain the same.

- Correctness resolves each chosen case. Exact calculations derive the
  independently assorting crosses, Hardy–Weinberg heterozygote frequencies and
  two chi-squared decisions. Other cases use source-controlled answer keys.
- Options checks evaluate every chosen case for distinct answers and distractors.
  Authors can request up to six wrong choices per catalogue question.
- Fidelity checks use the exact canonical stem from the selected case data.
  Case selections carry no model-authored stem, answer or distractor text.
- Difficulty and relevance remain advisory. The H2 rubric is provisional.
  A checked template may need review for a mismatch with the request.

A new seed chooses a case and correct-choice position without calling a model or
MCP. Select multiple cases for variation in the stem. When a saved template's
selected case content changes, generation fails and the template must be
checked again. Changes to unrelated cases preserve its digest.

The H2 catalogue covers the four core ideas and two extension topics of
[SEAB syllabus 9477 (2026)](https://isomer-user-content.by.gov.sg/334/3fed64fd-6bf8-4a8b-b81b-931f2f8ccf74/9477_y26_sy.pdf).
A curated case supports the skill and assumptions of its own stem. Format limits
apply to original diagrams, microscopy and practical manipulation, handwritten
genetic diagrams, extended explanations and ethical argumentation. The catalogue
uses safe conceptual items for microorganisms and infectious disease.

The [monohybrid format](biology-domain.md) remains available for custom crosses
with multiple declared parameters and model-authored wording.
