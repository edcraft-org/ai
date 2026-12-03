# Mathematics operations and correctness checks

The `math` domain authors reusable item families as a closed, typed IR. The
model authors the problem, the answer recipe and the distractor recipes.
For a chain, each **operation** performs one calculation. The **execution
engine** runs the operations on the starting expression and the seed's inputs
to derive a **reference answer**. The **correctness check** compares the proposed
answer and distractors with that result. A separate form check can also require
an answer to be expressed in a particular way, such as a product of factors.

Every template has a finite parameter domain. Validation checks that domain
with the shared Hypothesis property checker: explicit boundary examples run
first, a small domain is enumerated completely, and a larger domain is checked
within a limited budget. The full product is never materialised.

## Trust model

```text
Chained questions
problem + givens → execution engine → reference answer ─┐
answer and distractor recipes → proposed choices ───────┴→ correctness check
answer and distractor recipes → form check (when required)
```

For a standalone goal, the correctness check uses the corresponding mathematical
test directly. For example, it checks a proposed antiderivative by differentiating it.

Each verdict comes from its own check and is saved as its own evidence
(`engine_correctness` from `math_verify_item_spec`, `form` from
`math_verify_answer_form`). Correctness is required for every template. Form is
required when the requested final operation is `factor` or `expand`, including
at the end of a chain. It is optional for other goals. A required verdict must
hold for **every checked parameter combination**. A domain that fits the
budget is checked completely.

Refusals fail closed:

| Oracle | Passing value | Anything else |
| --- | --- | --- |
| engine `CorrectnessResult.outcome` | `correct` | `incorrect`, `unknown`, `unsupported`, `timeout`, `error` all reject |
| form `FormResult.status` | `pass` | `fail` and `unsupported` both reject |

So a construct the engine cannot represent (`AdapterGap`) rejects the template
instead of being skipped.

## Template contract (`math-ir/0.1`)

A template declares `topic`, one to twelve `parameters`, and one `body`.

- `parameters`: named values as exact decimal or rational strings, at most 512
  values each. The declared product has no schema limit. Validation checks it
  within a limited budget instead of materialising it.
- `body.symbols`: every variable, with domain facts (`real`/`integer`/`rational`,
  `positive`, `nonzero`).
- `body.givens`: relations and domain facts. Finite data sets are accepted by
  the schema but have no engine representation, so such an item is refused.
- `body.goal`: `kind` plus the expression, symbol(s), point, or matrix it needs.
- `body.answer_recipe`: the answer, as typed expression trees (see below).
- `body.distractors`: one to ten recipes, each `value` (scalar), `items`
  (finite set) or `components` (ordered tuple), plus a `misconception` tag.
- `body.text.template`: learner-facing text using declared parameter placeholders
  and the reserved `{expr}`, `{equation}`, `{equations}` and `{matrix}`.

Expressions are closed data trees, never code. A node sets exactly one of
`num` (exact literal), `sym` (variable), `param` (template parameter) or `op`
with `args`. Supported operators: `add`, `sub`, `mul`, `div`, `pow`, `sqrt`,
`abs`, `exp`, `sin`, `cos`, `tan`, `asin`, `acos`, `atan`, `log`. Trees are
bounded in nodes and depth; literal exponents are bounded to absolute value 12.

## Answer recipes

`AnswerRecipe` mirrors `Distractor`: it is data, and it may reference declared
parameters, so one recipe is correct for every combination.

| `kind` | Payload |
| --- | --- |
| `numeric`, `expression` | exactly one `items` entry |
| `set` | root entries in `items`; the operation chain also accepts an explicit empty list |
| `tuple` | one or more ordered `items` |
| `matrix` | `matrix` |
| `interval` | `interval` (not graded yet; rejects) |
| `boolean` | `boolean` (not graded yet; rejects) |

`display` is never compared. The engine compiles the recipe and decides. Every
item and template body must declare an `answer_recipe`; it is the only answer
representation in the IR.

## Correctness

The adapter maps the IR onto the deterministic engine's closed operations:

| IR goal | Engine operation |
| --- | --- |
| `evaluate`, `simplify`, `expand`, `factor` | same name |
| `derivative` | `differentiate` |
| `operation_chain` | An ordered plan of up to five operations selected from the polynomial operation catalogue |
| `integral` | `antiderivative` |
| `solve` | `solve` (relation givens, `solve_for`, declared domain) |
| `determinant` | `determinant` |

The engine returns one of `correct`, `incorrect`, `unknown`, `unsupported`,
`timeout`, `error`. Only `correct` passes, for answers and for every variant.

Distractors are graded the same way, but the required verdict is inverted: a
distractor must be `incorrect`. An `unknown` or `unsupported` distractor cannot
be proven wrong, so it rejects the template.

### Composing operations

The model supplies a real polynomial in one variable, with exact rational
coefficients for each seed, and chooses one to five operations. Each step names
its input. It can read the original expression or an earlier compatible output.
Each step must contribute to the final answer. The operation catalogue in
`domains/math/ir/operations.py` declares the types, calculation and wording
for each operation.

| Operation | Inputs | Output |
| --- | --- | --- |
| Differentiate, expand, factor or simplify | An expression | An expression |
| Evaluate at a point | An expression and a point in the declared domain | An exact real number |
| Solve for real zeros | An expression | Its complete, finitely representable set of real zeros |

An evaluation point can be a closed expression using the seed's parameters, or
a number computed by another step. For example, a plan can evaluate f at 2,
differentiate f, then evaluate the derivative at the first step's result.
EdCraft rejects a set of roots supplied as a single evaluation point.

For f(x) = x³ − 3x², the derivative is 3x² − 6x. Asking for its real zeros
gives {0, 2}. Asking for its value at 3 gives 9. These are different plans for
the same curve. The execution engine computes the target. The correctness check
compares the model's answer and distractors with it. A final factor or expand
step also requires choices in the requested form. Factorisation uses rational
coefficients. The simplify operation checks equivalence over the declared domain.

The learner sees the curve, question and choices. The teacher preview adds the
actual calculation for that seed. Both use the bounded Maths worker. Existing
single goals also cover tasks with other input types, such as matrices, sample
totals and indefinite integration. Those operations have their own contracts.

## Form

The engine grades mathematical equivalence, so `expand`, `factor` and `simplify`
accept the same answer set. The form registry is what distinguishes them.

| Goal | Required shape |
| --- | --- |
| `expand` | a polynomial in the declared symbols, fully expanded, with no unexpanded power of a sum |
| `factor` | a product of irreducible polynomial factors, already factored, with no reducible factor and no repeated factor carrying a common numeric factor |
| `derivative` | a plain expression with no unevaluated `Derivative` |
| `integral` | a plain expression with no unevaluated `Integral` |
| `solve` | a `set` for one unknown, an ordered `tuple` for a system |
| `determinant` | a finite numeric scalar |
| `evaluate`, `simplify` | a compilable expression answer |

For `expand` and `factor` the rule applies to distractors as well: a factored
answer next to expanded options gives the answer away, so an option with the
wrong shape is rejected even when it is numerically wrong.

The form rule is not advisory and a model cannot repair it: a recipe with the
wrong shape rejects the template.

## Check plan

Technical checks gate approval. `MathDomain.required_checks` decides which
ones a candidate needs, and the application adds any that the model did not
select:

1. `math_verify_item_spec` — always required. Schema, bounded trees,
   goal/answer agreement and the property-based engine check.
2. `math_validate_options` — always required. Every distractor is demonstrably
   wrong, distinct from the key, and pairwise distinct.
3. `math_verify_answer_form` — required for `factor` and `expand` goals,
   including chains ending in either operation. The answer and every distractor
   have the shape the goal demands. The model may select it for other goals.
4. `math_verify_text_fidelity` checks saved or manually supplied prose using
   anchors and blind reconstruction. New authored stems are rendered directly
   from their checked inputs and operation.

The model supplies three reserve recipes in addition to the requested number
of distractors. The application uses an isolated worker to choose one fixed
subset of the required size. It checks that each selected recipe is wrong and
distinct on the selection sample. The isolated property-based checks then
verify the selected recipes and key. A missing pool or an incompatible set
goes back for revision with the sampled failure.

Finalisation packages the evidence these isolated checks returned. It does not
run validation again in the application process.

Advisory checks never gate approval:

5. `assess_template_difficulty` — the shared advisory check uses the
   [Mathematics difficulty rubric](mathematics-difficulty.md) (version `math-h2-v2`).
6. `assess_template_relevance` — the shared semantic relevance classifier.

Advisory `failed` or `unavailable` outcomes stay visible in review evidence and
warnings; only technical failures, missing evidence, unsupported cases, or human
rejection prevent a reusable artifact.

## Singapore H2 Mathematics

New math requests use the math IR. The model authors the operation, its inputs,
the parameter domain, the answer recipe and the distractors. The application
renders the symbolic stem from the operation and data it checks. For example,
an integration-by-parts item displays the authored product. Each sampled
product must have two factors that depend on the integration variable, and
the engine differentiates each answer to check it against the integrand.
For uploaded material, the lecture must contain a recognised cue for the
operation in the checked problem. The optional exam guides question style.
Teacher review covers the intended method, context and level.

The `sample_variance` goal presents the count, sum and sum of squares of one
sample. It can show totals for the original observations or for an affine
coding of them. The application checks whether the totals are consistent,
derives the unbiased variance estimate in the original units using exact
arithmetic and compares every option to that result. Validation records the
independently derived value for the checked parameter combinations.

The H2 author can report a specific missing capability. Current limitations
include custom prose, raw observations for the variance estimator, pooled or
corrected sample totals, and mathematical goals outside the checked IR.
Earlier H2 artifacts replay through their saved family format.

## Validation sampling

The declared parameter domain may be very large. Validation uses the shared
Hypothesis property checker in `validation/property_checks.py`, the same
checker the code domain uses. It receives:

- the declared values of each parameter, in declaration order
- explicit boundary examples, checked first: the all-first and all-last
  combinations, each parameter at its last value with the others at their
  first value, and 0 where 0 is an allowed value

A domain that fits the budget is enumerated completely, so every combination is
checked. A larger domain is checked within the budget and the full product is
never materialised. A broad value list usually exceeds the whole-domain limit,
so checking samples that domain instead of enumerating it. The default budget is
100 examples (`MAX_IR_VARIANTS`), and callers may request fewer.

If a generated combination fails, the template is rejected. The property checker
shrinks that combination and reports it in a `variant <parameters>:` finding.
Explicit boundary examples run before generated samples, and Hypothesis does not
shrink them, so a failing boundary example is reported exactly as declared.
Exhausting the execution-call or wall-clock budget is also a failure
(`PROPERTY_CHECK_BUDGET_EXCEEDED`) and records no partial pass. The summary records
the shared property-check coverage (`checking_mode`, `examples_checked`,
`execution_calls`, the checking budgets, `whole_domain`, `declared_domain_size`
and `seed`). Generation samples the same declared domain independently and checks
the exact parameter assignment before emitting a question.

## Generation

`generate_math_question(validated, seed)` uses the same deterministic parameter
and choice order for previews and generated questions. For each attempted
assignment, the engine must grade the authored key correct and every
distractor incorrect. The form registry also checks simplify, expand and
factor keys and applies the required form to expand and factor distractors.
The generator requires at least one distractor and checks that choices are
distinct by value, plain text and LaTeX.

One isolated worker checks up to 100 parameter assignments in seeded order
under the math worker's 20-second deadline. A failed assignment is skipped.
The generator reports sample exhaustion after rejecting every tried assignment.
A worker timeout or failure is reported as a separate availability error.
It uses local computation with no model, MCP or network calls. Each successful
question carries LaTeX for the equation, choices, answer and prompt segments
for frontend typesetting.

## Unsupported cases

These reject rather than approximate:

- `limit` and `eigenvalues` goals — no engine operation.
- `interval` and `boolean` answers — no engine answer kind.
- Power operations whose exponent is not a literal after binding. A bare
  parameter exponent is bound first and supported, while a symbolic or computed
  exponent is refused.
- Determinant matrices whose entries are not exact numbers after binding.
- Authoring parameters as `sym` nodes instead of `param` nodes.
- Templates whose distractor coincides with the key, or repeats another option,
  for any checked combination in the declared domain.
- Templates that need a model, tool, or Python execution at expansion time.

These rules apply to templates. A request the domain cannot check, such as a
proof, is not rejected. The authoring model may reshape it into a supported item,
which passes if it is correct. In a live run, "Prove that the square root of 2 is
irrational" became an integer equation to solve. It passed the technical checks,
and relevance scored 0.834 against a threshold of about 0.922. Because relevance
is advisory, the reviewer decides whether the reshaped template still serves the
request.

## Known limitations

These are gaps that the current checks do not close. Fixtures marked
`known_limitation` in `tests/fixtures/math_eval` record each one.

- Linked facts in prose are not cross-checked. Anchors check that every numeric
  literal is covered and the parse-back comparison checks the symbols, givens
  and goal, but two statements in the same prompt can contradict each other and
  the template still passes.
- The polynomial operation chain supports finite root sets, including the
  empty set. An identically zero polynomial has infinitely many real roots and
  cannot be represented by a finite set of coordinates.
- A dependent linear system has no unique ordered tuple and rejects. A
  parameterised linear system is also unsupported by the engine.
- Only a first antiderivative is supported. An integral goal with an `order`
  above one rejects.
- A power needs a literal exponent after parameter binding. An exponent built
  from an expression, such as `a + 1`, is refused even when `a` is a parameter.
  A bare parameter exponent is bound and supported.
- For a standalone `factor` goal, an answer such as `2*(x + 2)` can collapse
  to a sum before the form check sees it. An operation chain ending in `factor`
  preserves the authored product for checking and display.
- The constant of integration is not fixed, so every constant offset is a valid
  antiderivative of the zero function. Constants therefore cannot serve as
  wrong options for that integrand.

## Retired: the bounded linear-equation authoring mode

The `equation_template` / `question_template` / `answer_expression` /
`distractors` authoring fields, the linear IR module, and the safe arithmetic
evaluator are removed. Proposals carrying those fields are rejected. Legacy
linear artifacts cannot be re-validated, because the evaluator that produced
their keys no longer exists; they must be re-authored as IR templates.

The SymPy primitive oracles, model-facing witnesses and the test-only topic
fixture package are also removed. Correctness is decided only by the engine and
shape only by the form registry; option collision checks use one internal
distinctness helper.
