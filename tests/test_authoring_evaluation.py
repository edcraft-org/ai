"""Fixed jobs retain failures, explicit denominators, and replayable output files."""

import json

import pytest
from physics_helpers import const, op, param
from test_authoring_loop import (
    SEMANTIC,
    STRUCTURE,
    Executor,
    Provider,
    RecordingClient,
    run,
    wrong_answer,
)
from test_tool_catalogue import RecordingCatalogue

from edcraft_validator.application.authoring_contracts import (
    AuthoringError,
    AuthoringResult,
    CheckExecution,
    GenerationAttempt,
)
from edcraft_validator.application.template_workflow import TemplateApplication
from edcraft_validator.domains.physics.authored_tasks import (
    TOOL as PHYSICS_AUTHORED_TOOL,
)
from edcraft_validator.llm.llm_errors import GenerationError
from edcraft_validator.llm.usage import TokenUsage
from edcraft_validator.mcp.client import FastMcpToolClient
from edcraft_validator.mcp.server import create_validation_server
from edcraft_validator.validation.check_contracts import ToolEvidence
from scripts import evaluate_authoring_loop as evaluation


def record(result):
    return {
        "status": result.status,
        "authoring_result": result.model_dump(mode="json"),
        "duration_ms": result.duration_ms,
    }


def test_biology_authoring_cases_load_and_select():
    version, natural = evaluation._cases_for("biology", "natural")
    assert version == evaluation.BIOLOGY_CASES_VERSION
    assert natural and all(case["set"] == "natural" for case in natural)

    _, unsupported = evaluation._cases_for("biology", "unsupported")
    assert {case["id"] for case in unsupported} >= {
        "incomplete-dominance",
        "sex-linked-inheritance",
        "dihybrid-cross",
        "human-genetic-disease",
    }

    drill_version, drill = evaluation._drill_cases("biology")
    assert drill_version == evaluation.BIOLOGY_DRILL_CASES_VERSION
    assert {case["id"] for case in drill} == set(evaluation.BIOLOGY_DRILL_CASE_IDS)

    versions = evaluation._domain_versions("biology")
    assert versions["prompt_versions"] == []
    assert versions["rubric_versions"][0]["rubric_id"] == "biology"


def test_summary_separates_jobs_attempts_corrections_and_missing_usage():
    success, _ = run(Provider())
    corrected, _ = run(Provider([wrong_answer(), Provider().proposals[0]]))
    failed, _ = run(Provider([wrong_answer()]))

    summary = evaluation.summarize_records(
        [record(success), record(corrected), record(failed)], 5
    )
    assert summary["checked"] == 2
    assert summary["needs_review"] == 1
    assert summary["unresolved"] == 2
    assert summary["first_attempt_success_rate"] == 1 / 5
    assert summary["checked_rate"] == 2 / 5
    assert summary["correction_eligible_jobs"] == 2
    assert summary["corrected_jobs"] == 1
    assert summary["correction_success_rate"] == 0.5
    assert summary["attempts_per_job"] == [1, 2, 4]
    assert summary["failure_counts"] == {"PROPOSED_ANSWER_MISMATCH": 1}
    assert summary["check_finding_counts"] == {"PROPOSED_ANSWER_MISMATCH": 5}
    assert summary["usage"]["input_tokens"] is None
    assert summary["mean_input_tokens_per_recorded_job"] is None
    assert evaluation.summarize_records([], 5)["correction_success_rate"] is None


def test_blocked_checks_fold_into_the_root_structural_failure():
    def execution(tool, code, *, status="error", blocking=None):
        return CheckExecution(
            call_id=tool,
            tool=tool,
            requested_arguments={},
            evidence=ToolEvidence(
                tool=tool,
                version="1",
                status=status,
                findings=[{"code": code, "message": code}],
                details={} if blocking is None else {"blocking_code": blocking},
            ),
        )

    result = AuthoringResult(
        status="needs_review",
        provider="test",
        model="test",
        domain="code",
        request={},
        prompt_version="",
        fixed_plan=[],
        tool_catalogue=[],
        failure=AuthoringError(stage="checking", code="TEMPLATE_CHECKS_FAILED"),
        attempts=[
            GenerationAttempt(
                number=1,
                candidate={},
                pending=[],
                complete=True,
                passed=False,
                executions=[
                    execution(
                        "code_verify_template_structure",
                        "UNSUPPORTED_CODE",
                        status="failed",
                    ),
                    execution(
                        "code_validate_answers_and_distractors",
                        "ANSWERS_NOT_EVALUATED",
                        blocking="UNSUPPORTED_CODE",
                    ),
                    execution(
                        "code_require_features",
                        "FEATURES_NOT_EVALUATED",
                        blocking="UNSUPPORTED_CODE",
                    ),
                ],
            )
        ],
    )

    summary = evaluation.summarize_records([record(result)], 1)

    assert summary["failure_counts"] == {"UNSUPPORTED_CODE": 1}
    assert not any(
        code.endswith("_NOT_EVALUATED") for code in summary["failure_counts"]
    )


def test_five_job_run_retains_provider_setup_failure_and_replays_saved_templates(
    monkeypatch, tmp_path
):
    calls = []

    def create(selection):
        calls.append(selection)
        if len(calls) == 2:
            raise GenerationError("not configured")
        return Provider()

    monkeypatch.setattr(evaluation, "create_model_provider", create)
    monkeypatch.setattr(
        evaluation,
        "TemplateApplication",
        lambda: TemplateApplication(tool_client=RecordingClient(Executor())),
    )
    monkeypatch.setattr(
        evaluation,
        "source_revision",
        lambda: {
            "git_revision": "test",
            "working_tree_dirty": True,
        },
    )
    output = tmp_path / "baseline.jsonl"
    monkeypatch.setattr(
        "sys.argv",
        [
            "evaluate",
            "--provider",
            "openai",
            "--model",
            "test",
            "--jobs",
            "5",
            "--output",
            str(output),
        ],
    )
    assert evaluation.main() == 1

    records = [json.loads(line) for line in output.read_text().splitlines()]
    assert len(records) == len(calls) == 5
    assert records[1]["failure"] == {
        "stage": "configuration",
        "code": "generation_error",
    }
    assert records[1]["status"] == "error"
    assert [r["request"]["difficulty"] for r in records] == [
        "easy",
        "easy",
        "medium",
        "medium",
        "hard",
    ]

    summary = json.loads(output.with_suffix(".summary.json").read_text())
    assert summary["checked"] == summary["replay_passed_jobs"] == 4
    assert summary["error"] == 1
    assert summary["unresolved"] == 0
    assert summary["failure_counts"] == {"configuration:generation_error": 1}
    for item in records:
        if item["status"] == "checked":
            previews = json.loads(
                (output.with_suffix("") / item["preview_file"]).read_text()
            )
            assert [preview["seed"] for preview in previews] == [0, 1, 42]
            assert (output.with_suffix("") / item["catalogue_file"]).exists()


def test_initial_failure_has_a_summary_without_checking_attempts():
    class Failure(Provider):
        def generate(self, request):
            raise GenerationError("invalid response")

    result, _ = run(Failure())
    summary = evaluation.summarize_records([record(result)], 1)

    assert summary["error"] == 1
    assert summary["attempts_per_job"] == [0]
    assert summary["usage"]["model_call_count"] == 1
    assert summary["failure_counts"] == {"generation:generation_error": 1}


@pytest.mark.parametrize("arguments", [{"unexpected": True}, "{invalid"])
def test_initial_plan_argument_errors_are_categorized_without_check_findings(arguments):
    result, _ = run(Provider(plan=(SEMANTIC,), plan_arguments={SEMANTIC: arguments}))
    summary = evaluation.summarize_records([record(result)], 1)

    assert result.status == "error"
    assert summary["failure_counts"] == {f"generation:{result.failure.code}": 1}
    assert summary["check_finding_counts"] == {}


def test_terminal_tool_error_preserves_other_check_failure_categories():
    class UnavailableStructure(RecordingClient):
        def call_tool(self, name, arguments, *, version=None):
            if name == STRUCTURE:
                raise TimeoutError("MCP tool unavailable")
            return super().call_tool(name, arguments, version=version)

    result, _ = run(Provider([wrong_answer()]), UnavailableStructure(Executor()))
    summary = evaluation.summarize_records([record(result)], 1)

    assert result.status == "needs_review"
    assert summary["failure_counts"] == {
        "PROPOSED_ANSWER_MISMATCH": 1,
        "TOOL_CALL_ERROR": 1,
    }


@pytest.mark.parametrize("failure", ["resolution", "writing"])
def test_rerun_does_not_attach_catalogue_from_previous_job(
    monkeypatch, tmp_path, failure
):
    output = tmp_path / "baseline.jsonl"
    monkeypatch.setattr(
        "sys.argv", ["evaluate", "--jobs", "1", "--output", str(output)]
    )
    monkeypatch.setattr(
        evaluation, "create_model_provider", lambda selection: Provider()
    )
    monkeypatch.setattr(
        evaluation,
        "TemplateApplication",
        lambda: TemplateApplication(tool_client=RecordingClient(Executor())),
    )
    assert evaluation.main() == 0

    original = json.loads(output.read_text())
    catalogue = output.with_suffix("") / original["catalogue_file"]
    saved_catalogue = catalogue.read_bytes()

    if failure == "resolution":
        monkeypatch.setattr(
            evaluation,
            "TemplateApplication",
            lambda: TemplateApplication(
                tool_catalogue=RecordingCatalogue([]),
                tool_client=RecordingClient(Executor()),
            ),
        )
    else:
        write_json = evaluation.write_json

        def fail_catalogue_write(path, value):
            if path == catalogue:
                raise OSError("Cannot write catalogue")
            write_json(path, value)

        monkeypatch.setattr(evaluation, "write_json", fail_catalogue_write)

    assert evaluation.main() == 1

    failed = json.loads(output.read_text())
    assert failed["status"] == "error"
    assert "catalogue_file" not in failed
    assert catalogue.read_bytes() == saved_catalogue
    assert failed["authoring_result"]["attempts"] == []


@pytest.mark.parametrize("fails", [False, True], ids=["success", "failure"])
def test_each_job_closes_owned_provider_on_success_and_failure(
    monkeypatch, tmp_path, fails
):
    closed = []

    class ClosingProvider(Provider):
        def close(self):
            closed.append(self)

    class FailingProvider(ClosingProvider):
        def generate(self, request):
            raise GenerationError("not configured")

    monkeypatch.setattr(
        evaluation,
        "create_model_provider",
        lambda selection: FailingProvider() if fails else ClosingProvider(),
    )
    monkeypatch.setattr(
        evaluation,
        "TemplateApplication",
        lambda: TemplateApplication(tool_client=RecordingClient(Executor())),
    )
    monkeypatch.setattr(
        evaluation,
        "source_revision",
        lambda: {"git_revision": "test", "working_tree_dirty": True},
    )
    output = tmp_path / "baseline.jsonl"
    monkeypatch.setattr(
        "sys.argv",
        ["evaluate", "--provider", "openai", "--jobs", "1", "--output", str(output)],
    )

    assert evaluation.main() == (1 if fails else 0)
    assert len(closed) == 1


def test_nonpositive_job_count_stops_before_model_creation(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "sys.argv",
        ["evaluate", "--jobs", "0", "--output", str(tmp_path / "result.jsonl")],
    )
    with pytest.raises(SystemExit):
        evaluation.main()


class PhysicsAuthor:
    """Fake provider that returns one valid physics proposal and check plan."""

    provider = "scripted"
    model = "scripted-physics"

    def __init__(self):
        self.calls = 0
        self.closed = False

    def generation_settings(self):
        return {"mode": "scripted", "max_retries": 0}

    def generate(self, request):
        self.calls += 1
        self.last_usage = TokenUsage(input_tokens=13, output_tokens=9)
        if request.schema_name == "template_revision":
            raise AssertionError("a valid physics proposal needs no revision")
        # The first natural case asks for acceleration from one horizontal push.
        key = op("div", param("F"), param("m"))
        item = {
            "kind": "quantitative",
            "parameters": [
                {"name": "F", "unit": "N", "values": ["8", "10", "12"]},
                {"name": "m", "unit": "kg", "values": ["2"]},
            ],
            "steps": [
                {"name": "a", "law": "newton_acceleration", "inputs": ["F", "m"]},
            ],
            "decimals": 0,
            "proposed_answer": key,
            "distractors": [
                key,
                op("mul", param("F"), param("m")),
                op("neg", key),
                param("F"),
                op("add", key, const("1")),
                op("sub", key, const("1")),
            ],
        }
        checks = (
            PHYSICS_AUTHORED_TOOL,
            "assess_template_difficulty",
            "assess_template_relevance",
        )
        return request.response_model.model_validate(
            {
                "proposal": {"item": item},
                "checks": [{"name": name, "arguments": {}} for name in checks],
            }
        )

    def close(self):
        self.closed = True


class PhysicsJudge:
    """Fake difficulty judge that agrees with the easy request."""

    provider = "scripted"
    model = "physics-template-judge"

    def generation_settings(self):
        return {"sampling": "scripted", "max_retries": 0}

    def decide(self, messages, labels):
        from edcraft_validator.llm.forced_decision import ClassDecision

        self.last_usage = TokenUsage(input_tokens=10, output_tokens=1)
        return ClassDecision(
            label="easy",
            confidence=1.0,
            distribution={"easy": 1.0, "medium": 0.0, "hard": 0.0},
            served_model="served",
        )

    def generate(self, request):
        raise AssertionError("a confident decision must not request reasoning")


class PhysicsRelevance:
    """Fake relevance scorer that always finds the request relevant."""

    provider = "fake"
    model = "physics-relevance"
    threshold = 0.9

    def generation_settings(self):
        return {"reasoning": "none", "mode": "scripted"}

    def score(self, request_text, question_text):
        self.last_usage = TokenUsage(input_tokens=20, output_tokens=1)
        return 0.99


def test_physics_case_set_and_versions_are_wired_to_the_domain():
    assert "physics" in evaluation.DOMAIN_CHOICES
    assert evaluation.PHYSICS_CASES_VERSION == "physics-authoring-baseline-v1"
    version, natural = evaluation._cases_for("physics", "natural")
    _, unsupported = evaluation._cases_for("physics", "unsupported")
    assert version == evaluation.PHYSICS_CASES_VERSION
    assert len(natural) == 10
    assert len(unsupported) == 5
    assert {case["difficulty"] for case in natural} == {"easy", "medium", "hard"}
    assert {case["set"] for case in natural} == {"natural"}

    versions = evaluation._domain_versions("physics")
    assert versions["prompt_versions"] == []
    assert versions["rubric_versions"][0]["version"] == "physics-h2-9478-v0.1"


def test_physics_correction_drill_is_refused(monkeypatch, tmp_path):
    monkeypatch.setattr(
        "sys.argv",
        [
            "evaluate",
            "--domain",
            "physics",
            "--correction-drill",
            "--output",
            str(tmp_path / "out.json"),
        ],
    )
    with pytest.raises(SystemExit):
        evaluation.main()


def test_physics_authoring_job_records_manifest_and_replay(monkeypatch, tmp_path):
    provider = PhysicsAuthor()

    def application():
        server = create_validation_server(
            difficulty_provider_factory=PhysicsJudge,
            decision_provider_factory=PhysicsRelevance,
        )
        return TemplateApplication(tool_client=FastMcpToolClient(server))

    monkeypatch.setattr(evaluation, "TemplateApplication", application)
    monkeypatch.setattr(evaluation, "create_model_provider", lambda selection: provider)
    monkeypatch.setattr(
        evaluation,
        "source_revision",
        lambda: {"git_revision": "test-revision", "working_tree_dirty": True},
    )
    output = tmp_path / "physics-natural.jsonl"
    monkeypatch.setattr(
        "sys.argv",
        [
            "evaluate",
            "--domain",
            "physics",
            "--provider",
            "scripted",
            "--model",
            "scripted-physics",
            "--set",
            "natural",
            "--jobs",
            "1",
            "--output",
            str(output),
        ],
    )

    assert evaluation.main() == 0

    record = json.loads(output.read_text())
    assert record["domain"] == "physics"
    assert record["case_set"] == "natural"
    assert record["status"] == record["outcome"] == "checked"
    assert record["attempts_used"] == 1
    assert record["failed_check_codes_by_attempt"] == [{"attempt": 1, "codes": []}]
    assert record["difficulty"]["rubric_version"] == "physics-h2-9478-v0.1"
    assert record["difficulty"]["requested"] == "easy"
    assert record["difficulty"]["estimated"] == "easy"
    assert record["relevance"]["decision"] == "relevant"
    assert record["replay_passed"] is True
    assert provider.calls == 1
    assert provider.closed is True

    previews = json.loads((output.with_suffix("") / record["preview_file"]).read_text())
    assert [preview["seed"] for preview in previews] == [0, 1, 42]
    assert all(preview["template_id"] for preview in previews)
    assert all(len(preview["choices"]) == 4 for preview in previews)

    summary = json.loads(output.with_suffix(".summary.json").read_text())
    assert summary["outcomes"]["checked"] == 1
    assert summary["by_set"]["natural"]["checked"] == 1

    manifest = json.loads(output.with_suffix(".manifest.json").read_text())
    assert manifest["domain"] == "physics"
    assert manifest["cases_version"] == "physics-authoring-baseline-v1"
    assert manifest["prompt_versions"] == [record["authoring_result"]["prompt_version"]]
    assert manifest["prompt_versions"] == ["physics-authored-task-v1"]
    assert manifest["rubric_versions"][0]["version"] == "physics-h2-9478-v0.1"
    assert manifest["cases"][0]["set"] == "natural"


def test_biology_failed_first_attempts_and_codes_are_classified():
    record = {
        "status": "checked",
        "duration_ms": 1.0,
        "authoring_result": {
            "status": "checked",
            "attempts": [
                {
                    "number": 1,
                    "complete": False,
                    "passed": False,
                    "executions": [
                        {
                            "tool": "biology_verify_cross",
                            "error": None,
                            "evidence": {
                                "tool": "biology_verify_cross",
                                "status": "failed",
                                "findings": [
                                    {"code": "CLAIMED_ANSWER_MISMATCH", "message": "x"}
                                ],
                                "details": {},
                            },
                        }
                    ],
                },
                {"number": 2, "complete": True, "passed": True, "executions": []},
            ],
        },
    }
    summary = evaluation.summarize_records([record], 1, domain="biology", drill=True)
    assert summary["correction_eligible_jobs"] == 1
    assert summary["corrected_jobs"] == 1
    drill = summary["correction_drill"]
    assert drill["corrected_jobs"] == 1
    assert drill["failure_causes"] == {"wrong_answer": 1}
    assert summary["failure_causes"] == {"wrong_answer": 1}
