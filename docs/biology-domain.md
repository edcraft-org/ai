# Biology authoring and independent checks

New Biology questions use an authored monohybrid cross (`bio-mono/0.1`) or
plant-count goodness-of-fit problem (`bio-fit/0.1`). The model creates the
parameter domain, proposes worked answers and supplies distractor recipes. The
application renders the question from the typed inputs, derives the key
independently and checks each proposed key or option against it. Saved
[H2 Biology catalogue questions](biology-h2-catalogue.md) can still be replayed.

Every template has a finite parameter domain. Validation checks that domain with
the shared Hypothesis property checker. Explicit boundary examples run first, a
small domain is enumerated completely, and a larger domain is sampled within a
limited budget. The full product is never materialised.

## Scope and non-goals

In scope are one autosomal gene with two alleles, complete dominance, Mendelian
segregation and hypothetical organisms or traits. A question may ask for an
exact offspring probability, an expected count, or a labelled genotype or
phenotype ratio. A probability or count may be conditioned on an offspring
phenotype.

These constructs are refused with a named code rather than approximated:

| Construct | Failure code |
| --- | --- |
| Incomplete dominance or codominance | `UNSUPPORTED_DOMINANCE` |
| X-linked, Y-linked or mitochondrial inheritance | `UNSUPPORTED_INHERITANCE` |
| More than two alleles | `UNSUPPORTED_ALLELE_COUNT` |
| Non-Mendelian segregation | `UNSUPPORTED_SEGREGATION` |
| A real organism, breed or human disease term | `REAL_ORGANISM_REFERENCE` |

Dihybrid crosses, linkage, epistasis, lethal genotypes, penetrance, pedigrees,
multi-generation crosses and inference of parents from offspring require other
operations. Unsupported requests return a capability or format limitation.
Teachers review relevance and demand separately from correctness.

## Chi-square goodness of fit

A `bio-fit/0.1` item declares two to six labelled phenotype categories. Each has
a finite axis of observed counts and a positive expected weight. At least one
count must vary. The rendered stem presents the observed counts and the
expected ratio or expected counts. For each variant, the application normalizes
the weights to the observed sample size and requires every expected count to
be at least five. It then computes the chi-square statistic with exact fractions
and displays it to two decimal places. When the stem supplies a critical value,
the decision uses the unrounded statistic and rejects if the value is exceeded.

The application compares all claimed examples with its calculation. It checks
the requested fixed subset of distractor recipes on each sampled input, using
the displayed statistic and, where relevant, the decision to identify equivalent
options. Boundary checks include the lowest and highest declared counts.

## Template contract (`bio-mono/0.1`)

A template declares one gene, its assumptions, one to four parameters, one
cross, one question, learner-facing text, an answer recipe and zero or more
distractors. Every record forbids extra fields and uses strict validation.

- `gene`: one upper-case `symbol` plus distinct `dominant_phenotype` and
  `recessive_phenotype` words.
- `assumptions`: `inheritance`, `dominance`, `segregation` and `allele_count`.
  Unsupported values parse so the checker can name them.
- `parameters`: named `genotype`, `phenotype` or `count` values. Genotype
  parameters allow at most three canonical tokens, phenotype parameters allow at
  most two values (`dominant` and `recessive`), and count parameters allow at
  most twelve integers from 1 to 10000. The largest permitted declared domain is
  therefore 3 by 3 by 3 by 12, which is 324 combinations.
- `cross`: `parent1` and `parent2` name genotype parameters. Using the same name
  twice declares a self-cross.
- `question`: `quantity` is `probability`, `expected_count` or `ratio`.
  Probability questions require a `target`. Expected-count questions require a
  `target` and an `offspring_count`. Ratio questions require a `ratio_kind` and
  no target, given or count. `target.kind` is `genotype` or `phenotype`, and
  `given.phenotype` is `dominant` or `recessive`.
- `text.template`: stored learner-facing text with `{organism}`, `{trait}`,
  `{dominant_phenotype}`, `{recessive_phenotype}`, optional
  `{given_phenotype}` and every declared parameter name.
- `answer_recipe`: `rule: "exact"` plus one to three claimed examples. Each
  claimed example names a declared combination and an authored answer.
- `distractors`: rules from the closed vocabulary below, each with a
  `misconception` tag and an optional `reason`. An authoring proposal supplies
  exactly three more recipes than requested. The checked artifact stores exactly
  the requested number.

Every reference must name a declared parameter of the right kind. Every declared
parameter must be referenced at least once. A `genes` list or any other extra
field is a schema error.

## Answer forms

Values are exact throughout. Probabilities are `fractions.Fraction`, counts are
integers and ratios are reduced labelled pairs or triples.

| Quantity | Accepted answer | Examples |
| --- | --- | --- |
| `probability` | An integer or a simple fraction with optional spaces around the bar | `0`, `1`, `1/2`, `1 / 3`, `2/4` |
| `expected_count` | A non-negative integer | `0`, `6`, `20` |
| `ratio` | `count label` parts separated by colons, in any order, each label at most once | `1 PP : 2 Pp : 1 pp`, `1 white : 3 purple` |

Equality is exact after reduction. The claimed answer `2/4` equals the key `1/2`,
and `6 purple : 2 white` equals `3 purple : 1 white`. Decimals, percentages and
unlabelled ratios are rejected. The key `0` and the key `1` are both valid
probabilities, so a certain or impossible genotype is expressible.

## Distractor rules

Each rule recomputes the key under a changed model of the question. For an
expected count it multiplies the resulting probability by the declared offspring
count. Applicability is decided once from the template shape.

| Rule | Value | Applicable when |
| --- | --- | --- |
| `unconditioned` | The target probability without the given phenotype | A given phenotype is set |
| `reverse_condition` | The given probability conditioned on the target | A given phenotype is set |
| `forget_heterozygote` | Heterozygotes treated as recessive for the phenotype mapping | The target is a phenotype or a given phenotype is set |
| `phenotype_for_genotype` | The probability of the target genotype's phenotype | The target is a genotype |
| `uniform_genotype_classes` | Each genotype class present in the square taken as equally likely | Probability or expected count |
| `complement` | One minus the key, or the count minus the key | Probability or expected count |
| `swap_dominance` | The recessive allele treated as dominant for the phenotype mapping | The target is a phenotype or a given phenotype is set |
| `genotype_ratio_for_phenotype` | The genotype ratio | A phenotype ratio question |
| `phenotype_ratio_for_genotype` | The phenotype ratio | A genotype ratio question |
| `fixed_value` | A parsed literal value of the same answer kind | Any question |

For every checked variant, each distractor must be defined, must be a
probability in the interval from zero to one or a non-negative integer count,
must differ from the key and must differ from every other distractor. An
inapplicable rule fails the option check instead of being skipped. A template
with no distractors fails with `NO_OPTIONS`.

## What the checks establish

Before the blocking checks, the application evaluates the proposed recipes
against the same sample of up to 32 inputs, including declared claimed examples
and boundary cases. It selects the first set of the requested size that has no
sampled undefined, wrong-form or equivalent options. The comparison uses exact
values and the rendered option text. If the pool has the wrong size, contains a
structurally invalid rule or admits no fixed set, the authoring workflow can
request a complete replacement using the failure evidence. The selected recipes
then go through the existing checks. Previously checked artifacts continue to
load and generate questions with their saved recipes.

Three blocking tools decide approval:

1. `biology_verify_cross` computes the key for every checked variant and
   compares every claimed example with it by exact value.
2. `biology_validate_options` computes every distractor for every checked variant
   and applies the range, key-collision and pairwise-distinctness rules.
3. `biology_verify_text_fidelity` checks that new stems use the rendered
   inputs. Historic monohybrid prose uses deterministic anchors and the blind
   parse-back on a staggered set of rendered variants.

The property checker receives explicit boundary examples first, namely every
claimed example, the all-first combination and the all-last combination. When
the declared domain fits within the example budget, it is enumerated whole.
When it is larger, the checker samples it. Each variant reserves one execution
call, and exhausting the call or time budget fails with
`PROPERTY_CHECK_BUDGET_EXCEEDED`.

The evidence is exact for every checked variant and covers the tested inputs
only. A small domain is covered
completely, and a large domain is covered by the shared property checker within
its documented budget. The evidence records `examples_checked`,
`declared_domain_size`, `whole_domain`, the checking budgets and the seed.

The cross and option checks run in the tool process. They evaluate closed
template data with exact fractions and never execute model-authored code or
expressions, so the isolated worker that maths needs for SymPy adds nothing.
The property checker's call and time budget still limits each run.

## Text fidelity

New crosses render the parents, phenotype mapping, target, condition and
offspring count from the checked input. New counts render the table and task
from the corresponding values. Archived monohybrid templates with authored
prose use the following anchor and parse-back checks.

- Every declared parameter must appear as a placeholder.
- `{given_phenotype}` must appear exactly when the question declares a given
  phenotype.
- Unknown placeholders fail.
- Outside placeholders the text may not contain digits, a two-letter token over
  the gene symbol, a zygosity word such as `heterozygous`, `homozygous` or
  `true-breeding`, or an unsupported inheritance word such as `x-linked`,
  `incomplete`, `dihybrid` or `pedigree`.
- Organism, trait and phenotype words reach the learner through placeholders,
  so they follow the same rules on digits, genotype tokens and zygosity or
  inheritance words.
- Placeholders are plain names. A conversion or format spec such as
  `{parent1!s:.1}` could reshape a rendered fact and is rejected.
- Real-organism terms are refused in the same way as the cross check.
- The parsed text must be exactly the deterministic rendering of a declared
  variant.

The blind parse-back is a conservative identity check on a staggered set of
variants. Variant `k` gives the parameter at position `i` its value at index
`(k + i) mod n`, where `n` is the length of that parameter's value list. Every
declared value is therefore read at least once, and parameters with equal value
lists are read off the diagonal (for example `PP` crossed with `pp`). A
placeholder written into the wrong role, or text that only misbehaves for one
value, makes some reading disagree with the item. There are as many variants as
the longest value list, at most twelve. A separate model reads each rendered text without seeing the template,
the key or the distractors, and returns the parents, quantity, target, given
phenotype, offspring count, ratio kind, phenotypes, dominance, inheritance, gene
count, whether the organism is real, the segregation rule, any additional rule
such as offspring dying or biased transmission, and whose genotype or phenotype
the question asks about. The plugin compares each
reading exactly with its variant. Parents are compared as an unordered pair and
genotype targets are case-sensitive. Dominance must be complete, inheritance
autosomal or unspecified, the gene count one, the organism not real, segregation
Mendelian or unspecified, the list of additional rules empty and the sampled
population the offspring. An ambiguous
parse is inconclusive and therefore failed, never silently approved. The first
variant that fails stops the check, so a failing template costs one model call.

The fixture runner checks the anchors offline. For each passing fixture it
renders the first declared variant, runs `check_anchors` on the rendered text and
reports the verdict without any model call.

## Generation

`generate_biology_question(validated, seed)` is deterministic and performs no
model, MCP or network call. It enumerates the declared combinations in
declaration order, starts at a seeded position, renders the text, recomputes the
key and every distractor, and skips combinations that raise a named check error.
Rendered choices must be distinct. The key is inserted at a second seeded
position. A template with no usable combination produces no question.

Each generated instance carries the question, the distinct choices, the correct
index, the answer and the declared parameters. It also carries reviewer-only
evidence: the parent genotypes, the gametes, the 2 by 2 Punnett square, the
genotype distribution and the phenotype distribution. Generation does not
re-grade. The approval checks are the evidence that the recipe is correct.

## Failure codes

| Code | Meaning |
| --- | --- |
| `UNSUPPORTED_DOMINANCE` | The dominance model is incomplete or codominant |
| `UNSUPPORTED_INHERITANCE` | The inheritance model is not autosomal |
| `UNSUPPORTED_ALLELE_COUNT` | The allele count is not two |
| `UNSUPPORTED_SEGREGATION` | Segregation is not Mendelian |
| `REAL_ORGANISM_REFERENCE` | A real organism, breed or disease term appears |
| `MALFORMED_GENOTYPE` | A genotype value is not `PP`, `Pp` or `pp` for the gene |
| `MALFORMED_PHENOTYPE` | A phenotype value is not `dominant` or `recessive` |
| `MALFORMED_COUNT` | A count value is not a positive integer within the cap |
| `MALFORMED_ANSWER` | The claimed answer is not an accepted answer form |
| `CLAIMED_ANSWER_MISMATCH` | The claimed answer differs from the exact key |
| `CLAIMED_EXAMPLE_NOT_DECLARED` | A claimed example uses an undeclared value |
| `CONDITION_IMPOSSIBLE` | The given phenotype has probability zero |
| `NON_INTEGER_EXPECTED_COUNT` | The expected count is not a whole number |
| `DEGENERATE_RATIO` | Fewer than two ratio classes are non-zero |
| `NO_OPTIONS` | The template declares no distractors |
| `INAPPLICABLE_DISTRACTOR_RULE` | A distractor rule does not fit the question shape |
| `DISTRACTOR_EQUALS_KEY` | A distractor reproduces the key |
| `DISTRACTORS_NOT_DISTINCT` | Two distractors have the same value |
| `DISTRACTOR_NOT_INTEGER` | A count distractor is not a whole number |
| `DISTRACTOR_OUT_OF_RANGE` | A probability leaves the interval from zero to one or a count is negative |
| `DISTRACTOR_UNDEFINED` | A rule's changed model makes its value undefined |
| `PROPERTY_CHECK_BUDGET_EXCEEDED` | The shared property budget was exhausted |

Schema and reference errors are reported before these checks. An invalid
reference, an unused parameter or an extra field prevents the template from
parsing at all.

## Advisory difficulty and relevance

Difficulty and relevance are advisory and never block approval. The biology
rubric has identifier `biology` and version `bio-mono-v0.1`. It uses the same
headings as the mathematics rubric and the same shared difficulty cascade. Its
dimensions are cross complexity, mapping steps, conceptual demand and answer
discrimination. The rubric is provisional and uncalibrated. The requested
labels are `easy`, `medium` and `hard`.

Relevance uses the shared semantic classifier against the original author
request. A failed or unavailable advisory outcome stays visible in review
evidence. Only technical failures, missing evidence, unsupported cases or human
rejection prevent a reusable artefact.

## Known limitations

- The real-organism guard is a small deterministic word list rather than a complete
  biological taxonomy. It refuses obvious terms such as pea, fruit fly, human,
  mouse and cystic fibrosis. Unusual species names or paraphrases can pass.
- The blind parse-back reads every declared value at least once but not every
  combination, so text that depends on a particular pair of values can still
  escape it. The literal-word rules are
  deliberately strict, so accurate wording such as "a heterozygous parent" or
  "there are no lethal genotypes" is rejected, and the model must use the
  placeholders instead.
- Sentence options are not supported yet. The `bio-mono/0.1` question and answer
  kinds are closed, so a future `statement` quantity with sentence choices can be
  added as a new schema version without changing existing templates.
- Genotype tokens must be in canonical order with the dominant allele first. A
  token such as `pP` is malformed rather than silently normalised.
- Ratios must label every class. An unlabelled answer such as `3:1` is rejected
  because the labels are the answer's meaning.
- Only one autosomal gene is modelled. Multi-gene crosses, linkage, pedigrees and
  parent inference are outside the domain.
- The reported coverage is evidence over checked inputs. A sampled large domain
  is not a proof over every possible variant.
