# Checked authoring for H2 Computing

Describe the task, the operations students should trace, and the answer they should give. The authoring model supplies a reusable template. The application derives the answer from each sampled instance and checks the model's proposed answer and distractors separately.

The author sees the same Computing tool descriptions for everyday prompts, H2 prompts and uploads. In the same model call it proposes a bounded Python program or a queue or merge trace and selects the relevant checks. EdCraft runs the independent verifier for that representation. Teachers can inspect a seeded preview to see whether a particular event is illustrated.

A circular queue template defines parameter values, the starting array and metadata, and a shared program. The learner sees the capacity, initial state, operation rules and exact instructions. The program can enqueue a value, save a dequeued value for later branching or reinsertion, and select actions based on the front value. Supported targets include the final front index, the rear item, the next successful dequeue value, final FIFO contents, the stored array with its metadata, and combined operation outcomes. The checker distinguishes a front-index wrap from a wrap of the next insertion index. Queue rules use zero-based indices and reject a full enqueue or empty dequeue.

A stable merge template defines two runs of parameterised keys with unique record tags. The learner sees both concrete runs and the rule for equal keys and exhaustion. The model can ask for the complete tag or key order, a decision at a tied pair, or the current heads and upcoming writes at a checkpoint.

The trace checker samples declared input domains with Hypothesis and checks explicit boundaries. Each new Computing proposal supplies the requested number of distractor recipes plus three reserves. A single set must survive the checks. Seeded generation reruns the trace and checks the selected recipes for that input. Teacher review remains part of the workflow.

Other H2 Computing requests use the ordinary bounded Python execution checker when their tasks fit that format. It checks the proposed answer against execution of the learner-visible code. The task guards recognise explicit requests such as a strided slice, nested loops or a specific trace count. General free-text relevance, misconception quality and difficulty remain educator judgements. Student-written submissions, database evaluation, unsupported Python constructs, and open-ended design or ethics questions require other checkers. The authoring result can report the missing capability.

Previously saved H2 catalogue artifacts continue to replay from their recorded format and family revision.
