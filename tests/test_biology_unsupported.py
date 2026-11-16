"""Unsupported inheritance models and real-organism references fail by name."""

from __future__ import annotations

import copy

import pytest
from biology_helpers import conditional_count_template

from edcraft_validator.domains.biology.biology_schemas import MonohybridTemplateSpec
from edcraft_validator.domains.biology.checking import check_template
from edcraft_validator.domains.biology.cross import BiologyCheckError, compute_key


def unsupported_item(
    *,
    inheritance: str = "autosomal",
    dominance: str = "complete",
    segregation: str = "mendelian",
    allele_count: int = 2,
) -> MonohybridTemplateSpec:
    payload = copy.deepcopy(conditional_count_template())
    payload["assumptions"] = {
        "inheritance": inheritance,
        "dominance": dominance,
        "segregation": segregation,
        "allele_count": allele_count,
    }
    return MonohybridTemplateSpec.model_validate(payload)


@pytest.mark.parametrize(
    ("kwargs", "code"),
    [
        ({"inheritance": "x_linked"}, "UNSUPPORTED_INHERITANCE"),
        ({"inheritance": "y_linked"}, "UNSUPPORTED_INHERITANCE"),
        ({"inheritance": "mitochondrial"}, "UNSUPPORTED_INHERITANCE"),
        ({"dominance": "incomplete"}, "UNSUPPORTED_DOMINANCE"),
        ({"dominance": "codominant"}, "UNSUPPORTED_DOMINANCE"),
        ({"segregation": "non_mendelian"}, "UNSUPPORTED_SEGREGATION"),
        ({"allele_count": 3}, "UNSUPPORTED_ALLELE_COUNT"),
    ],
)
def test_unsupported_assumptions_fail_the_cross_check(kwargs: dict, code: str) -> None:
    item = unsupported_item(**kwargs)
    report = check_template(item, aspect="cross")
    assert report.status == "failed"
    assert code in {finding.code for finding in report.findings}


@pytest.mark.parametrize(
    "kwargs",
    [
        {"inheritance": "x_linked"},
        {"dominance": "incomplete"},
        {"segregation": "non_mendelian"},
        {"allele_count": 3},
    ],
)
def test_unsupported_assumptions_raise_in_the_variant_engine(kwargs: dict) -> None:
    item = unsupported_item(**kwargs)
    values = {"parent1": "Pp", "parent2": "Pp", "target": "Pp", "n": "90"}
    with pytest.raises(BiologyCheckError) as caught:
        compute_key(item, values)
    assert caught.value.code.startswith("UNSUPPORTED_")


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("organism", "garden pea"),
        ("trait", "human height"),
        ("text.template", "In Drosophila, purple is dominant over white."),
    ],
)
def test_real_organism_terms_fail_the_cross_check(field: str, value: str) -> None:
    payload = copy.deepcopy(conditional_count_template())
    if field == "organism":
        payload["organism"] = value
    elif field == "trait":
        payload["trait"] = value
    else:
        payload["text"]["template"] = value
    item = MonohybridTemplateSpec.model_validate(payload)
    report = check_template(item, aspect="cross")
    assert report.status == "failed"
    codes = {finding.code for finding in report.findings}
    assert "REAL_ORGANISM_REFERENCE" in codes
