"""Agreement between proposed ratings (rater A) and blind ratings (rater B).

Usage: uv run python scripts/reference_agreement.py <dataset.json> <ratings.json>

Reports exact and adjacent agreement, quadratic-weighted Cohen's kappa,
Krippendorff's alpha (interval metric, two raters, no missing values), the
confusion matrix and per-dimension exact agreement. Standard library only.
"""

from __future__ import annotations

import json
import sys
from itertools import permutations

LEVELS = ("easy", "medium", "hard")
DIMENSION_LEVELS = ("low", "moderate", "high")


def quadratic_kappa(a: list[int], b: list[int], k: int) -> float:
    n = len(a)
    observed = [[0] * k for _ in range(k)]
    for x, y in zip(a, b, strict=True):
        observed[x][y] += 1
    row = [sum(observed[i]) for i in range(k)]
    col = [sum(observed[i][j] for i in range(k)) for j in range(k)]
    weight = [[(i - j) ** 2 / (k - 1) ** 2 for j in range(k)] for i in range(k)]
    num = sum(weight[i][j] * observed[i][j] for i in range(k) for j in range(k))
    den = sum(weight[i][j] * row[i] * col[j] / n for i in range(k) for j in range(k))
    return 1 - num / den if den else float("nan")


def krippendorff_interval(a: list[int], b: list[int]) -> float:
    values = a + b
    n = len(values)
    observed = sum((x - y) ** 2 for x, y in zip(a, b, strict=True)) * 2 / n
    expected = sum((x - y) ** 2 for x, y in permutations(values, 2)) / (n * (n - 1))
    return 1 - observed / expected if expected else float("nan")


def main(dataset_path: str, ratings_path: str) -> None:
    with open(dataset_path) as handle:
        dataset = json.load(handle)
    with open(ratings_path) as handle:
        ratings = {r["question_id"]: r for r in json.load(handle)["ratings"]}
    questions = [q for q in dataset["questions"] if q["question_id"] in ratings]
    missing = [
        q["question_id"]
        for q in dataset["questions"]
        if q["question_id"] not in ratings
    ]
    a = [LEVELS.index(q["proposed_difficulty"]) for q in questions]
    b = [LEVELS.index(ratings[q["question_id"]]["difficulty"]) for q in questions]
    n = len(a)
    if n == 0:
        raise SystemExit("no rated questions in common")
    exact = sum(x == y for x, y in zip(a, b, strict=True)) / n
    adjacent = sum(abs(x - y) <= 1 for x, y in zip(a, b, strict=True)) / n
    print(f"rated={n} missing={missing}")
    print(f"exact={exact:.2f} adjacent={adjacent:.2f}")
    print(f"quadratic_weighted_kappa={quadratic_kappa(a, b, 3):.2f}")
    print(f"krippendorff_alpha_interval={krippendorff_interval(a, b):.2f}")
    print("confusion (rows proposal, columns Codex):")
    for i, level in enumerate(LEVELS):
        cells = [
            sum(1 for x, y in zip(a, b, strict=True) if x == i and y == j)
            for j in range(3)
        ]
        print(f"  {level:<6} " + " ".join(f"{c:>3}" for c in cells))
    for name in questions[0]["proposed_dimensions"]:
        same = sum(
            q["proposed_dimensions"][name]
            == ratings[q["question_id"]]["dimensions"][name]
            for q in questions
        )
        print(f"dimension {name}: exact={same / n:.2f}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
