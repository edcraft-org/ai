"""Typed, closed-vocabulary math IR.

The IR is the source of truth for one math item. It is data, never code: the
model may only emit the fields and operators declared here. The compiler in
``compile.py`` turns an IR into SymPy expressions internally.
"""

from __future__ import annotations

from collections.abc import Iterator
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from edcraft_validator.domains.math.ir.operations import (
    MATH_OPERATIONS,
    MathPlanOperation,
    MathValueKind,
)
from edcraft_validator.text_templates import template_fields

IR_VERSION: Literal["math-ir/0.1"] = "math-ir/0.1"

# Text placeholders the renderer supplies in addition to declared parameters.
RESERVED_TEXT_FIELDS = frozenset(
    {"expr", "equation", "equations", "matrix", "sample_summary", "chain_task"}
)


def _is_rectangular(matrix: list[list[Expr]]) -> bool:
    """Whether ``matrix`` has at least one row/column and every row matches."""
    if not matrix:
        return False
    width = len(matrix[0])
    return width > 0 and all(len(row) == width for row in matrix)


Domain = Literal["real", "integer", "rational"]
RelationKind = Literal["eq", "ne", "lt", "le", "gt", "ge"]
GoalKind = Literal[
    "evaluate",
    "solve",
    "simplify",
    "factor",
    "expand",
    "derivative",
    "integral",
    "limit",
    "determinant",
    "eigenvalues",
    "sample_variance",
    "operation_chain",
]
AnswerKind = Literal[
    "numeric", "expression", "set", "interval", "tuple", "matrix", "boolean"
]
TextMode = Literal["symbolic", "prose"]


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, allow_inf_nan=False)


class Expr(Record):
    """One node of the closed expression tree.

    Exactly one of ``num``, ``sym``, ``param`` or ``op`` is set. ``num`` is an
    exact decimal or rational literal and is never parsed as a float.
    """

    num: str | None = Field(default=None, min_length=1)
    sym: str | None = Field(default=None, pattern=r"^[A-Za-z][A-Za-z0-9_]*$")
    param: str | None = Field(default=None, pattern=r"^[A-Za-z][A-Za-z0-9_]*$")
    op: str | None = Field(default=None, min_length=1)
    args: list[Expr] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_one_node_kind(self) -> Expr:
        kinds = [
            self.num is not None,
            self.sym is not None,
            self.param is not None,
            self.op is not None,
        ]
        if sum(kinds) != 1:
            raise ValueError("an expression node sets exactly one of num/sym/param/op")

        if self.op is None and self.args:
            raise ValueError("only operator nodes may have arguments")

        return self


Expr.model_rebuild()


class SymbolSpec(Record):
    name: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_]*$")
    kind: Literal["unknown", "given"] = "unknown"
    domain: Domain = "real"
    positive: bool = False
    nonzero: bool = False
    integer: bool = False


class Relation(Record):
    kind: RelationKind = "eq"
    lhs: Expr
    rhs: Expr


class Given(Record):
    """A declared fact: a relation, a symbol domain, or a finite data set."""

    id: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_.-]*$")
    kind: Literal["relation", "domain", "dataset"] = "relation"
    relation: Relation | None = None
    symbol: str | None = None
    domain: Domain | None = None
    values: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_payload(self) -> Given:
        if self.kind == "relation" and self.relation is None:
            raise ValueError("relation givens require a relation")
        if self.kind == "domain" and (self.symbol is None or self.domain is None):
            raise ValueError("domain givens require a symbol and domain")
        if self.kind == "dataset" and not self.values:
            raise ValueError("dataset givens require values")

        return self


class SampleSummary(Record):
    """Visible totals of real observations, optionally in coded units."""

    size: Expr
    total: Expr
    squared_total: Expr
    origin: Expr | None = None
    scale: Expr | None = None


class MathPlanStep(Record):
    """One typed operation reading the displayed expression or an earlier step."""

    id: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_.-]*$", max_length=64)
    op: MathPlanOperation
    input: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_.-]*$", max_length=64)
    point: Expr | None = Field(default=None, exclude_if=lambda v: v is None)
    point_input: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z][A-Za-z0-9_.-]*$",
        max_length=64,
        exclude_if=lambda v: v is None,
    )

    @model_validator(mode="after")
    def require_point_payload(self) -> MathPlanStep:
        operation = MATH_OPERATIONS[self.op]
        if operation.point_input_kind is None:
            if self.point is not None or self.point_input is not None:
                raise ValueError("only evaluate_at steps accept point or point_input")
        elif (self.point is None) == (self.point_input is None):
            raise ValueError("evaluate_at requires exactly one of point or point_input")
        elif any(node.sym is not None for node in _expr_nodes(self.point)):
            raise ValueError("an evaluate_at point must be a closed expression")
        return self


class Goal(Record):
    kind: GoalKind
    symbol: str | None = Field(default=None, pattern=r"^[A-Za-z][A-Za-z0-9_]*$")
    symbols: list[str] = Field(default_factory=list)
    expr: Expr | None = None
    point: Expr | None = None
    order: int = Field(default=1, ge=1, le=8)
    domain: Domain = "real"
    matrix: list[list[Expr]] | None = None
    sample_summary: SampleSummary | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    integration_method: Literal["parts"] | None = Field(
        default=None, exclude_if=lambda v: v is None
    )
    steps: list[MathPlanStep] | None = Field(
        default=None, min_length=1, max_length=5, exclude_if=lambda v: v is None
    )
    target: str | None = Field(
        default=None,
        pattern=r"^[A-Za-z][A-Za-z0-9_.-]*$",
        max_length=64,
        exclude_if=lambda v: v is None,
    )

    @model_validator(mode="after")
    def require_payload(self) -> Goal:
        if self.kind == "solve" and not (self.symbol or self.symbols):
            raise ValueError("solve goals require a symbol or symbols")
        if (
            self.kind
            in {
                "evaluate",
                "simplify",
                "factor",
                "expand",
                "derivative",
                "integral",
                "limit",
            }
            and self.expr is None
        ):
            raise ValueError(f"{self.kind} goals require an expression")
        if self.kind == "limit" and self.point is None:
            raise ValueError("limit goals require a point")
        if self.kind in {"determinant", "eigenvalues"} and not self.matrix:
            raise ValueError(f"{self.kind} goals require a matrix")
        if self.matrix is not None and not _is_rectangular(self.matrix):
            raise ValueError("goal matrices must be non-empty and rectangular")
        if self.kind == "solve" and self.symbol is not None and self.symbols:
            raise ValueError("solve goals use either symbol or symbols, not both")
        if (self.kind == "sample_variance") != (self.sample_summary is not None):
            raise ValueError("only sample_variance goals require sample_summary")
        if self.kind == "sample_variance" and (
            self.symbol or self.symbols or self.expr or self.point or self.matrix
        ):
            raise ValueError("sample variance uses only the declared sample summary")
        if self.integration_method is not None and self.kind != "integral":
            raise ValueError("only integral goals use integration_method")
        if self.kind == "operation_chain":
            self._validate_plan()
        elif self.steps is not None or self.target is not None:
            raise ValueError("only operation_chain goals use steps and target")

        return self

    def _validate_plan(self) -> None:
        if self.expr is None or self.symbol is None or self.domain != "real":
            raise ValueError(
                "operation chains require an expression and one real variable"
            )
        if (
            self.symbols
            or self.point is not None
            or self.matrix is not None
            or self.order != 1
        ):
            raise ValueError(
                "operation chains use one expression and specify arguments on each step"
            )
        if self.steps is None or self.target is None:
            raise ValueError("operation chains require steps and a target")
        types: dict[str, MathValueKind] = {"expr": "expression"}
        for step in self.steps:
            operation = MATH_OPERATIONS[step.op]
            if step.id in types:
                raise ValueError(f"duplicate or reserved plan step id {step.id!r}")
            if step.input not in types:
                raise ValueError(
                    f"step {step.id!r} must reference expr or an earlier step"
                )
            if types[step.input] != operation.inputs[0]:
                raise ValueError(
                    f"step {step.id!r} requires an {operation.inputs[0]} input"
                )
            if step.point_input is not None:
                if step.point_input not in types:
                    raise ValueError(
                        f"point for step {step.id!r} must reference an earlier step"
                    )
                if types[step.point_input] != operation.point_input_kind:
                    raise ValueError(
                        f"point for step {step.id!r} must reference a scalar output"
                    )
            types[step.id] = operation.output
        if self.target != self.steps[-1].id:
            raise ValueError("the final plan step must be the target")
        required = {self.target}
        for step in reversed(self.steps):
            if step.id not in required:
                raise ValueError("every plan step must contribute to the target")
            required.add(step.input)
            if step.point_input is not None:
                required.add(step.point_input)

    @property
    def target_step(self) -> MathPlanStep | None:
        return self.steps[-1] if self.steps else None

    @property
    def target_kind(self) -> MathValueKind | None:
        step = self.target_step
        return MATH_OPERATIONS[step.op].output if step is not None else None


class RecipeInterval(Record):
    lower: Expr | None = None
    upper: Expr | None = None
    lower_open: bool = True
    upper_open: bool = True


class AnswerRecipe(Record):
    """A structured answer authored as typed expression trees.

    The model authors recipes the same way it authors distractors: closed
    ``Expr`` nodes, optionally with parameter references. The deterministic
    engine compiles them later; ``display`` is never compared.
    """

    kind: AnswerKind
    items: list[Expr] = Field(default_factory=list)
    interval: RecipeInterval | None = None
    matrix: list[list[Expr]] | None = None
    boolean: bool | None = None
    display: str = ""

    @model_validator(mode="after")
    def require_payload(self) -> AnswerRecipe:
        if self.kind in {"numeric", "expression"}:
            if len(self.items) != 1:
                raise ValueError(f"{self.kind} answer recipes require exactly one item")
        elif self.kind == "set" and "items" not in self.model_fields_set:
            raise ValueError("set answer recipes require an explicit items list")
        elif self.kind == "tuple" and not self.items:
            raise ValueError("tuple answer recipes require at least one item")
        elif self.kind == "interval":
            if self.interval is None:
                raise ValueError("interval answer recipes require an interval value")
        elif self.kind == "matrix":
            if self.matrix is None:
                raise ValueError("matrix answer recipes require a matrix value")
            if not _is_rectangular(self.matrix):
                raise ValueError("matrix answer recipes require a rectangular matrix")
        elif self.kind == "boolean":
            if self.boolean is None:
                raise ValueError("boolean answer recipes require a boolean value")

        primary = {
            "numeric": "items",
            "expression": "items",
            "set": "items",
            "tuple": "items",
            "interval": "interval",
            "matrix": "matrix",
            "boolean": "boolean",
        }[self.kind]

        payload = {
            "items": bool(self.items),
            "interval": self.interval is not None,
            "matrix": self.matrix is not None,
            "boolean": self.boolean is not None,
        }
        extra = sorted(
            name for name, present in payload.items() if name != primary and present
        )

        if extra:
            raise ValueError(
                f"{self.kind} answer recipes must not set: " + ", ".join(extra)
            )
        return self


class Distractor(Record):
    value: Expr | None = None
    items: list[Expr] = Field(default_factory=list)
    components: list[Expr] = Field(default_factory=list)
    misconception: str = Field(min_length=1)
    reason: str = ""

    @model_validator(mode="after")
    def require_value(self) -> Distractor:
        supplied = sum(
            (
                self.value is not None,
                bool(self.items),
                bool(self.components),
            )
        )
        if supplied == 0 and "items" in self.model_fields_set:
            return self  # explicit empty set; only operation chains may use it
        if supplied != 1:
            raise ValueError(
                "a distractor requires exactly one of value, items, or components"
            )

        return self


class TextSpec(Record):
    mode: TextMode = "symbolic"
    template: str = Field(min_length=1)
    # JSON has no tuples. A wrapping model's before-validator re-validates in
    # Python mode, where strict tuples reject the list JSON produces.
    anchors: dict[str, Annotated[tuple[int, int], Field(strict=False)]] = Field(
        default_factory=dict
    )


class MathItemSpec(Record):
    """One concrete item and the separately authored recipe to be checked."""

    schema_version: Literal["math-ir/0.1"] = IR_VERSION
    topic: str = Field(min_length=1)
    symbols: list[SymbolSpec]
    givens: list[Given]
    goal: Goal
    answer_recipe: AnswerRecipe | None = None
    distractors: list[Distractor] = Field(default_factory=list)
    text: TextSpec

    @model_validator(mode="after")
    def require_unique_names(self) -> MathItemSpec:
        if self.goal.kind == "sample_variance":
            if self.symbols or self.givens:
                raise ValueError("sample variance requires no other symbols or givens")

        names = [symbol.name for symbol in self.symbols]
        if len(names) != len(set(names)):
            raise ValueError("symbol names must be unique")

        known = set(names)
        for given in self.givens:
            if given.kind == "domain" and given.symbol not in known:
                raise ValueError(
                    f"domain given references unknown symbol {given.symbol!r}"
                )

        if self.goal.symbol is not None and self.goal.symbol not in known:
            raise ValueError(f"goal references unknown symbol {self.goal.symbol!r}")
        for name in self.goal.symbols:
            if name not in known:
                raise ValueError(f"goal references unknown symbol {name!r}")
        if self.goal.kind == "operation_chain":
            if (
                len(self.symbols) != 1
                or self.symbols[0].kind != "unknown"
                or self.symbols[0].domain != "real"
                or self.symbols[0].integer
            ):
                raise ValueError("operation chains require one declared real unknown")
            if len(self.givens) > 1 or any(
                given.kind != "domain"
                or given.domain != "real"
                or given.relation is not None
                or given.values
                for given in self.givens
            ):
                raise ValueError("operation chains accept only a real domain given")
        elif (
            self.answer_recipe is not None
            and self.answer_recipe.kind == "set"
            and not self.answer_recipe.items
        ) or any(
            distractor.value is None and not (distractor.items or distractor.components)
            for distractor in self.distractors
        ):
            raise ValueError("empty set options require an operation chain")
        return self


class ParameterSpec(Record):
    """One named axis of a template's declared, finite parameter domain."""

    name: str = Field(pattern=r"^[A-Za-z][A-Za-z0-9_]*$")
    # The declared domain may be far larger than the validation sample. The
    # per-axis and parameter-count limits only keep authored JSON bounded.
    values: list[str] = Field(min_length=1, max_length=512)


def _expr_nodes(expr: Expr | None) -> Iterator[Expr]:
    if expr is None:
        return
    yield expr
    for child in expr.args:
        yield from _expr_nodes(child)


def _item_expr_nodes(item: MathItemSpec) -> Iterator[Expr]:
    for given in item.givens:
        if given.relation is not None:
            yield from _expr_nodes(given.relation.lhs)
            yield from _expr_nodes(given.relation.rhs)
    yield from _expr_nodes(item.goal.expr)
    yield from _expr_nodes(item.goal.point)
    for step in item.goal.steps or []:
        yield from _expr_nodes(step.point)
    for row in item.goal.matrix or []:
        for cell in row:
            yield from _expr_nodes(cell)
    summary = item.goal.sample_summary
    if summary is not None:
        for field in (
            summary.size,
            summary.total,
            summary.squared_total,
            summary.origin,
            summary.scale,
        ):
            yield from _expr_nodes(field)

    recipe = item.answer_recipe
    if recipe is not None:
        for entry in recipe.items:
            yield from _expr_nodes(entry)
        for row in recipe.matrix or []:
            for cell in row:
                yield from _expr_nodes(cell)
        if recipe.interval is not None:
            yield from _expr_nodes(recipe.interval.lower)
            yield from _expr_nodes(recipe.interval.upper)

    for distractor in item.distractors:
        yield from _expr_nodes(distractor.value)
        for entry in [*distractor.items, *distractor.components]:
            yield from _expr_nodes(entry)


def item_parameters(item: MathItemSpec) -> set[str]:
    """Return every parameter name referenced by an item body."""
    return {node.param for node in _item_expr_nodes(item) if node.param is not None}


def item_symbols(item: MathItemSpec) -> set[str]:
    """Return every symbol name referenced by an item body."""
    return {node.sym for node in _item_expr_nodes(item) if node.sym is not None}


class MathTemplateSpec(Record):
    """A reusable item family: a body with parameter nodes plus finite values."""

    schema_version: Literal["math-ir/0.1"] = IR_VERSION
    topic: str = Field(min_length=1)
    parameters: list[ParameterSpec] = Field(min_length=1, max_length=12)
    body: MathItemSpec

    @model_validator(mode="after")
    def require_declared_parameters(self) -> MathTemplateSpec:
        names = [parameter.name for parameter in self.parameters]
        if len(names) != len(set(names)):
            raise ValueError("template parameter names must be unique")

        declared = set(names)
        ambiguous = sorted(declared & item_symbols(self.body))
        if ambiguous:
            raise ValueError(
                "parameters must not also be referenced as symbols: "
                + ", ".join(ambiguous)
            )

        used = item_parameters(self.body)
        unknown = sorted(used - declared)
        if unknown:
            raise ValueError(
                "body references undeclared parameters: " + ", ".join(unknown)
            )

        fields = template_fields(self.body.text.template)
        if "chain_task" in fields and self.body.goal.kind != "operation_chain":
            raise ValueError("the chain_task placeholder requires an operation chain")
        unknown_fields = sorted(fields - declared - RESERVED_TEXT_FIELDS)
        if unknown_fields:
            raise ValueError(
                "text template uses unsupported placeholders: "
                + ", ".join(unknown_fields)
            )
        unused = sorted(declared - used - (fields - RESERVED_TEXT_FIELDS))
        if unused:
            raise ValueError(
                "template declares parameters that are never used: " + ", ".join(unused)
            )

        return self


class MathReconstruction(Record):
    """Blind parse-back output: the problem the text appears to state."""

    topic: str = Field(min_length=1)
    symbols: list[SymbolSpec]
    givens: list[Given]
    goal: Goal
    ambiguous: bool = False
    ambiguities: list[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def require_abstention_reason(self) -> MathReconstruction:
        if self.ambiguous and not self.ambiguities:
            raise ValueError("ambiguous reconstructions require at least one reason")
        return self
