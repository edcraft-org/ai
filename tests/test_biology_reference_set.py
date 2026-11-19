"""Check the biology template difficulty reference set and its builder."""

import json
from collections import Counter
from pathlib import Path

from edcraft_validator.domains.biology.biology_schemas import MonohybridTemplateSpec
from scripts import build_biology_reference_set as builder

DATASET = json.loads(
    (
        Path(__file__).resolve().parents[1]
        / "reference_sets/biology_templates/dataset.json"
    ).read_text()
)
QUESTIONS = DATASET["questions"]
ITEMS = builder.all_items()
LEVELS = {"low", "moderate", "high"}
LEVEL_NAMES = {"easy", "medium", "hard"}
QUESTION_KINDS = {"probability", "expected_count", "ratio"}
DIMENSIONS = {
    "cross_complexity",
    "mapping_steps",
    "conceptual_demand",
    "answer_discrimination",
}


def test_dataset_shape_is_complete():
    assert DATASET["rubric_version"] == "bio-mono-v0.1"
    assert DATASET["dataset_id"] == (
        "biology-template-difficulty-2026-11-19-bio-mono-v0.1"
    )
    assert DATASET["assessment_conditions"]
    assert DATASET["review_metadata"]["reviewer_count"] == 1
    assert DATASET["review_metadata"]["independent_second_rater"] is False
    assert len(QUESTIONS) == 30
    assert len(ITEMS) == 30
    assert len({question["question_id"] for question in QUESTIONS}) == 30
    assert len({question["family"] for question in QUESTIONS}) == 10
    assert {question["question_kind"] for question in QUESTIONS} == QUESTION_KINDS

    for question in QUESTIONS:
        assert question["question_id"].startswith(f"{question['family']}-")
        assert question["question_id"].rsplit("-", 1)[-1].isdigit()
        assert question["split"] in {"development", "held_out"}
        template = MonohybridTemplateSpec.model_validate(question["template"])
        assert template.schema_version == "bio-mono/0.1"
        assert len(template.distractors) == 3
        assert question["proposed_difficulty"] in LEVEL_NAMES
        assert set(question["proposed_dimensions"]) == DIMENSIONS
        assert set(question["proposed_dimensions"].values()) <= LEVELS
        assert question["proposed_reason"]
        assert ";" not in question["proposed_reason"]
        # Owner fields exist from the start and are filled only by review.
        for field in ("owner_difficulty", "owner_dimensions", "owner_notes"):
            assert field in question
        assert question["owner_difficulty"] in {None, "easy", "medium", "hard"}
        assert len(question["instance"]["choices"]) == 4
        assert question["instance"]["correct_index"] in {0, 1, 2, 3}
        assert (
            question["instance"]["answer"]
            == question["instance"]["choices"][question["instance"]["correct_index"]]
        )


def test_level_counts_and_splits_are_balanced():
    levels = Counter(question["proposed_difficulty"] for question in QUESTIONS)
    assert levels == {"easy": 10, "medium": 12, "hard": 8}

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
            / "reference_sets/biology_templates/review-sheet.md"
        ).read_text()
    )
    assert "Your level:" in sheet
    assert "Your dimensions:" in sheet
    for question in QUESTIONS:
        assert f"### {question['question_id']}" in sheet
        assert f"**Question.** {question['instance']['question']}" in sheet
        assert question["instance"]["answer"] in sheet


def test_owner_fields_are_preserved_by_question_id(monkeypatch, tmp_path):
    previous = {
        "questions": [
            {
                "question_id": "genotype-probability-01",
                "owner_difficulty": "easy",
                "owner_dimensions": {"cross_complexity": "low"},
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
            "choices": [],
            "correct_index": 0,
            "answer": "",
        },
    )

    dataset = builder.build_dataset(ITEMS)
    owned = dataset["questions"][0]
    assert owned["question_id"] == "genotype-probability-01"
    assert owned["owner_difficulty"] == "easy"
    assert owned["owner_dimensions"] == {"cross_complexity": "low"}
    assert owned["owner_notes"] == "Reviewed in the paper pilot."
    assert all(
        question["owner_difficulty"] is None for question in dataset["questions"][1:]
    )


def test_second_rater_covers_every_question_blindly():
    ratings = json.loads((builder.SECOND_RATER_PATH).read_text())
    ids = [rating["question_id"] for rating in ratings["ratings"]]
    assert sorted(ids) == sorted(question["question_id"] for question in QUESTIONS)
    assert ratings["rater_role"].startswith("blind")
    prompt = (builder.DATASET_DIR / "astra-prompt.md").read_text()
    # The rater never saw the proposals.
    assert "proposed" not in prompt.lower()
    sheet = builder.render_review_sheet(DATASET)
    assert sheet.count("Rater B (blind Codex) level") == len(QUESTIONS)
    assert "Rater B" not in builder.render_review_sheet(DATASET, second_ratings={})
