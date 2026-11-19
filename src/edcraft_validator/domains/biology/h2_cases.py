"""Verified classroom cases for the Singapore H2 Biology 9477 syllabus."""

from __future__ import annotations

import base64
import hashlib
import json
from collections import Counter
from collections.abc import Callable
from dataclasses import dataclass, replace
from fractions import Fraction
from functools import cache
from importlib.resources import files
from itertools import product
from math import isqrt
from typing import Literal

from edcraft_validator.domains.biology.biology_schemas import (
    H2BiologyFigure,
    H2TemplateSpec,
)
from edcraft_validator.domains.biology.cross import BiologyCheckError

SYLLABUS_URL = (
    "https://isomer-user-content.by.gov.sg/334/"
    "3fed64fd-6bf8-4a8b-b81b-931f2f8ccf74/9477_y26_sy.pdf"
)
SUPERSEDED_H2_CASES = {
    "skill.cell.osmosis": "skill.cell.osmosis_gradient",
    "skill.practical.axes": "skill.practical.axes_convention",
}


FigureKind = Literal[
    "schematic",
    "light photomicrograph",
    "transmission electron micrograph",
    "scanning electron micrograph",
]


@dataclass(frozen=True)
class H2Case:
    id: str
    topic: str
    outcome: str
    question: str
    answer: str
    distractors: tuple[str, ...]
    explanation: str
    figure: H2BiologyFigure | None = None
    figure_kind: FigureKind | None = None

    def choice(self, slot: int) -> str:
        return (self.answer, *self.distractors)[slot]

    def learner_context(self) -> str:
        if self.figure is None:
            return self.question
        return f"{self.question}\nImage ({self.figure_kind}): {self.figure.alt}"


def independent_cross_probability(
    parent1: str,
    parent2: str,
    matches: Callable[[str], bool],
) -> Fraction:
    """Count all equally probable gamete draws for two unlinked autosomal loci."""

    def gametes(parent: str) -> list[tuple[str, str]]:
        return list(product(parent[:2], parent[2:]))

    cells = Counter(
        "".join(sorted((first_a, second_a)) + sorted((first_b, second_b)))
        for (first_a, first_b), (second_a, second_b) in product(
            gametes(parent1), gametes(parent2)
        )
    )
    return Fraction(
        sum(count for genotype, count in cells.items() if matches(genotype)),
        cells.total(),
    )


def _dihybrid_cases() -> tuple[H2Case, ...]:
    context = (
        "In a hypothetical plant, R gives red petals over white and T gives tall "
        "stems over short. The two autosomal loci assort independently, show "
        "complete dominance and have no interaction. "
    )
    return (
        H2Case(
            "dihybrid.self",
            "inheritance.dihybrid",
            "2(x)",
            context + "What fraction of the RrTt × RrTt offspring is red and tall?",
            str(
                independent_cross_probability(
                    "RrTt", "RrTt", lambda g: "R" in g and "T" in g
                )
            ),
            ("3/4", "1/4", "3/16", "7/16", "1/16", "1/2"),
            "Each dominant phenotype has probability 3/4. Independence gives 9/16.",
        ),
        H2Case(
            "dihybrid.test",
            "inheritance.dihybrid",
            "2(x), 2(y)",
            context + "What fraction of the RrTt × rrtt offspring is white and tall?",
            str(
                independent_cross_probability(
                    "RrTt", "rrtt", lambda g: g[:2] == "rr" and "T" in g
                )
            ),
            ("1/2", "3/4", "3/16", "1/16", "0", "1"),
            "White and tall each have probability 1/2. Independence gives 1/4.",
        ),
        H2Case(
            "dihybrid.genotype",
            "inheritance.dihybrid",
            "2(x)",
            context + "What fraction of the RrTT × rrTt offspring has genotype RrTt?",
            str(independent_cross_probability("RrTT", "rrTt", lambda g: g == "RrTt")),
            ("1/2", "1/8", "3/4", "3/16", "0", "1"),
            "The Rr and Tt genotypes each have probability 1/2 independently.",
        ),
    )


def _population_cases() -> tuple[H2Case, ...]:
    cases = []
    for case_id, recessive, distractors in (
        (
            "evolution.hwe_low",
            Fraction(9, 100),
            ("9%", "21%", "30%", "49%", "70%", "91%"),
        ),
        (
            "evolution.hwe_high",
            Fraction(36, 100),
            ("16%", "24%", "36%", "40%", "60%", "64%"),
        ),
    ):
        q = Fraction(isqrt(recessive.numerator), isqrt(recessive.denominator))
        p = 1 - q
        cases.append(
            H2Case(
                case_id,
                "evolution.hardy_weinberg",
                "4(m), 4(n)",
                "A large randomly mating population of a hypothetical plant is at "
                f"Hardy–Weinberg equilibrium for a locus with two alleles. "
                f"{int(recessive * 100)}% show the completely recessive phenotype. "
                "What percentage of the full population is heterozygous?",
                f"{int(200 * p * q)}%",
                distractors,
                f"The recessive frequency is q², giving q = {q} and p = {p}. "
                f"The heterozygote frequency is 2pq = {2 * p * q}.",
            )
        )
    return tuple(cases)


def _chi_square_case(
    case: H2Case, observed: tuple[int, ...], expected: tuple[int, ...]
) -> H2Case:
    statistic = sum(
        Fraction((o - e) ** 2, e) for o, e in zip(observed, expected, strict=True)
    )
    reject = statistic > Fraction(599, 100)
    decision = "reject" if reject else "fail to reject"
    answer = f"χ² = {float(statistic):.2f}, so {decision} the model."
    return replace(case, answer=answer)


def _numeric_cases() -> tuple[H2Case, ...]:
    return (*_dihybrid_cases(), *_population_cases())


def _packaged_figures() -> dict[str, tuple[H2BiologyFigure, FigureKind]]:
    resource = files("edcraft_validator.domains.biology").joinpath("h2_figures")
    figures = {}
    for case_id, item in json.loads(
        resource.joinpath("cases.json").read_text()
    ).items():
        data = resource.joinpath(item["file"]).read_bytes()
        if not data.startswith(b"\x89PNG\r\n\x1a\n"):
            raise ValueError(f"Invalid PNG for H2 case {case_id!r}")
        encoded = base64.b64encode(data).decode("ascii")
        figures[case_id] = (
            H2BiologyFigure(
                data_url=f"data:image/png;base64,{encoded}",
                alt=item["alt"],
                credit=item["credit"],
            ),
            item["kind"],
        )
    return figures


@cache
def h2_catalogue(*, include_archived: bool = False) -> dict[str, H2Case]:
    """Load current cases and, for checked artifact replay, archived copies."""
    resource = files("edcraft_validator.domains.biology")
    figures = _packaged_figures()
    rows = [*_numeric_cases()]
    archived = set()
    archive_filename = "h2_archived_cases.json"
    for filename in ("h2_cases.json", "h2_skill_cases.json", archive_filename):
        for row in json.loads(resource.joinpath(filename).read_text(encoding="utf-8")):
            case_id, topic, outcome, question, answer, distractors, explanation = row
            if filename == archive_filename:
                archived.add(case_id)
            figure = figures.pop(case_id, (None, None))
            case = H2Case(
                case_id,
                topic,
                outcome,
                question,
                answer,
                tuple(distractors),
                explanation,
                *figure,
            )
            if case_id == "genetics.chi_square":
                case = _chi_square_case(case, (20, 45, 35), (25, 50, 25))
            if case_id == "genetics.chi_square_reject":
                case = _chi_square_case(case, (15, 50, 35), (25, 50, 25))
            rows.append(case)
    if figures:
        raise ValueError("H2 catalogue contains figures without matching case IDs")

    cases = {row.id: row for row in rows}
    if len(cases) != len(rows):
        raise ValueError("H2 catalogue contains duplicate case IDs")
    for case in cases.values():
        options = (case.answer, *case.distractors)
        if (
            len(options) != 7
            or any(not option.strip() for option in options)
            or len({option.strip() for option in options}) != 7
        ):
            raise ValueError(f"H2 catalogue case {case.id!r} has invalid options")
    if include_archived:
        return cases
    return {case_id: case for case_id, case in cases.items() if case_id not in archived}


def cases_sha256(cases: tuple[H2Case, ...]) -> str:
    records = []
    for case in cases:
        record = dict(vars(case))
        figure = record.pop("figure")
        # This kind classifies offers. The existing artifact digest binds the
        # unchanged learner-visible image object itself.
        record.pop("figure_kind")
        if figure is not None:
            record["figure"] = figure.model_dump(mode="json")
        records.append(record)
    canonical = json.dumps(records, sort_keys=True).encode()
    return hashlib.sha256(canonical).hexdigest()


def resolve_h2_cases(
    item: H2TemplateSpec, *, require_digest: bool = True
) -> tuple[H2Case, ...]:
    catalogue = h2_catalogue(include_archived=require_digest)
    unknown = [case_id for case_id in item.cases if case_id not in catalogue]
    if unknown:
        raise BiologyCheckError(
            "UNSUPPORTED_BIOLOGY_CASE", f"Unknown H2 cases: {', '.join(unknown)}"
        )
    cases = tuple(catalogue[case_id] for case_id in item.cases)
    if len({case.topic for case in cases}) != 1:
        raise BiologyCheckError(
            "MIXED_BIOLOGY_TOPICS", "Choose cases within a single H2 topic"
        )
    if require_digest and item.catalogue_sha256 != cases_sha256(cases):
        raise BiologyCheckError(
            "BIOLOGY_CATALOGUE_MISMATCH",
            "The H2 catalogue no longer matches the version used for checking",
        )
    return cases
