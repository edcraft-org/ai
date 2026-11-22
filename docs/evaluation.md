# Evaluation

Run from the repository root. Keep credentials in `.env` and generated records in
ignored `.artifacts/`. Preserve exact source revisions, settings, prompt/rubric
versions, requests and failures. A passing smoke verifies compatibility for its
examples; it does not establish accuracy, educational quality or learner difficulty.

## Checks before a PR

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest

RUN_OPENAI_LIVE_TESTS=1 uv run --env-file .env pytest -m openai_live -q
RUN_RELEVANCE_LIVE_TESTS=1 uv run --env-file .env pytest -m relevance_live -q
```

The OpenAI test authors, saves, replays, edits, rechecks and expands a template.
The relevance test exercises the configured hosted decision service. Both require
credentials; neither is an accuracy benchmark. Same-repository PRs also run an
OpenAI template evaluation in CI and upload its JSONL result. Ollama's opt-in
workflow test uses `RUN_OLLAMA_LIVE_TESTS=1` and requires a running local server.

## Authoring and reuse

```bash
uv run python scripts/evaluate_authoring_loop.py --env-file .env \
  --provider openai --model gpt-5-mini --jobs 5 \
  --output .artifacts/authoring-natural.jsonl

uv run python scripts/evaluate_authoring_loop.py --env-file .env \
  --provider openai --model gpt-5-mini --correction-drill \
  --output .artifacts/authoring-correction.jsonl
```

The natural prompts cover addition, conditionals, loop accumulation, list summation
and a helper inside a loop. The correction drill deliberately supplies a wrong
answer first; report it separately. Additional jobs cycle through the fixed cases.
Use a common model/request/schema/checking budget for a controlled comparison.

The runner records each completed `authoring_result`, flushes JSONL after each job,
and writes manifest and summary files. It saves full catalogue snapshots, reusable
artifacts and deterministic previews at seeds 0, 1 and 42. Reopening those artifacts
and replaying previews must require no model or MCP calls. Keep unsuccessful jobs
in the denominator; unfinished requested jobs remain unresolved.

Report first-attempt and overall usable yield, correction outcomes, canonical
answer/distractor failures, schema/tool failures and request drift. Report related
questions sharing a template as clustered observations, not independent evidence.
State finite-domain/distinct-output limits for reuse comparisons.

Author generation/revision usage is separate from judge usage inside check
evidence. Retain every application call and attempt; SDK HTTP retries are not
additional application call records. Use zero SDK retries for controlled runs.
Unknown token totals are null, not zero; reported partial totals remain useful.
Separate production calls from offline evaluation calls and latency.

The current revision policy is `full-candidate-v1`: each correction returns the
complete proposal and rechecks it under the frozen check plan. Current correctness
checks use bounded Hypothesis samples, not exhaustive domain enumeration. Earlier
native-tool/acknowledgement, patch-only or exhaustive-checking experiments describe
their recorded revisions. Preserve those records rather than pooling them with the
current workflow. Structured output defaults to `json_object` with local schema
validation; `json_schema` remains an explicit opt-in for endpoints that support
strict structured outputs.

### Mathematics authoring baseline

```bash
SOCLAAS_MAX_RETRIES=0 uv run python scripts/evaluate_authoring_loop.py \
  --env-file .env --domain math --provider soclaas --model x-test-2 \
  --set all --jobs 12 --output .artifacts/math-authoring.jsonl
```

Set the provider's SDK retry count to zero for a controlled run, for example
`SOCLAAS_MAX_RETRIES=0` or `OPENAI_MAX_RETRIES=0`. The manifest records the
observed provider settings, so check the retry count there as well.

The fixed mathematics set has eight natural prompts and four unsupported prompts.
Natural prompts cover a linear equation, a monic quadratic to factorise, two
binomials to expand, a cubic derivative, a 2 by 2 determinant, a rational
expression to simplify, an arithmetic expression and a short prose word problem.
Unsupported prompts ask for a proof, 3 by 3 eigenvalues, a limit and a probability
word problem. Unsupported requests may be reshaped or may fail. Use
`--set natural`, `--set unsupported` or `--set all`. `--jobs N` cycles through the
selected set.

Each JSONL record keeps the final status, attempts, failed check codes for every
attempt, the checked, needs_review, failed and unresolved flags, requested and
estimated difficulty with its decision path, relevance score, threshold and
decision, checked examples, declared domain size, author and judge tokens and wall
time. Unknown token counts are null. Checked jobs also save the reusable artifact
and deterministic previews at seeds 0, 1 and 42. The runner replays each preview
twice from the saved artifact without model or MCP calls and asserts that the
results match.

The summary reports counts by outcome and set, first-attempt and overall checked
yield with every requested job in the denominator, revision counts, the failure
taxonomy by check code, relevance flags for the unsupported set, a requested
against estimated difficulty table, median and maximum latency and author, judge
and combined token totals. The manifest keeps the exact validator revision,
provider, resolved model, provider settings, prompt versions and rubric versions.

These results describe one model on a fixed prompt set. They are not a general
accuracy estimate. Difficulty agreement is measured against the provisional
`math-ir-v0.1` rubric and remains advisory.

### Mathematics correction drill

```bash
SOCLAAS_MAX_RETRIES=0 uv run python scripts/evaluate_authoring_loop.py \
  --env-file .env --domain math --provider soclaas --model x-test-2 \
  --correction-drill --output .artifacts/math-correction.jsonl
```

The mathematics drill runs a small fixed set of cases: a linear equation, a
monic quadratic to factorise and a two by two determinant. The first proposal is
made deliberately wrong by adding one to the first answer recipe value. The
workflow must detect the wrong answer and the revision must correct it. Each job
records whether the error was detected and corrected, the attempts used and the
failure causes for every attempt. The summary reports the drill separately with
its own detected and corrected rates, attempts histogram and cause counts.

### Mathematics failure causes

Maths item spec and options findings are classified separately from their check
code. The runner reads the structured `checks`, `options` and `ir_status` in the
tool evidence first, then falls back to the finding message prefixes. The causes
are:

- `answer_incorrect`: the engine graded the key as incorrect.
- `answer_form`: the answer form check rejected the key shape.
- `distractor_form`: the answer form check rejected a distractor shape.
- `distractor_collision`: a distractor answers the problem correctly or equals
  another option.
- `engine_unknown_or_unsupported`: the engine refused or could not decide.
- `schema`: an IR recipe did not compile or the proposal failed schema
  validation.
- `fidelity`: the text fidelity check failed or was inconclusive.
- `budget_or_timeout`: the validation timeout or execution budget was exceeded.
- `other`: a failure outside these categories.

Each mathematics JSONL record keeps `failure_causes_by_attempt`. The summary
keeps a `failure_causes` counter next to the existing failure taxonomy. Code
domain records and summaries are unchanged.

## Mathematics correctness

```bash
uv run python scripts/evaluate_math_correctness.py > .artifacts/math-correctness.json
```

The script runs fixed concrete examples across the public worker boundary and one
sampled qualification campaign, then prints a JSON record to stdout. There is no
measurement flag, and the command succeeds even when an example's observed outcome
differs from its expectation; inspect `matched_examples` and each example's
`matches` field instead. The examples are regression fixtures, not an accuracy
benchmark. `qualification` reports seeded property-based observations over sampled
parameter assignments, not an exhaustive Cartesian enumeration; a passing campaign
supports only the observed samples. Keep request/result records for regression
comparison, and separate correctness evidence from relevance or difficulty claims.

## Mathematics fixtures

```bash
uv run python scripts/evaluate_math_fixtures.py --output .artifacts/math-fixtures.jsonl
```

The runner loads every file in `tests/fixtures/math_eval/`. Each file is a
complete math template candidate with a header that declares its category and
expected outcome. The categories are:

- `correct`: a valid template that must pass.
- `incorrect`: a template with a specific defect that must reject.
- `equivalent`: a mathematically equal answer in another form that must pass,
  except one form that the answer form check rejects for expand or factor.
- `unsupported`: a goal or answer kind with no engine representation that must
  reject.

The runner applies the production sampling settings with seed 0. It runs the item
spec check, the option checks, the prose anchor and equivalence checks, and the
answer form check for factor and expand goals. For every passing fixture it
expands the template twice at seeds 0, 1 and 42. The JSONL record states whether
both expansions are identical and whether any model, MCP or network call was
attempted. Per fixture records go to `--output` and the summary goes to
`<output>.summary.json`. The command exits nonzero when any fixture differs from
its expectation.

These fixtures check the checker. They say nothing about model quality, generated
question quality, learner difficulty or parser recall. A passing correct fixture
means the checks accept a valid item. A rejected unsupported fixture means the
checks refuse a construct the engine cannot represent. The offline fidelity path
uses an identity reconstruction in place of the blind parse back model, so it
exercises anchors and equivalence but not parser accuracy.

## Code fixtures

```bash
uv run pytest -q tests/test_code_edge_fixtures.py
```

The runner loads every file in `tests/fixtures/code_eval/`. Each file is a
complete code template candidate with a header that declares its identifier,
`edge` category, expected pass or reject outcome, stable expected code where one
exists, note, required features and required distractor count. The runner drives
the production structure, feature, answer and distractor tools through an
in-memory MCP server and the local Python worker. It uses no model, network or
external service, and it asserts that every rejection is a failed check with a
finding rather than a skipped check or an unexpected error.

The fixtures cover every answer target and every parameter kind. The edge values
include 0, 1, negative numbers, -100, 100, an empty string, an empty list, a
single-element list and an all-equal list. They also cover loops that never run,
run once or run at their declared maximum, branches that are never taken, always
taken or both evaluated, recursion that reaches only its base case, an answer
recipe that is wrong only at one boundary value, collisions between distractors
at one value, a distractor with the wrong type, an execution failure that must
not be skipped, the trace-event limit for the largest declared input, and
unsupported syntax.

String parameter values render with quotes, so `echo({text})` becomes
`echo('hello')` rather than the ambiguous `echo(hello)`. These fixtures check the
checker only. They do not estimate authoring yield or model quality.

## Difficulty and relevance

The production [v0.2 rubric](difficulty-rubric.md) and offline
[v0.3 rubric](difficulty-rubric-v0.3.md) have different assessment conditions.
The reference set contains 30 concrete questions: 15 easy, 9 medium and 6 hard.
Keep requested levels and generator identity hidden from independent raters/judges.
Freeze human ratings and uncertainty before revealing model judgments. See the
[reference README](../reference_sets/python_tracing/README.md) for provenance.

The earlier cascade experiment used concrete questions, v0.3, `x-test-3` decisions
and `x-test-1` reasoning. The current authoring cascade assesses templates using
production v0.2 and the same configured model for both stages. Its 0.70 token gate
and the reasoning judge's 0.80 self-confidence gate are provisional. The prior
experiment is not accuracy evidence for this new combination. Freeze and evaluate
the deployed model, rubric, prompt and thresholds together before making new claims.
Do not change rubric semantics during a structural refactor.

For a structured difficulty fallback on SoCLaaS `x-test-2`, EdCraft sends low reasoning effort. Other models use the configured effort.

Relevance uses the same configured judge model with reasoning disabled. The default
cutoff (0.9223792980579683) was fitted on 92 development pairs for `x-test-3`.
Decision scores are normalized yes/no token mass, not calibrated probabilities.
A different model requires checking/recalibrating its cutoff. Technical correctness,
requirement compliance, relevance and difficulty remain independent assessments.

```bash
uv run python scripts/evaluate_code_relevance.py --env-file .env \
  --output .artifacts/relevance-v6.jsonl
```

Protocol `code-relevance-evaluation-v6-configured-decision` reviews 12 reserved
Python questions and seven controls. It collects independent `technical`,
`requirements` and `relevance` reports, with no reasoning/difficulty calls or reused
judgments. It freezes inputs/settings, reserves its output files exclusively,
flushes results and preserves errors. A conflict must not overwrite prior evidence.
The command exits 2 for incomplete measurements, protocol failures or unexpected
mandatory-check results. Expected wrong-answer or missing-requirement controls do
not make a run fail. The reserved set has no human relevance labels, so completed
measurements alone do not establish relevance accuracy.

Inspect agreement/confusion, false acceptance/rejection, unresolved outcomes and
representative disagreements on labelled data. Embedding similarity and older local
Qwen results are historical baselines; do not compare different prompt/cutoff or
serving configurations as if they were identical. Treat relevance and plausibility
judgments as advisory and state sample size, dataset reuse and uncertainty.

[Historical results](evaluation-history.md) retain the older baseline and GLM/Qwen
comparison. Store new experimental protocol versions with their run manifests and
raw data. Routine refactor descriptions and test counts belong in PRs.
