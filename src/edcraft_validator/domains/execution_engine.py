"""Operation and execution engine contracts for independently checked questions."""

from collections.abc import Callable
from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True, kw_only=True)
class Operation[Kind, Executor: Callable[..., object]]:
    """Describe the inputs a plan must supply and the result it can reuse.

    Each domain supplies the arguments its calculation needs. Examples include
    physical quantities, a polynomial with its domain, and a Python trace.
    """

    inputs: tuple[Kind, ...]
    output: Kind
    execute: Executor


@dataclass(frozen=True)
class ComputeResult[Answer, Steps]:
    answer: Answer
    steps: Steps


class ExecutionEngine[Problem, Givens, Answer, Steps](Protocol):
    """Compute a reference answer from the problem and its concrete inputs."""

    def compute(
        self, problem: Problem, givens: Givens
    ) -> ComputeResult[Answer, Steps]: ...
