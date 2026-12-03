# Checked authoring for H2 Computing

Describe the learner's task, the Python code they should trace, and the answer
they should give. The authoring model supplies a reusable template with a
bounded Python program, its entry function, parameter domains, a question,
and recipes for the proposed answer and distractors. Teachers can inspect a
seeded preview before approving the template.

An **operation** reads a requested observation from the Python trace. It can
read the return value or count loop iterations, loop executions, branch
executions, or function calls. The **execution engine** checks that the source
uses the supported Python subset, runs the learner-visible program with the
current inputs in the isolated tracer, and applies the selected operation. It
returns the **reference answer** together with the trace summary.

The **correctness check** compares the model's proposed answer with the
reference answer and checks that the selected distractors are distinct and
wrong. It uses Hypothesis and explicit boundary examples to sample the declared
input domains. The author supplies the requested number of distractor recipes
plus three reserves, and one fixed set must pass the sampled checks. Every
seeded expansion reruns the program and checks its exact inputs before
returning a draft for review.

The task guards recognise explicit requests such as a strided slice, nested
loops, or a specific trace count. General free-text relevance, misconception
quality, and difficulty remain educator judgements. Student-written submissions,
database evaluation, unsupported Python constructs, and open-ended design or
ethics questions require other checkers. The authoring result can report the
missing capability.

## Historical formats

Saved queue and stable merge artifacts retain their original replay semantics.
A circular queue template defines parameter values, the starting array and
metadata, and a shared program. The learner sees the capacity, initial state,
operation rules and exact instructions. The program can enqueue a value, save
a dequeued value for later branching or reinsertion, and select actions based
on the front value. Supported targets include the final front index, the rear
item, the next successful dequeue value, final FIFO contents, the stored array
with its metadata, and combined operation outcomes. The checker distinguishes
a front-index wrap from a wrap of the next insertion index. Queue rules use
zero-based indices and reject a full enqueue or empty dequeue.

A stable merge template defines two runs of parameterised keys with unique
record tags. The learner sees both concrete runs and the rule for equal keys
and exhaustion. The question can ask for the complete tag or key order, a
decision at a tied pair, or the current heads and upcoming writes at a
checkpoint.

Previously saved H2 catalogue artifacts also continue to replay from their
recorded format and family revision.
