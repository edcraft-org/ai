# EdCraft AI Question Templates

EdCraft authors reusable multiple-choice templates for Computing, Mathematics,
Physics, Biology, and Chemistry. It checks variants through each subject's
validation tools, then expands saved templates locally using seeds.
Checks are sampled evidence, not a correctness proof. Generated questions require
human review. Model assessments provide evidence; they do not imply human approval.

## Setup

Python 3.12 or newer is required.

```bash
uv sync --locked
cp .env.example .env
```

Configure authoring credentials for OpenAI, SocLaas or Ollama in `.env`. Select the
authoring provider with `--provider`; `--model` overrides its configured default.
SocLaas uses `SOCLAAS_API_KEY` and `SOCLAAS_BASE_URL`; its structured output defaults
to JSON mode with local schema validation. Ollama must be running locally; thinking defaults to off.
See [.env.example](.env.example) for transport settings and output budgets.

For your own OpenAI-compatible endpoint, select `--provider openai` and configure
`OPENAI_BASE_URL`, `OPENAI_API_KEY` and `OPENAI_MODEL`. Set
`OPENAI_RESPONSE_FORMAT=json_schema` only if it supports strict JSON schema;
responses undergo local schema validation either way. Token budgets and reasoning
effort are optional settings in `.env.example`, subject to endpoint support.

Difficulty decisions, reasoning fallback and relevance share one judge model,
independently of the authoring model:

```env
EDCRAFT_JUDGE_PROVIDER=soclaas
EDCRAFT_JUDGE_MODEL=x-test-3
EDCRAFT_JUDGE_REASONING_EFFORT=medium
EDCRAFT_RELEVANCE_THRESHOLD=0.9223792980579683
```

These replace `EDCRAFT_DIFFICULTY_PROVIDER` and `EDCRAFT_DIFFICULTY_MODEL`.
Forced decisions need token log probabilities and a model that supports disabling
reasoning. The relevance cutoff was fitted for `x-test-3`; check/recalibrate it when
changing models. Inputs go to the configured endpoint. Confidence is uncalibrated.

Worker jobs can supply one alternate model for forced difficulty and relevance
decisions. The worker tries it when the selected model rejects decision settings
or returns unusable first-token evidence. A valid low-confidence difficulty
decision uses the same model's structured rubric. A valid negative relevance
decision stays advisory. If no model produces usable decision evidence, the
affected check is unavailable. Reports record the effective model and the reason
for a provider fallback.

## Author, review and reuse

```bash
uv run python -m edcraft_validator.cli author --domain code --provider openai \
  --prompt 'Create a Python question about adding integers' --difficulty easy \
  --output .artifacts/authoring.json --template-output .artifacts/template.json

uv run python -m edcraft_validator.cli generate --domain code \
  .artifacts/template.json --seed 42 --output .artifacts/question.json
```

Authoring permits an initial proposal plus three complete revisions. The model
selects checks once from the domain catalogue; their names and model-owned
arguments stay fixed across revisions. Application-owned inputs cannot be replaced
by model arguments. Every replacement is rebuilt and checked again. Unsupported
Python, malformed responses and incomplete checks cannot become technical passes.

A technical pass covers the template alone. It means the template's answer and
wrong choices are correct for its own program or mathematics on the checked
inputs. When a request asks for something the domain cannot check, such as a
proof, the model may write a related question that the domain can check, and
that question passes if it is correct. The reviewer judges whether it still
matches the request. The advisory relevance assessment can flag such cases but
does not block approval.

A saved artifact's technical evidence records which checks passed, not a digest
of the template they checked. The library therefore trusts a saved file: if
someone edits a template file and runs `generate` locally, the old evidence is
not re-verified. The backend closes this gap. It stores the SHA-256 of the
artifact bytes when checking finishes, binds approval to that digest, and
rejects a stored artifact whose bytes no longer match before review, approval
or generation.

The selected difficulty check runs after correctness checks pass. It first returns
only a level. A decision at confidence >=0.70 is accepted; otherwise the same model
runs one structured reasoning assessment. Difficulty mismatches are advisory: they
are saved with their actual verdict and never request revision or block a
technically checked template. Reasoning mismatches retain the existing 0.80
self-confidence policy for reporting.

Authoring also selects `code_assess_template_relevance`. It compares the original
author prompt with the correctness-checked template using the same judge model,
with reasoning disabled. Relevance mismatches and assessment errors are advisory.
They are retained as a saved verdict or an unavailable warning for educator review,
without author revision, extra generation, or a top-level job error. Both
assessments run after required correctness checks pass and independently of each
other's verdicts. Score, threshold, provider and input/template identities are saved
with the evidence. The standalone `assess_relevance` tool remains advisory for
research; the concrete-question pilot does not establish accuracy on reusable
templates.

Inspect the report's `status`, `fixed_plan`, `attempts`, `warnings` and `artifact`.
`checked` means required technical checks passed; it does not mean human
approval. `needs_review` and `error` do not produce an ordinary reusable artifact.
Inspect requested and estimated difficulty separately.

The application supports authoring and generation. To change a template, author it
again with the revised request so the result passes the complete checking loop.
The standalone `validate` command has been retired; individual MCP checks remain
independently callable for research and diagnostics.

Save the complete returned artifact. The old exhaustive artifact format is
unsupported. New Computing questions show a Python program. To check a generated
question, Step Tracer runs that program with the displayed inputs. EdCraft compares
the requested result (such as the return value or loop count) with the proposed
answer and displays the execution result. Previously saved queue and stable-merge templates retain their seeded replay.

For mathematics, the maths engine solves the concrete problem and grades the
displayed choices, including any required answer form. Both domains still test the
template during authoring. At preview and generation, a variant that fails its
correctness or distinct-choice check can be retried with another deterministic
draw from the same seed. If no checked variant is produced within the limit,
generation fails. These checks run locally without a model call.

## Task-specific H2 Physics

Requests for outgoing velocities in head-on elastic collisions between moving
unequal-mass carts, signed field and zero-field intervals from potential graphs,
and displacement or acceleration from velocity graphs can use built-in cases
with objective keys and task-specific wrong choices. Selection uses the requested
student action and can recover a matching case from an author decline. The easy
collision control asks for the approach speed. For the hard collision task,
two distractors are enough to test momentum and signed relative velocity
independently. With four distractors, each outgoing velocity also has a foil
that keeps its value while changing the other cart's velocity.

Each checked artifact pins its case content. Review shows every included scenario
and its actual choices. The item evidence records the worked solutions.
Changing an existing family requires preserving its earlier version for replay.

## Integration and development

The general authoring flow's typed worker boundary
and progress events remain described in [development](docs/development.md).

Build the Nomad worker from the same Git revision as the backend's validator
wheel. Use a clean checkout so the build context matches the revision.

```sh
docker build --build-arg EDCRAFT_SOURCE_REVISION="$(git rev-parse HEAD)" \
  -t edcraft-authoring-worker .
```

The worker runs as a non-root user. It gets the authoring command, reviewed
materials and job-scoped model credentials from the authenticated backend
context. It sends progress and a final report to the backend within the job
deadline.

```bash
uv run ruff check .
uv run ruff format --check .
uv run mypy
uv run pytest
```

For day-to-day changes, run the essential validator tests from this directory:

```bash
uv run pytest -q @tests/essential.txt
```

This exercises all five subjects, required and advisory checks, distractor
selection, sampled inputs, revision, uploaded materials and saved-question
replay. Also run the tests for the feature you changed. CI runs the full suite,
including the mathematical answer corpus and the historical reference datasets.

Default tests use scripted providers. Live tests are opt-in; run the OpenAI
workflow smoke before a PR. See [evaluation](docs/evaluation.md) for commands.

- [Mathematics domain](docs/math-domain.md): supported linear-equation templates, exact checks and unsupported cases.
- [Physics domain](docs/physics-domain.md)
- [Biology domain](docs/biology-domain.md)
- [Chemistry domain](docs/chemistry-domain.md)
- [Mathematics correctness engine](docs/math-correctness-engine.md): additive deterministic checking for concrete answers, sampled template qualification and scope limits.
- [Development](docs/development.md): responsibilities, contracts and extension points.
- [Evaluation](docs/evaluation.md): reproducible runs and interpretation limits.
- [Production rubric](docs/difficulty-rubric.md): runtime v0.2 assessment resource.
- [Offline rubric](docs/difficulty-rubric-v0.3.md): distinct v0.3 research reference.
- [Reference set](reference_sets/python_tracing/README.md): dataset provenance.
- [Historical evidence](docs/evaluation-history.md): results for recorded revisions.

GitHub issues and milestones are the planning source of truth. Update these guides
when behavior or setup changes; keep routine change descriptions and test results
in PRs instead of creating a Markdown note for every change.
