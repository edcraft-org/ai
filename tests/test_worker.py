"""Exercise the worker protocol using scripted models and HTTP responses."""

import json
import logging
import os
import subprocess
import sys
from uuid import uuid4

import httpx
import pytest

from edcraft_validator.application.authoring_api import (
    AuthoringJobRecord,
    AuthoringJobResponse,
    run_authoring_job_sync,
)
from edcraft_validator.application.authoring_contracts import (
    AuthoringProgress,
    AuthoringResult,
    GenerationAttempt,
)
from edcraft_validator.worker import main as worker
from edcraft_validator.worker.client import CONTEXT_LIMIT_BYTES, WorkerClient
from edcraft_validator.worker.main import main
from edcraft_validator.worker.providers import ProviderPlan, build_provider

REVISION = "f" * 40
TOKEN = "worker-test-token"
MODEL_KEY = "fake-model-test-key"
MATERIALS = {
    "lecture": [{"document": "Loops.pdf", "pages": [2], "text": "Introduce loops."}],
    "exam": {"document": "Quiz.pdf", "pages": [1], "text": "Trace this loop."},
}


@pytest.fixture
def protocol():
    job_id = str(uuid4())
    allocation = str(uuid4())
    root = f"http://localhost/ai-authoring/worker/{job_id}/{uuid4()}"
    environment = {
        "EDCRAFT_JOB_ID": job_id,
        "EDCRAFT_LIBRARY_REVISION": REVISION,
        "EDCRAFT_CONTEXT_URL": f"{root}/context",
        "EDCRAFT_PROGRESS_URL": f"{root}/progress",
        "EDCRAFT_CALLBACK_URL": f"{root}/result",
        "EDCRAFT_ERROR_URL": f"{root}/error",
        "EDCRAFT_WORKER_TOKEN": TOKEN,
        "NOMAD_ALLOC_ID": allocation,
    }
    role = {
        "provider": "openai",
        "model": "test-model",
        "api_key": MODEL_KEY,
        "base_url": "https://api.openai.com/v1",
        "timeout_seconds": 8,
    }
    context = {
        "job_id": job_id,
        "library_revision": REVISION,
        "timeout_seconds": 20,
        "command": {
            "job_id": job_id,
            "domain": "code",
            "author": {"provider": "openai", "model": "test-model"},
            "request": {"prompt": "Create a loop question", "materials": MATERIALS},
        },
        "plan": {"author": role, "difficulty": role, "relevance": role},
    }
    return environment, context


def report(command, status="checked"):
    return AuthoringResult(
        status=status,
        provider="openai",
        model="test-model",
        domain=command.domain,
        request=command.request,
        prompt_version="test",
        fixed_plan=[],
        tool_catalogue=[],
    )


def run_worker(
    protocol,
    runner,
    *,
    status_for=lambda _: 204,
    sleep=lambda _: None,
    arm_timeout=lambda _: None,
):
    environment, context = protocol
    requests = []

    def run(command, **kwargs):
        return AuthoringJobRecord(
            response=AuthoringJobResponse(job_id=command.job_id, state="completed"),
            report=runner(command, **kwargs),
        )

    def handle(request):
        requests.append(request)
        assert request.headers["Authorization"] == f"Bearer {TOKEN}"
        assert (
            request.headers["X-EdCraft-Worker-Allocation"]
            == environment["NOMAD_ALLOC_ID"]
        )
        assert TOKEN not in str(request.url)
        if request.url.path.endswith("/context"):
            assert request.headers["Cache-Control"] == "no-store"
            return httpx.Response(200, json=context)
        return httpx.Response(status_for(request))

    return (
        main(
            [],
            environ=environment,
            runner=run,
            tool_client_factory=lambda **_: object(),
            provider_factory=lambda _: object(),
            client_factory=lambda settings: WorkerClient(
                settings,
                transport=httpx.MockTransport(handle),
                sleep=sleep,
            ),
            arm_timeout=arm_timeout,
        ),
        requests,
    )


def test_worker_accepts_an_optional_decision_fallback(protocol):
    _, context = protocol
    context["plan"]["decision_fallback"] = {
        "provider": "soclaas",
        "model": "x-test-2",
        "api_key": "fallback-secret",
    }
    options = {}
    worker.execute_job(
        worker.WorkerContext.model_validate(context),
        on_progress=lambda _: None,
        runner=lambda command, **_: AuthoringJobRecord(
            response=AuthoringJobResponse(job_id=command.job_id, state="completed"),
            report=report(command),
        ),
        tool_client_factory=lambda **kwargs: options.update(kwargs),
        provider_factory=lambda _: None,
    )
    assert options["decision_fallback"].model == "x-test-2"
    assert options["relevance"].model == "test-model"


def test_worker_delivers_reviewed_material_and_public_progress(protocol):
    def run(command, *, on_progress, **kwargs):
        assert command.request["materials"] == MATERIALS
        on_progress(
            AuthoringProgress(
                phase="checking",
                attempt=1,
                checks_total=8,
                checks_done=3,
                current_check="check_loop_trace",
            )
        )
        return report(command)

    timers = []
    exit_code, requests = run_worker(protocol, run, arm_timeout=timers.append)

    assert exit_code == 0
    assert timers == [30, 20]
    assert [req.url.path.rsplit("/", 1)[-1] for req in requests] == [
        "context",
        "progress",
        "result",
    ]
    assert json.loads(requests[1].content) == {
        "phase": "checking",
        "attempt": 1,
        "checks_total": 8,
        "checks_done": 3,
        "current_check": "check_loop_trace",
    }
    result = json.loads(requests[2].content)
    assert result["library_revision"] == REVISION
    assert result["report"]["request"]["materials"] == MATERIALS
    assert MODEL_KEY not in requests[2].content.decode()


@pytest.mark.parametrize("status", ["error", "needs_review"])
def test_terminal_reports_are_delivered(protocol, status):
    exit_code, requests = run_worker(
        protocol, lambda command, **_: report(command, status)
    )
    assert exit_code == (1 if status == "error" else 0)
    assert [req.url.path.rsplit("/", 1)[-1] for req in requests] == [
        "context",
        "result",
    ]
    assert json.loads(requests[-1].content)["report"]["status"] == status


def test_run_error_keeps_model_key_and_request_body_out_of_logs(protocol, caplog):
    def fail(command, **kwargs):
        try:
            raise ValueError(f"{TOKEN}: {command.request['prompt']}")
        except ValueError as error:
            logging.getLogger("edcraft_validator.test").exception(
                "Model failed with key %s", MODEL_KEY
            )
            raise RuntimeError(f"Unhandled request for {MODEL_KEY}") from error

    with caplog.at_level(logging.INFO):
        exit_code, requests = run_worker(protocol, fail)

    assert exit_code == 1
    assert json.loads(requests[-1].content)["code"] == "AUTHORING_FAILED"
    assert requests[-1].url.path.endswith("/error")
    for secret in (TOKEN, MODEL_KEY):
        assert secret not in caplog.text
        assert secret not in requests[-1].content.decode()


def test_report_does_not_return_credentials_from_model_errors(protocol):
    def run(command, **kwargs):
        result = report(command, "error")
        result.reason = f"Invalid configured key {MODEL_KEY}"
        return result

    _, requests = run_worker(protocol, run)

    assert MODEL_KEY.encode() not in requests[-1].content
    assert json.loads(requests[-1].content)["report"]["reason"] == (
        "Invalid configured key ***"
    )


def test_worker_rejects_credential_in_generated_evidence(protocol):
    def run(command, **kwargs):
        result = report(command)
        result.attempts = [
            GenerationAttempt(
                number=1,
                candidate={"proposed_answer": MODEL_KEY},
                pending=[],
            )
        ]
        return result

    exit_code, requests = run_worker(protocol, run)

    assert exit_code == 1
    assert [req.url.path.rsplit("/", 1)[-1] for req in requests] == [
        "context",
        "error",
    ]
    assert MODEL_KEY.encode() not in requests[-1].content


@pytest.mark.parametrize(
    "field,value",
    [
        ("library_revision", "0" * 40),
        ("job_id", str(uuid4())),
        ("timeout_seconds", 0),
    ],
)
def test_context_mismatch_does_not_start_authoring(protocol, field, value):
    _, context = protocol
    context[field] = value
    exit_code, requests = run_worker(protocol, lambda *_: pytest.fail("runner started"))
    assert exit_code == 1
    assert requests[-1].url.path.endswith("/error")


def test_worker_requires_author_credentials(protocol):
    _, context = protocol
    context["plan"]["author"] = context["plan"]["author"] | {"api_key": None}
    exit_code, requests = run_worker(protocol, lambda *_: pytest.fail("runner started"))
    assert exit_code == 1
    assert requests[-1].url.path.endswith("/error")


def test_worker_rejects_mismatched_image_revision(protocol, monkeypatch, tmp_path):
    marker = tmp_path / "image-revision"
    marker.write_text("0" * 40)
    monkeypatch.setattr(worker, "IMAGE_REVISION_PATH", marker)
    exit_code, requests = run_worker(protocol, lambda *_: pytest.fail("runner started"))
    assert exit_code == 1
    assert requests[-1].url.path.endswith("/error")


def test_context_size_is_bounded(protocol):
    settings = worker.load_environment(protocol[0])
    client = WorkerClient(
        settings,
        transport=httpx.MockTransport(
            lambda request: httpx.Response(
                200, content=b" " * (CONTEXT_LIMIT_BYTES + 1)
            )
        ),
    )
    try:
        with pytest.raises(ValueError, match="maximum size"):
            client.fetch_context()
    finally:
        client.close()


def test_context_retries_transport_and_server_errors(protocol):
    environment, context = protocol
    attempts = iter((None, 503, 200))
    delays = []

    def handle(request):
        response = next(attempts)
        if response is None:
            raise httpx.ReadError("Response dropped")
        return httpx.Response(response, json=context)

    client = WorkerClient(
        worker.load_environment(environment),
        transport=httpx.MockTransport(handle),
        sleep=delays.append,
    )
    try:
        assert client.fetch_context() == context
        assert delays == [1, 2]
    finally:
        client.close()


def test_worker_runs_independent_material_checks_and_retains_source_evidence(protocol):
    from test_physics_authored_tasks import ScriptedPhysicsAuthor, force_and_motion

    environment, context = protocol
    for advisory in ("difficulty", "relevance"):
        context["plan"][advisory] = context["plan"][advisory] | {"api_key": None}
    context["command"]["domain"] = "physics"
    context["command"]["request"] = {
        "prompt": "Ask for final velocity given force, mass, initial speed and time.",
        "difficulty": "medium",
        "num_distractors": 2,
        "materials": {
            "lecture": [
                {
                    "document": "Mechanics.pdf",
                    "pages": [5],
                    "text": "Use constant acceleration to find final velocity.",
                }
            ],
        },
    }
    requests = []

    def handle(request):
        requests.append(request)
        if request.url.path.endswith("/context"):
            return httpx.Response(200, json=context)
        return httpx.Response(204)

    result = main(
        [],
        environ=environment,
        runner=run_authoring_job_sync,
        provider_factory=lambda _: ScriptedPhysicsAuthor(force_and_motion()),
        client_factory=lambda settings: WorkerClient(
            settings, transport=httpx.MockTransport(handle)
        ),
        arm_timeout=lambda _: None,
    )

    assert result == 0
    payload = json.loads(requests[-1].content)["report"]
    assert payload["status"] == "checked"
    assert [
        source["document"] for source in payload["artifact"]["authoring"]["sources"]
    ] == ["Mechanics.pdf"]
    assert any(
        evidence["check"] == "application_material_variants"
        for evidence in payload["artifact"]["validation"]["evidence"]
    )
    progress = [
        json.loads(request.content)
        for request in requests
        if request.url.path.endswith("/progress")
    ]
    assert {"generating", "checking", "finalizing"} <= {p["phase"] for p in progress}


def test_callback_retries_after_progress_failure(protocol):
    def run(command, *, on_progress, **kwargs):
        on_progress(AuthoringProgress(phase="generating", attempt=1))
        return report(command)

    result_statuses = iter((429, 502, 204))
    doses = []

    def status_for(request):
        return next(result_statuses) if request.url.path.endswith("/result") else 503

    exit_code, requests = run_worker(
        protocol, run, status_for=status_for, sleep=doses.append
    )

    assert exit_code == 0
    assert doses == [1, 2]
    callbacks = [req.content for req in requests if req.url.path.endswith("/result")]
    assert len(callbacks) == 3
    assert callbacks[0] == callbacks[1] == callbacks[2]


def test_callback_does_not_retry_rejected_payload(protocol):
    exit_code, requests = run_worker(
        protocol,
        lambda command, **_: report(command),
        status_for=lambda req: 422 if req.url.path.endswith("/result") else 204,
    )
    assert exit_code == 1
    assert [req.url.path.rsplit("/", 1)[-1] for req in requests] == [
        "context",
        "result",
        "error",
    ]


def test_worker_rejects_provider_resolving_to_private_network(monkeypatch):
    monkeypatch.delenv("PROVIDER_ALLOW_PRIVATE_HOSTS", raising=False)
    monkeypatch.setattr(
        "socket.getaddrinfo",
        lambda *args, **kwargs: [(2, 1, 6, "", ("10.0.0.100", 443))],
    )
    plan = ProviderPlan(
        provider="openai",
        model="test",
        api_key=MODEL_KEY,
        base_url="https://models.example/v1",
    )
    with pytest.raises(ValueError, match="provider address"):
        build_provider(plan)


def test_worker_deadline_terminates_long_running_process():
    result = subprocess.run(
        [
            sys.executable,
            "-c",
            "from edcraft_validator.worker.main import arm_process_timeout; "
            "import time; arm_process_timeout(0.05); time.sleep(20)",
        ],
        timeout=10,
        env=os.environ.copy(),
        capture_output=True,
        check=False,
    )
    assert result.returncode == -14


def test_module_help_works_without_backend():
    result = subprocess.run(
        [sys.executable, "-m", "edcraft_validator.worker", "--help"],
        timeout=10,
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr
    assert "EDCRAFT_*" in result.stdout
