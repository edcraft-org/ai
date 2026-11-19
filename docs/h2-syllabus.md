# Authoring Singapore H2 mathematics and computing questions

Begin the author request with `H2` or `Singapore H2`, choose the subject in the usual form, and describe the desired skill. For an exact syllabus section, begin with its number, for example **H2 topic 6.5. Create a one-sided hypothesis test with known population variance.** The catalogue follows the 2026 school-candidate syllabuses, Mathematics 9758 and Computing 9569.

Each family has application-owned wording, a deterministic answer and a set of misconception recipes. The authoring model selects a family and answers a displayed worked example. A required MCP check grades the claim and searches for a fixed set of distinct options on sampled inputs. A request for more options than the family can supply goes back for revision. The review step shows the checked family. Approval binds the saved artifact to its digest. Expansion uses its saved selection, a seed and the versioned catalogue. A cheap final uniqueness check catches previously unseen collisions. Difficulty and relevance use the ordinary advisory checks.

## Follow a question through the code

1. The H2 authoring mode in `src/edcraft_validator/domains/h2/domain.py` offers the relevant subject catalogue. The model selects a syllabus family. A named section at the start of the request is binding.
2. `math_families.py` and `code_families.py` contain the original items. Each builder accepts an integer case identifier and returns a stem, answer and ordered distractor recipes evaluated for that case. Numerical cases use exact quantities or the rounding stated in the question. Some conceptual cases choose among a small set of reviewed scenarios.
3. `checks.py` compares the claimed example with the family answer, runs the shared property strategies, and records the selected option positions. The validated artifact stores the positions and evidence. The checked format is versioned. Each approval also records a fingerprint of its family. If that family changes, restore the checked revision before replaying the artifact. Changes to an already released family's meaning or rendering require preserving its old renderer under the old format.
4. `domain.py` expands an approved template into a learner-facing question. `tests/test_h2_syllabus.py` exercises the normal author, check, save, reload and preview flow.

For example, Mathematics 3.3 gives a line and plane and asks for their intersection parameter. Computing 3.3 gives the counts of matching rows in two tables and asks for the result size of a left join. Each family supports those question structures. It may only cover part of its syllabus section. Difficulty labels are provisional. Written proofs, practical programming and open-ended explanations need other assessment formats.

[SEAB 2026 A-Level syllabuses](https://www.seab.gov.sg/gce-a-level/a-level-syllabuses-examined-for-school-candidates-2026/)
