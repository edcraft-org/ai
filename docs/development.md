# Development

The application sequences authoring and checking. Domains own proposal schemas,
prompts, candidate construction and deterministic expansion. Provider adapters own
model communication. MCP adapters expose checking services and translate tool
metadata. CLI/server/worker boundaries construct dependencies and settings.

For each initial author response or revision, the workflow allows one extra
model call when the provider reports a structured schema validation error or
a retryable transport failure. A schema correction includes field paths and
constraint messages alongside the original request and response contract.
Both calls appear in the usage record. A second failure ends that author call.
Once the response parses, the usual independent checks still determine whether
the application can save a reusable question.

A domain that proves a parsed proposal has only one possible input combination
can raise `FixedInputsError` while building the candidate. The shared workflow
records the finding and, if the job has a correction available, asks once for
a replacement that varies an input the teacher left open. The replacement goes
through candidate construction and all required checks. A repeated fixed-input
finding stops the job with its explanation. The Biology inheritance checker
uses this path when every declared parameter has a single value.

## Code ownership

| Responsibility | Location |
| --- | --- |
| Shared evidence data, without transport imports | `validation/check_contracts.py` |
| Domain behavior interface | `domains/domain_contract.py` |
| Application-facing tool interface | `application/ports.py` |
| Authoring orchestration and attempt records | `application/template_workflow.py`, `authoring_contracts.py` |
| Code authoring evaluation and report aggregation | `application/code_evaluation.py` |
| Deterministic math correctness and sampled qualification | `domains/math/math_correctness.py`, `domains/math/math_correctness_sampling.py`, `domains/math/engine/` |
| Typed public summaries and worker adapter | `application/authoring_api.py` |
| Code proposal, binding and finalization | `domains/code/code_domain.py`, schemas and candidate builder |
| Chemistry balancing domain, checks and coverage | `domains/chemistry/`, `docs/chemistry-domain.md` |
| Blinded difficulty payloads and rubric records | `domains/code/difficulty.py`, `domains/math/difficulty.py` |
| Shared difficulty routing, verdict policy and evidence | `application/template_difficulty.py`, `application/difficulty_rubrics.py` |
| Shared relevance and code-domain question review | `application/relevance.py`, `domains/code/code_relevance.py`, `domains/code/relevance.py` |
| Model adapters and measured judge execution | `llm/` |
| Check catalogue decoding and dispatch transport | `mcp/catalogue.py`, `mcp/client.py` |
| Default dependency construction | `bootstrap.py`, `mcp/server.py`, `cli.py` |

Every domain's checked summary extends `PropertyCheckSummary`, so evidence reads
the same across domains.

The deterministic mathematics engine is available to Python callers and through
the math domain's authoring tools. The separate quality tools were removed, so
they no longer appear in the catalogue. The engine does not rewire authored
recipes, relevance or difficulty routing. Historical math validation records
keep their existing versions and behaviour.

Package initializers must not construct servers. Shared evidence can be imported
without FastMCP or application services. `mcp/evidence.py` retains compatibility
exports. Application construction and deterministic expansion do not connect tools;
authoring obtains a connection when needed. Inject a tool client for tests.

The authoring coordinator prepares a frozen plan, executes attempts, and either
revises or finalizes. The model's selection is frozen, and the application adds
any check that `DomainModule.required_checks(candidate)` names and the model
left out, so required checks need no model-supplied arguments. The application
also enforces the requested distractor count through
`DomainModule.distractor_count`, and passes the advisory check names from the
catalogue into `finalize_checked_template`. Domains keep no advisory name lists. Check definitions are decoded once before dispatch; the
attempt loop reads only decoded metadata and does not interpret FastMCP tags.
`policy:advisory` marks assessments whose failed or error evidence is saved for
review but never requests revision or blocks technical success. Keep schema
validation, application argument ownership, exact artifact binding and
correctness prerequisites intact.
Prefer named stages and guard clauses within a module to extra layers/classes.

## Judge settings and policy

`JudgeSettings` is an immutable validated snapshot. The server loads it once and
passes it to difficulty and relevance. Library callers can supply it explicitly.
Environment variables are read by boundary constructors, not by routing policy.
The shared provider/model are independent of the selected authoring provider.

| Final assessment | Workflow |
| --- | --- |
| Forced decision confidence >=0.70, level matches | Pass; no reasoning call. |
| Forced decision accepted, level differs | Honest failed advisory evidence; no revision gate. |
| Decision below 0.70 or invalid | One reasoning call using the same model. |
| Reasoning level matches | Pass. |
| Reasoning mismatch (any confidence) | Advisory mismatch; no revision gate. |
| Reasoning cannot assess | Failed advisory evidence; no revision gate. |
| Reasoning error or exhausted deadline | Error advisory evidence; artifact may still be saved. |
| Relevance decision is relevant | Pass. |
| Relevance decision is irrelevant | Failed advisory evidence; no revision gate. |
| Relevance model, deadline or configuration failure | Unavailable advisory evidence; no author revision. |

Token confidence and self-reported confidence are different, uncalibrated measures.
`details.difficulty_outcome` is the typed final policy result and carries
`advisory`, requested and estimated difficulty, confidence and reason. The explicit
key avoids interpreting other domains' `outcome` fields as difficulty. Relevance
adds `details.relevance_outcome` with score, threshold, decision and unavailable
status. Flat fields remain for compatibility. `screen` and `judge` retain detailed
stage reports; aggregate usage includes both calls. Both paths bind the same exact
template/rubric identity. Raw failed or error statuses stay honest and are mapped to
failed/incomplete saved advisory evidence rather than fabricated passes.

The decision gets at most 35 seconds within the existing 310-second judge budget;
reasoning receives only the remaining time. MCP allows 330 seconds per tool call.
A deadline stops waiting, not a synchronous inference thread. A fallback uses a
fresh transport; cleanup happens in the executing worker even after a timeout.
SDK retries are separate from application calls; use zero SDK retries for controlled
runs. Provider-owned HTTP clients close after completion; injected clients remain
owned by their caller.

`ModelProvider` supplies structured generation. `DecisionModelProvider` declares
the optional `decide(messages, labels)` capability. Decision adapters return label
probabilities; never substitute self-reported confidence for missing logprobs.
Relevance providers supply `score(request_text, question_text)` and may expose
`last_usage`, `generation_settings`, `served_model` and `close`. Accounting applies
to every injected provider; missing token metadata remains unknown.

The code domain uses the shared relevance capability, so `assess_template_relevance`
judges its templates with the same classifier, threshold and policy as every other
domain. The code domain's relevance evidence is recorded under
`assess_template_relevance`. The former `code_assess_template_relevance` tool and its
`domain:code` tags were removed so both domains use the shared capability.

The shared difficulty capability works the same way. Each domain registers one
rubric record in `register_tools` and binds its rubric identifier, blinded payload, distractor
count, requested level and checked subject hash to `assess_template_difficulty`.
The tool is registered once, uses the same decision-then-reasoning cascade and
returns the same advisory evidence shape. The maths rubric (`math` identifier,
document version `math-ir-v0.1`) is provisional and uncalibrated. The former domain-specific difficulty tools and the
maths heuristic were removed. Template
identity belongs to `candidate_builder.py`, independently of either
judge. The domain binds the original author prompt, the checked template hash and the
rendered learner text, including the checked distractor subset. The classifier receives
the actual code, question pattern, answer target and finite parameters in readable
text, excluding topic labels, requested difficulty, answer and distractor recipes, and
misconception explanations. Difficulty and relevance do not consume each other's
results. Their saved evidence binds the exact reusable template hash, and relevance
also retains the request/text input hash, score, threshold and model usage.
Stale or malformed advisory evidence is marked unavailable instead of being accepted
as a judgment or blocking technical saving. Only selected checks run; the authoring
prompt requests both assessments. The standalone shared relevance report remains
advisory for research callers. Public summaries expose the advisory difficulty and
relevance outcomes plus unavailable warnings without raw provider exceptions.

There is no standalone validation workflow. Re-author changes through the existing
checking/revision loop; deterministic generation expands only checked artifacts.
Individual MCP checks and the evaluation command remain available for research.

The local Qwen reranker remains an explicit historical adapter. To reproduce local
runs, install `uv sync --locked --extra relevance` and download
`Qwen/Qwen3-Reranker-0.6B`; set `EDCRAFT_RELEVANCE_MODEL_PATH` if needed. It is not
the default server provider. The standalone concrete-MCQ judge remains available
for research evaluation; template authoring owns generation and revision.

## HTTP and worker boundary

`AuthoringJobCommand` contains a job ID, domain, author selection and JSON request
payload. The worker validates that payload against the domain's request schema.
`run_authoring_job_sync` is suitable for a job worker; async HTTP handlers use
`await run_authoring_job(...)` to keep the synchronous MCP runner off their event
loop. Do not call `TemplateApplication.author_template` directly in an async route.

The internal `AuthoringJobRecord.report` retains full attempt evidence for storage.
HTTP adapters return its `response`, which contains an `AuthoringSummary` with
stable outcomes, check codes and safe error messages. Raw exception strings in the
internal diagnostic report must not be rendered as public error text.

Job lifecycle (`queued/running/completed/failed`), checking outcome
(`checked/needs_review/error`) and human approval are independent. A completed job
may need review; checking never implies approval. The current summary is explicitly
`unreviewed`. Approval persistence and artifact-bound authorization remain M4 work.

`on_progress` receives immutable events from actual generation/checking/correction/
finalization stages. It runs on the worker thread; adapters must dispatch events
safely to their own queue/event loop. Observer failures are logged without changing
the authoring verdict. The existing HTTP backend still needs a handler, persistence
adapter and generated frontend client for these contracts; no endpoint is wired yet.

`AuthoringProgress` carries the `phase`, `attempt`, `max_attempts`, `checks_total`,
`checks_done`, `current_check` and `phase_started_at` fields. The phase is one of
generating, checking, assessing, correcting or finalizing, where assessing covers
the advisory difficulty and relevance checks that run after validation.
`checks_total` and `checks_done` count the checks in the current checking or
assessing phase, and `current_check` names the check that is running. They stay
empty in other phases. `max_attempts` includes the initial proposal, and
`phase_started_at` records when the current phase began so adapters can show
elapsed time.

## Extending and verifying

Add domain behavior through `DomainModule` and register its factory. Implement
`DomainModule.register_tools` to register the domain's checking tools with
`domain:<name>` tags. No edit to `mcp/server.py` is needed, and a test checks that
every registered domain registers at least one tool. Add model
communication through the provider registry. Avoid new branches for domain names
inside shared orchestration. Keep deterministic reuse independent of model/tool
services. Python features are explicitly limited. Preserve worker isolation,
resource budgets, schema checks and rejection of unsupported code.

Shared checks that several domains can reuse are registered once with a
`capability:<name>` tag. A domain opts in by declaring `capabilities` on its
`DomainModule`, and `resolve_domain_tools` offers both its domain tools and those
capability tools. A registry coverage test checks that every selectable domain has
discoverable tools. Evaluation orchestration belongs to the application layer.

### Adding a domain: checklist

A new domain follows the same standards as the code and maths domains. It is done
when `tests/test_domain_conformance.py` passes for it. The biology domain is a
worked example of a small exact-recipe domain with its own documentation in
`docs/biology-domain.md` and frozen fixtures in `tests/fixtures/biology_eval/`.

1. **Contract.** Implement every `DomainModule` method in `domains/domain_contract.py`
   and register the factory with `register_domain`. Reuse `TemplateRequest`,
   `build_template_id` and `seeded_index` from `domains/domain_support.py`.
2. **Tools.** Implement `register_tools` to add the domain's blocking checks, tagged
   `domain:<name>`, and to register its difficulty rubric. Do not register either
   at import. Name the checks `<domain>_verify_<thing>` for blocking checks and
   `<domain>_assess_<thing>` for advisory ones.
3. **Required checks.** Return from `required_checks(candidate)` the checks that must
   pass for this candidate. The application adds any the model leaves out.
4. **Property checking.** Check the template over its parameter domain with
   `validation/property_checks.py` (Hypothesis, seeded, boundary examples first,
   limited by examples, calls and time). Copy its `details()` into the evidence.
5. **Summary.** Make the checked summary extend `PropertyCheckSummary` from
   `validation/property_summary.py`, adding only domain-specific fields.
6. **Shared advisory checks.** Declare the `difficulty` and `template-relevance`
   capabilities. Register a `DifficultyRubric` and return bindings for
   `assess_template_difficulty` and `assess_template_relevance` from `tool_bindings`.
7. **Distractors.** Return the number of distractors from `distractor_count`. The
   application rejects a candidate with fewer than the requested number.
8. **Generation.** Expand an approved template from a seed by evaluating its recipes
   and rejecting unusable option combinations. Do not call a model or MCP tool.
9. **Verify.** Run `tests/test_domain_conformance.py`, which is parametrised over
   every registered domain, then the full suite.

OpenAI-compatible endpoints reuse the `openai` adapter with `OPENAI_BASE_URL` and
`OPENAI_MODEL`. `OPENAI_RESPONSE_FORMAT`, `OPENAI_GENERATION_MAX_TOKENS`
and `OPENAI_REASONING_EFFORT` configure existing transport
options without adding another provider. These settings do not guarantee support
for decision logprobs or reasoning controls on that endpoint.

OpenAI validates a `json_schema` response format before inference and rejects any
schema that strict structured outputs cannot express: every object needs
`additionalProperties: false` and must list every property in `required`, and
free-form mappings are not expressible at all. Both adapters therefore default to
JSON mode (`json_object`): the response schema travels in the prompt and the
application validates the result locally. Set `OPENAI_RESPONSE_FORMAT` or
`SOCLAAS_RESPONSE_FORMAT` to `json_schema` only for endpoints that support strict
structured outputs; an incompatible schema is then the endpoint's error.

SocLaas defaults to a 32,768-token output budget. The shipped configuration also
sets low generation reasoning; `SOCLAAS_GENERATION_MAX_TOKENS`,
`SOCLAAS_REASONING_EFFORT` and `SOCLAAS_TIMEOUT_SECONDS` override both settings.
The gateway caps `max_tokens` at the selected model's `max_model_len`. Set a
reasoning effort only for models that advertise one; models without reasoning
support reject the parameter.

Use shared fixture modules rather than importing fixtures from test modules.
Regression tests cover fresh-process imports, interchangeable provider accounting,
settings snapshots, deadlines, correction, evidence identity, worker threading and
public error projection. Focused mypy checks cover application/worker contracts and
settings. Run lint, formatting, type checks and appropriate tests before completion.

The production rubric is [v0.2](difficulty-rubric.md); the offline
[v0.3](difficulty-rubric-v0.3.md) reference remains separate. The rubric Markdown is
runtime data bundled by `pyproject.toml`; retain it and its schema/header checks.
See [evaluation](evaluation.md) before interpreting a policy change as an accuracy
improvement.
