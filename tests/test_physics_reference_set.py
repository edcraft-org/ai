"""Check the physics template difficulty reference set and its builder."""

import json
from collections import Counter
from pathlib import Path

from edcraft_validator.domains.physics.physics_schemas import PhysicsTemplateSpec
from scripts import build_physics_reference_set as builder

DATASET = json.loads(
    (
        Path(__file__).resolve().parents[1]
        / "reference_sets/physics_templates/dataset.json"
    ).read_text()
)
QUESTIONS = DATASET["questions"]
ITEMS = builder.all_items()
LEVELS = {"low", "moderate", "high"}
LEVEL_NAMES = {"easy", "medium", "hard"}
DIMENSIONS = {
    "model_setup",
    "relation_use",
    "direction_reasoning",
    "answer_discrimination",
}
TARGETS = {"acceleration", "net_force", "mass", "missing_force"}
ANSWER_FORMS = {"signed_component", "magnitude_and_direction", "magnitude"}


def test_dataset_shape_is_complete():
    assert DATASET["rubric_version"] == "physics-1d-v0.1"
    assert len(QUESTIONS) == 30
    assert len(ITEMS) == 30
    assert len({question["question_id"] for question in QUESTIONS}) == 30
    assert len({question["family"] for question in QUESTIONS}) == 10
    assert {question["target"] for question in QUESTIONS} == TARGETS
    assert {question["answer_form"] for question in QUESTIONS} == ANSWER_FORMS

    for question in QUESTIONS:
        assert question["question_id"].startswith(f"{question['family']}-")
        assert question["question_id"].rsplit("-", 1)[-1].isdigit()
        assert question["split"] in {"development", "held_out"}
        template = PhysicsTemplateSpec.model_validate(question["template"])
        assert template.body.target == question["target"]
        assert template.body.answer_form == question["answer_form"]
        assert len(template.body.distractors) == 3
        assert question["proposed_difficulty"] in LEVEL_NAMES
        assert set(question["proposed_dimensions"]) == DIMENSIONS
        assert set(question["proposed_dimensions"].values()) <= LEVELS
        assert question["proposed_reason"]
        assert question["owner_difficulty"] is None
        assert question["owner_dimensions"] is None
        assert question["owner_notes"] is None
        assert len(question["instance"]["options"]) == 4
        assert question["instance"]["correct_option"] in {"A", "B", "C", "D"}
        assert question["instance"]["answer"]
        assert question["instance"]["parameters"]


def test_level_counts_and_splits_are_balanced():
    levels = Counter(question["proposed_difficulty"] for question in QUESTIONS)
    assert levels == {"easy": 9, "medium": 11, "hard": 10}

    splits = Counter(question["split"] for question in QUESTIONS)
    assert splits == {"development": 21, "held_out": 9}

    family_counts = Counter(question["family"] for question in QUESTIONS)
    assert set(family_counts.values()) == {3}

    family_splits = {}
    for question in QUESTIONS:
        family_splits.setdefault(question["family"], set()).add(question["split"])
    assert all(len(values) == 1 for values in family_splits.values())
    assert sum(len(family) == 1 for family in family_splits.values()) == 10

    for split in {"development", "held_out"}:
        covered = {
            question["proposed_difficulty"]
            for question in QUESTIONS
            if question["split"] == split
        }
        assert covered == LEVEL_NAMES

    development = Counter(
        question["proposed_difficulty"]
        for question in QUESTIONS
        if question["split"] == "development"
    )
    assert development == {"easy": 7, "medium": 7, "hard": 7}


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


def test_dataset_matches_a_fresh_build():
    rebuilt = builder.build_dataset(ITEMS)
    assert rebuilt == DATASET


def test_review_sheet_mentions_every_question():
    sheet = builder.render_review_sheet(DATASET)
    assert (
        sheet
        == (
            Path(__file__).resolve().parents[1]
            / "reference_sets/physics_templates/review-sheet.md"
        ).read_text()
    )
    assert "Your level:" in sheet
    assert "Your dimensions:" in sheet
    for question in QUESTIONS:
        assert f"## {question['question_id']}" in sheet
        assert question["instance"]["question"] in sheet


def test_owner_fields_are_preserved_by_question_id(monkeypatch, tmp_path):
    previous = {
        "questions": [
            {
                "question_id": "acceleration-single-force-01",
                "owner_difficulty": "easy",
                "owner_dimensions": {"model_setup": "low"},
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
        lambda entry: {
            "question": "",
            "options": [],
            "correct_option": "A",
            "answer": "",
            "parameters": {},
        },
    )

    dataset = builder.build_dataset(ITEMS)
    owned = dataset["questions"][0]
    assert owned["question_id"] == "acceleration-single-force-01"
    assert owned["owner_difficulty"] == "easy"
    assert owned["owner_dimensions"] == {"model_setup": "low"}
    assert owned["owner_notes"] == "Reviewed in the paper pilot."
    assert dataset["questions"][1]["owner_difficulty"] is None
