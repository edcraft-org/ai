"""Chemistry difficulty rubric, anchors and registration tests."""

from __future__ import annotations

from fastmcp import FastMCP

from edcraft_validator.application import difficulty_rubrics
from edcraft_validator.application.difficulty_rubrics import (
    available_difficulty_rubrics,
    difficulty_rubric,
)
from edcraft_validator.application.template_difficulty import (
    build_template_difficulty_request,
)
from edcraft_validator.domains.chemistry.chemistry_domain import ChemistryDomain
from edcraft_validator.domains.chemistry.difficulty import (
    CHEMISTRY_DIFFICULTY_RUBRIC_ID,
    ChemistryDifficultyDimensions,
    load_chemistry_difficulty_rubric,
    template_rubric_reference,
)
from edcraft_validator.llm.judge_configuration import JudgeSettings
from edcraft_validator.mcp.tool_dependencies import ToolDependencies
from edcraft_validator.tools.python_execution import LocalPythonTool


def dependencies() -> ToolDependencies:
    return ToolDependencies(
        execution_tool=LocalPythonTool(),
        code_execution_timeout_seconds=2.0,
        property_settings=None,
        difficulty_provider_factory=lambda: None,
        difficulty_judge_timeout_seconds=1.0,
        judge_settings=JudgeSettings(),
        fidelity_provider_factory=lambda: None,
        fidelity_timeout_seconds=60.0,
    )


def test_rubric_loads_with_both_declared_versions():
    rubric = load_chemistry_difficulty_rubric()

    assert rubric.rubric_id == CHEMISTRY_DIFFICULTY_RUBRIC_ID == "chemistry"
    assert rubric.version == "chem-balance-v0.1"
    assert rubric.assessment_conditions_version == "paper-no-calculator-v0.1"
    assert rubric.dimensions_model is ChemistryDifficultyDimensions
    assert set(ChemistryDifficultyDimensions.model_fields) == {
        "system_size",
        "balancing_procedure",
        "formula_structure",
        "answer_discrimination",
    }


def test_rubric_reference_contains_tables_and_worked_anchors():
    rubric = load_chemistry_difficulty_rubric()
    reference = rubric.reference

    assert "| System size |" in reference
    assert "| `easy` |" in reference
    assert "### easy" in reference
    assert "### medium" in reference
    assert "### hard" in reference
    assert "N2 + H2 \u2192 NH3" in reference
    assert "C3H8 + O2 \u2192 CO2 + H2O" in reference
    assert "C2H6 + O2 \u2192 CO2 + H2O" in reference


def test_rubric_reference_extracts_the_three_anchor_sections_only():
    reference = template_rubric_reference(load_chemistry_difficulty_rubric().text)

    assert reference.count("### ") == 3
    assert "## Reviewer procedure" not in reference


def test_register_tools_registers_the_chemistry_rubric(monkeypatch):
    monkeypatch.setattr(difficulty_rubrics, "_RUBRICS", {})
    server = FastMCP(name="chemistry rubric")

    ChemistryDomain().register_tools(server, dependencies())

    assert available_difficulty_rubrics() == ("chemistry", "chemistry-h2")
    assert difficulty_rubric("chemistry") == load_chemistry_difficulty_rubric()

    h2 = difficulty_rubric("chemistry-h2")
    request = build_template_difficulty_request(
        rubric=h2,
        question_payload="Which description fits graphite?",
        distractor_count=3,
    )
    system = request.messages[0]["content"]
    assert "untrusted data" in system
    assert "\n\nSolve a representative" in system
    assert "\n\n" + h2.reference in system
    assert "ordinary calculator and the data booklet" in h2.reference
    assert set(h2.dimensions_model.model_fields) == {
        "chemical_concepts",
        "reasoning_steps",
        "evidence_interpretation",
        "answer_discrimination",
    }
    assert request.schema_name == "chemistry_h2_difficulty_assessment"
