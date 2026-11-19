"""H2 biology authoring and the canonical case catalogue."""

import pytest
from authoring_helpers import RequestPendingTools

from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.biology.biology_domain import BiologyDomain
from edcraft_validator.domains.biology.biology_schemas import (
    BiologyTemplateContent,
    BiologyTemplateRequest,
)
from edcraft_validator.domains.biology.biology_types import (
    BIOLOGY_CROSS_TOOL,
    BIOLOGY_FIDELITY_TOOL,
    BIOLOGY_OPTIONS_TOOL,
)
from edcraft_validator.mcp.biology_tools import verify_cross
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server


def h2_proposal(cases=None, slots=None):
    return {
        "item": {
            "schema_version": "bio-h2/1",
            "cases": ["dihybrid.self", "dihybrid.test"] if cases is None else cases,
            "distractors": [1, 2, 3, 4, 5, 6] if slots is None else slots,
        }
    }


def test_h2_curated_cases_round_trip_through_mcp() -> None:
    class Author(RequestPendingTools):
        provider = "test"
        model = "test"

        def generate(self, request):
            return request.response_model.model_validate(
                {
                    "proposal": h2_proposal(),
                    "checks": [
                        {"name": name, "arguments": {}}
                        for name in (
                            BIOLOGY_CROSS_TOOL,
                            BIOLOGY_OPTIONS_TOOL,
                            BIOLOGY_FIDELITY_TOOL,
                        )
                    ],
                }
            )

    domain = BiologyDomain()
    application = TemplateApplication(
        tool_client=FastMcpToolClient(create_validation_server())
    )
    outcome = application.author_template(
        BiologyTemplateRequest(
            prompt="Build two practices on independent dihybrid crosses.",
            difficulty="medium",
            num_distractors=3,
        ),
        domain=domain,
        provider=Author(),
    )
    assert outcome.status == "checked", outcome
    artifact = outcome.artifact
    assert artifact is not None
    assert artifact.template.item.distractors == [1, 2, 3]
    assert artifact.validation.examples_checked == 2
    assert artifact.validation.whole_domain
    artifact_bytes = artifact.model_dump_json()
    review = domain.review_view(artifact)
    assert review.candidate == artifact.template.model_dump(mode="json")
    assert [(row.case_id, row.outcome, row.answer) for row in review.case_previews] == [
        ("dihybrid.self", "2(x)", "9/16"),
        ("dihybrid.test", "2(x), 2(y)", "1/4"),
    ]
    assert "RrTt × RrTt" in review.case_previews[0].question
    assert "RrTt × rrtt" in review.case_previews[1].question
    assert artifact.model_dump_json() == artifact_bytes
    keys = set()
    for seed in range(20):
        item = domain.generate_question(artifact, seed=seed)
        assert item == domain.generate_question(artifact, seed=seed)
        payload = item.model_dump(mode="json")
        assert (
            domain.question_model.model_validate(payload).model_dump(mode="json")
            == payload
        )
        assert len(set(item.choices)) == 4
        assert item.answer == item.choices[item.correct_index]
        keys.add(item.answer)
    assert keys == {"9/16", "1/4"}


@pytest.mark.parametrize(
    "cases,code",
    [
        (["dihybrid.self", "unknown"], "UNSUPPORTED_BIOLOGY_CASE"),
        (["dihybrid.self", "enzyme.active_site"], "MIXED_BIOLOGY_TOPICS"),
    ],
)
def test_h2_cross_rejects_unsupported_cases(cases, code) -> None:
    item = BiologyTemplateContent.model_validate(h2_proposal(cases=cases)).item
    report = verify_cross(item)
    assert report.status == "failed"
    assert report.findings[0].code == code


def test_h2_figures_are_pinned_to_the_case_without_changing_legacy_digests() -> None:
    from dataclasses import replace

    from edcraft_validator.domains.biology.h2_cases import cases_sha256, h2_catalogue

    legacy = h2_catalogue()["dihybrid.self"]
    assert cases_sha256((legacy,)) == (
        "8cf33affc8094986a6ae01c3f9be764b67f772a728e8e90513760ea1cf02a345"
    )
    case = h2_catalogue()["skill.visual.ongrid"]
    assert case.figure is not None
    assert case.figure.data_url.startswith("data:image/png;base64,")
    assert case.figure.alt.strip()
    altered = replace(case, figure=case.figure.model_copy(update={"alt": "Changed"}))
    assert cases_sha256((case,)) != cases_sha256((altered,))
