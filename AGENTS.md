# Engineering Guidelines

These instructions apply to the entire repository.

## LLM authoring with independent domain checks

- For new requests in chemistry, physics, mathematics and computing,
  the LLM authors a reusable question from the user's requirements. Choose
  domain operations that can express the task. Selecting a prewritten question
  family or looking up its reviewed answer does not satisfy an authoring request.
- The application owns the required checks. Derive the expected answer from
  the facts, operations and assumptions shown to the student. Keep the model's
  proposed answer, its tests and relevance or difficulty judgements separate
  from this independent evidence.
- For Physics and Chemistry, the model writes the student-facing wording.
  Keep it separate from the law steps or chemical calculation.
  Check the calculation deterministically. Show the givens, assumptions, target
  and solution to the teacher so they can confirm the wording before approval.
- Use property-based testing and explicit boundary cases for variable inputs.
  For a request for n distractors, ask the author for n + 3 recipes and select
  a compatible set with answer-type comparators. Describe the tested range.
- Apply the same checks to uploaded material. Keep reviewed lecture excerpts
  and the optional exam style reference identifiable throughout the job.
  Stop and name the missing independent check when a request cannot be verified.
- Preserve seeded replay of previously saved and approved questions. Legacy
  families may support replay and evaluation of historical results.
- Biology is deferred until qualitative answers can be checked independently.
  Retain existing Biology job records as read-only history.
- Across the active domains, call a single calculation or trace observation an
  **operation**. The **execution engine** uses operations to derive a **reference
  answer**. The **correctness check** compares the proposed answer and
  distractors with that reference. In Physics, a law implements an operation.

## Working approach

- Understand the existing behavior and relevant tests before editing code.
- Make the smallest coherent change that fully addresses the requested issue.
- Keep changes within scope; do not perform unrelated refactoring or formatting.
- Preserve existing public interfaces and behavior unless the task explicitly
  requires a change.
- State important assumptions when requirements are ambiguous.

## Design and implementation

- Prefer simple, readable solutions over unnecessary abstractions.
- Keep modules and functions focused on one responsibility.
- Reuse established project patterns before introducing new ones.
- Add dependencies only when their value clearly outweighs their maintenance and
  security cost.
- Validate inputs at system boundaries and return clear, actionable errors.
- Never commit secrets, credentials, generated caches, virtual environments, or
  local configuration.
- Treat AI-generated code and external input as untrusted. Use isolation,
  timeouts, resource limits, and explicit allowlists where appropriate.

## Testing and verification

- Add or update tests for every behavior change and bug fix.
- Run the most focused relevant tests first, followed by the broader suite when
  practical.
- Run configured linting, formatting, and type checks before completion.
- Do not weaken, delete, or skip tests merely to make a change pass.
- Verify failure paths and edge cases, not only the successful path.

## Repository hygiene

- Keep commits focused and use messages that explain the purpose of the change.
- Do not rewrite or discard another contributor's work without explicit
  authorization.
- Update documentation when setup, behavior, interfaces, or limitations change.
- Report what changed, what was verified, and any remaining limitations.
