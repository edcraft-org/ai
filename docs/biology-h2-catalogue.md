# Historical Singapore H2 Biology catalogue

The `bio-h2/1` catalogue format supports replay of previously checked and
approved templates. The review page shows the saved stem, answer choices,
key, syllabus outcome and any figure for each selected case. New Biology
questions use independently checked authored inputs. [Current Biology authoring](biology-domain.md)

A stored selection names between one and 32 case IDs from one topic and lists
the approved distractor slots. Slot zero is the correct answer. Slots one
through six resolve to wrong choices curated for each case. The artefact
records the digest of the selected content.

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
The corrected osmosis and graph-axis items have new case IDs. The previous
case records are archived so saved templates can still generate their exact
approved wording. A template that selects the corrected wording requires its
own approval. Review flags the superseded case and recommends authoring the
corrected version before using it with learners.

## Task matching and demand

For mitosis, seasonal food and pollination mismatches, chemiosmosis comparisons,
and inheritance chi-square questions, the offer distinguishes the givens,
learner action, constraints and answer form. For example, asking about mitosis
in growth and repair excludes questions about stages. The original request
stays in the author prompt so the provider can flag other constraints. Outside
these tasks, the author receives a shortlist of potentially relevant cases.
When a teacher requests hard but the exact task has a routine question, review
shows a possible more demanding task. The preview retains the original task.

Two chemiosmosis comparison variants cover proton accumulation and the side
where ATP synthase releases ATP in both organelles. Four distractors are
needed to isolate all four assignments within one question. The default
three isolate three assignments in each variant and cover all four across
the pair. Each variant with two or three distractors checks both processes
and both organelles. Review reports how many assignments the choices isolate.
The choices include a different-side alternative and an anatomically local
alternative. Either pattern by itself leaves a distractor. Earlier
comparisons and their choices remain available to saved approvals.

The grouped chi-square family asks learners to derive expected counts from an
independently assorting two-locus cross, pool genotypes by visible phenotype,
choose degrees of freedom and use the result to test fit. The two examples give
expected counts of 90, 30 and 40 for petal colour and 90, 60 and 10 for leaf
pattern. The exact test statistics are 6.40 and 224/45 (about 4.98), respectively.
Both use two degrees of freedom and the 5% threshold of 5.99. The first rejects
the model and the second fails to reject. A paired control supplies the
statistic and threshold and asks what the comparison means for the model.

The supplied-counts family asks learners to report the numerical χ² statistic
and the conclusion. It supplies observed counts, expected counts and the 5%
critical value of 5.99. The two variants yield χ² = 5.90 and χ² = 6.08, so the
first fails to reject and the second rejects. One preferred distractor divides
by observed counts while keeping the conclusion correct. Another keeps the
correct statistic but reverses the conclusion. A third omits the largest
category by expected count. The three slots are preferred in that order.
The supplied-counts family uses prepared three-class datasets. A teacher
request for a custom dataset, two classes or the statistic alone stops for
review with the relevant coverage gap.

Three preferred distractor slots each isolate one decision in the grouped
family. They misgroup the phenotype classes, use incorrect degrees of freedom
or reverse the test conclusion. Checks report which distinctions are covered.
A request for fewer than three distractors cannot cover all three separately.
These are evidence of reasoning demand. Difficulty ratings remain provisional.

The H2 catalogue covers the four core ideas and two extension topics of
[SEAB syllabus 9477 (2026)](https://isomer-user-content.by.gov.sg/334/3fed64fd-6bf8-4a8b-b81b-931f2f8ccf74/9477_y26_sy.pdf).
Cases cover named outcomes and practical reasoning within the single-best-answer
format. Labelled diagrams, photographs and micrographs are bundled with the
validator. A figure travels in the generated JSON with its accessible
description and credit. Its bytes are included in the selected-case digest.
The same question can be opened from review or regenerated offline.
Constructing diagrams independently, using laboratory apparatus, and writing
extended arguments require separate assessment formats. Microorganism and
infectious-disease cases cover classroom concepts.

The original drawings are generated by `scripts/make_biology_skill_figures.py`
using Pillow. The chart images are kept in the validator package alongside
their attribution metadata in `h2_figures/cases.json`. Any external source
is credited in the question and listed below.

- Onion epidermis light photomicrograph by the Berkshire Community College
  Bioscience Image Library, CC0 1.0. Resized and converted to greyscale.
  [Original photo](https://www.flickr.com/photos/146824358@N03/33605022074/)
- Mitochondrion electron micrograph by the NIH / US Department of Health and
  Human Services, public domain. Re-encoded as PNG.
  [Original photo](https://commons.wikimedia.org/wiki/File:Mitochondrion_186.jpg)
- Enveloped virus electron micrograph by CDC, Erskine L. Palmer and M. L.
  Martin, photo credit Frederick Murphy, public domain. Resized and converted
  to greyscale. [CDC PHIL 8430](https://wwwn.cdc.gov/phil/details.aspx?pid=8430)
