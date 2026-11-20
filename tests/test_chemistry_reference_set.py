"""Check the chemistry template difficulty reference set and its builder."""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

from edcraft_validator.domains.chemistry.chemistry_schemas import ChemistryTemplateSpec
from scripts import build_chemistry_reference_set as builder

DATASET = json.loads(
    (
        Path(__file__).resolve().parents[1]
        / "reference_sets/chemistry_templates/dataset.json"
    ).read_text()
)
QUESTIONS = DATASET["questions"]
ITEMS = builder.all_items()
LEVELS = {"low", "moderate", "high"}
DIMENSIONS = {
    "system_size",
    "balancing_procedure",
    "formula_structure",
    "answer_discrimination",
}
FAMILIES = {
    "alkane_combustion",
    "alcohol_combustion",
    "element_synthesis",
    "decomposition",
    "hydrate_dehydration",
    "neutralisation",
    "metal_acid",
    "single_displacement",
    "precipitation",
    "carbonate_acid",
}


def test_dataset_shape_is_complete():
    assert DATASET["rubric_version"] == "chem-balance-v0.1"
    assert len(QUESTIONS) == 30
    assert len({question["question_id"] for question in QUESTIONS}) == 30
    assert {question["family"] for question in QUESTIONS} == FAMILIES
    assert Counter(question["family"] for question in QUESTIONS) == {
        family: 3 for family in FAMILIES
    }
    assert {question["target_kind"] for question in QUESTIONS} == {
        "balanced_equation",
        "coefficient",
    }

    for question in QUESTIONS:
        assert question["question_id"].startswith(
            f"{question['family'].replace('_', '-')}-"
        )
        assert question["question_id"].rsplit("-", 1)[-1].isdigit()
        assert question["split"] in {"development", "held_out"}
        assert question["template_id"] == (
            f"chemistry.reference.{question['question_id']}"
        )
        template = ChemistryTemplateSpec.model_validate(question["template"])
        assert template.item.family == question["family"]
        assert template.item.target.kind == question["target_kind"]
        assert question["proposed_difficulty"] in {"easy", "medium", "hard"}
        assert set(question["proposed_dimensions"]) == DIMENSIONS
        assert set(question["proposed_dimensions"].values()) <= LEVELS
        assert question["proposed_reason"]
        assert question["owner_difficulty"] is None
        assert question["owner_dimensions"] is None
        assert question["owner_notes"] is None

        options = question["instance"]["options"]
        assert 3 <= len(options) <= 4
        assert [option["id"] for option in options] == list("ABCD")[: len(options)]
        assert question["instance"]["correct_option"] in {
            option["id"] for option in options
        }
        assert len({option["value"] for option in options}) == len(options)


def test_level_counts_and_splits_are_balanced():
    levels = Counter(question["proposed_difficulty"] for question in QUESTIONS)
    assert levels == {"easy": 10, "medium": 10, "hard": 10}

    splits = Counter(question["split"] for question in QUESTIONS)
    assert splits == {"development": 21, "held_out": 9}

    family_splits = {}
    for question in QUESTIONS:
        family_splits.setdefault(question["family"], set()).add(question["split"])
    assert all(len(values) == 1 for values in family_splits.values())
    assert sum(1 for values in family_splits.values() if values == {"development"}) == 7

    for split in {"development", "held_out"}:
        covered = {
            question["proposed_difficulty"]
            for question in QUESTIONS
            if question["split"] == split
        }
        assert covered == {"easy", "medium", "hard"}


def test_every_template_passes_production_checks():
    failures = {
        entry.question_id: problems
        for entry in ITEMS
        if (problems := builder.check_template(entry))
    }
    assert failures == {}


def test_stored_instances_match_a_fresh_seed_zero_render():
    for entry, stored in zip(ITEMS, QUESTIONS, strict=True):
        assert entry.question_id == stored["question_id"]
        assert builder.seed_zero_instance(entry) == stored["instance"]


def test_dataset_regenerates_identically():
    assert builder.build_dataset(builder.all_items()) == DATASET


def test_owner_fields_are_preserved_by_question_id(monkeypatch, tmp_path):
    previous = {
        "questions": [
            {
                "question_id": "alkane-combustion-01",
                "owner_difficulty": "easy",
                "owner_dimensions": {"system_size": "low"},
                "owner_notes": "Reviewed in the paper pilot.",
            }
        ]
    }
    path = tmp_path / "dataset.json"
    path.write_text(json.dumps(previous))
    monkeypatch.setattr(builder, "DATASET_PATH", path)
    monkeypatch.setattr(
        builder,
        "seed_zero_instance",
        lambda entry: {"question": "", "options": [], "correct_option": "A"},
    )

    dataset = builder.build_dataset(ITEMS)
    owned = dataset["questions"][0]
    assert owned["question_id"] == "alkane-combustion-01"
    assert owned["owner_difficulty"] == "easy"
    assert owned["owner_dimensions"] == {"system_size": "low"}
    assert owned["owner_notes"] == "Reviewed in the paper pilot."
    assert all(
        question["owner_difficulty"] is None for question in dataset["questions"][1:]
    )


def test_review_sheet_mentions_every_question():
    sheet = builder.render_review_sheet({"questions": QUESTIONS})

    for question in QUESTIONS:
        assert f"## {question['question_id']}" in sheet
        assert f"**Question.** {question['instance']['question']}" in sheet
    assert sheet.count("Your level:") == len(QUESTIONS)
