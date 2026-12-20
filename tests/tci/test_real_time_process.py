"""Focused tests for the production-isolated real-thread host adapter.

Every host here is an injected deterministic double. Nothing in this file compiles or executes TCI,
launches a process, opens a network connection, or reads live host state.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import importlib.util
import inspect
import json
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path, PureWindowsPath
from typing import Any

import pytest

from adversarial_testing.adapters.tci import real_time, windows
from adversarial_testing.adapters.tci import real_time_process as adapter
from adversarial_testing.adapters.tci.contract import ResultInvalid
from adversarial_testing.adapters.tci.process import TransientProcessResult
from adversarial_testing.adapters.tci.real_time import (
    RealTimeRequest,
    build_identity,
    validate_request_bytes,
    validate_result,
)

ROOT = Path(__file__).resolve().parents[2]
_CONTRACT_SPEC = importlib.util.spec_from_file_location(
    "_rt_contract_fixtures", ROOT / "tests" / "tci" / "test_real_time_contract.py"
)
assert _CONTRACT_SPEC is not None and _CONTRACT_SPEC.loader is not None
contract_fixtures = importlib.util.module_from_spec(_CONTRACT_SPEC)
_CONTRACT_SPEC.loader.exec_module(contract_fixtures)

EXECUTABLE = PureWindowsPath("C:/ATS/bin/tci_real_time_bridge.exe")
SID_BYTES = b"\x01\x02\x03\x04appcontainer-sid"
ISOLATION_ESTABLISHED = {
    "policy": "appcontainer-zero-capabilities-job-v1",
    "network_policy": "appcontainer-zero-capabilities-v1",
    "status": "established",
    "appcontainer_sid_digest": hashlib.sha256(SID_BYTES).hexdigest(),
    "capability_count": 0,
    "job_kill_on_close": True,
    "active_process_limit": 1,
    "breakaway_denied": True,
    "child_assigned_before_resume": True,
}


def plain(value: Any) -> Any:
    """Detach a deep-frozen contract value into plain JSON structures for comparison."""
    if isinstance(value, Mapping):
        return {key: plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(item) for item in value]
    return value


def as_text(value: Any) -> str:
    return json.dumps(plain(value))


def served_request(mutate: Any = None) -> RealTimeRequest:
    document = contract_fixtures.request_document()
    if mutate is not None:
        mutate(document)
    return validate_request_bytes(json.dumps(document).encode())


def child_document(**overrides: Any) -> dict[str, Any]:
    document = {
        "contract_version": real_time.CHILD_CONTRACT_VERSION,
        "run": contract_fixtures._run(),
        "evidence": contract_fixtures._evidence(),
    }
    document.update(overrides)
    return document


def child_bytes(document: dict[str, Any] | None = None) -> bytes:
    return json.dumps(child_document() if document is None else document).encode()


@dataclass
class FakeAppContainer:
    name: str
    sid_bytes: bytes = SID_BYTES


@dataclass
class FakeHost:
    """Deterministic injected host doubles. Nothing here launches a process."""

    digest: str = ""
    static_policy: bool = True
    loopback: bool = False
    job_policy: bool = True
    profile_exists: bool = False
    cleanup_ok: bool = True
    fail_stage: str | None = None
    sid_bytes: bytes | None = SID_BYTES
    result: TransientProcessResult = field(
        default_factory=lambda: TransientProcessResult(0, child_bytes(), b"", 10)
    )
    calls: list[str] = field(default_factory=list)

    def _call(self, name: str) -> None:
        self.calls.append(name)
        if self.fail_stage == name:
            raise OSError("host-specific detail must not escape")

    def executable_sha256(self, path: PureWindowsPath) -> str:
        self._call("executable_sha256")
        return self.digest

    def verify_static_runtime_policy(self, path: PureWindowsPath) -> bool:
        self._call("verify_static_runtime_policy")
        return self.static_policy

    def create_empty_sandbox(self) -> object:
        self._call("create_empty_sandbox")
        return object()

    def appcontainer_profile_exists(self, name: str) -> bool:
        self._call("appcontainer_profile_exists")
        return self.profile_exists

    def create_zero_capability_appcontainer(self, name: str) -> object:
        self._call("create_zero_capability_appcontainer")
        if self.sid_bytes is None:
            return object()
        return FakeAppContainer(name=name, sid_bytes=self.sid_bytes)

    def has_loopback_exemption(self, appcontainer: object) -> bool:
        self._call("has_loopback_exemption")
        return self.loopback

    def create_suspended_process(
        self,
        executable: PureWindowsPath,
        stdin: bytes,
        environment: tuple[tuple[str, str], ...],
        sandbox: object,
        appcontainer: object,
    ) -> object:
        self._call("create_suspended_process")
        self.stdin_seen = stdin
        self.environment_seen = environment
        self.executable_seen = executable
        return object()

    def assign_constrained_job(self, process: object) -> object:
        self._call("assign_constrained_job")
        return object()

    def verify_constrained_job(self, job: object) -> bool:
        self._call("verify_constrained_job")
        return self.job_policy

    def resume_and_drain(
        self,
        process: object,
        job: object,
        limits: Any,
        cancellation_requested: bool,
    ) -> TransientProcessResult:
        self._call("resume_and_drain")
        self.limits_seen = limits
        self.cancellation_seen = cancellation_requested
        return self.result

    def terminate_process_tree(self, job: object) -> None:
        self._call("terminate_process_tree")

    def cleanup(
        self,
        process: object | None,
        job: object | None,
        sandbox: object | None,
        appcontainer: object | None,
        appcontainer_name: str,
    ) -> bool:
        self._call("cleanup")
        self.appcontainer_name_seen = appcontainer_name
        return self.cleanup_ok


def make_host(request: RealTimeRequest, **overrides: Any) -> FakeHost:
    fields: dict[str, Any] = {
        "digest": request.data["executable"]["executable_digest"],
        **overrides,
    }
    return FakeHost(**fields)


def run_with(request: RealTimeRequest, host: FakeHost, **kwargs: Any) -> tuple[Any, Any]:
    runner = adapter.RealTimeProcessRunner(
        adapter.RealTimeHostConfiguration(executable=EXECUTABLE, operations=host)
    )
    return runner.serve_once(request, **kwargs)


def facts(result: Any) -> dict[str, Any]:
    return {
        "disposition": result.data["process_disposition"],
        "termination": result.data["process"]["termination"],
        "exit_code": result.data["process"]["exit_code"],
        "started": result.data["process"]["started"],
        "status": result.data["process"]["isolation"]["status"],
        "completeness": result.data["evidence_completeness"],
    }


# ---------------------------------------------------------------------------
# Injected configuration boundary
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "path",
    [
        "ats/bin/tci_real_time_bridge.exe",
        PureWindowsPath("C:/"),
        PureWindowsPath("C:/ATS/bin/bridge.txt"),
        PureWindowsPath("C:/ATS/../bin/tci_real_time_bridge.exe"),
        PureWindowsPath("C:/ATS/bin/con.exe"),
        PureWindowsPath("/ATS/bin/tci_real_time_bridge.exe"),
    ],
)
def test_configuration_accepts_only_an_absolute_windows_image_path(path: Any) -> None:
    with pytest.raises(adapter.RealTimeHostError) as error:
        adapter.RealTimeHostConfiguration(executable=path, operations=FakeHost(digest="a" * 64))
    assert str(error.value) == "executable_path_invalid"


def test_configuration_requires_the_full_host_operation_surface() -> None:
    class Partial:
        def executable_sha256(self, path: PureWindowsPath) -> str:
            return "a" * 64

    with pytest.raises(adapter.RealTimeHostError) as error:
        adapter.RealTimeHostConfiguration(
            executable=EXECUTABLE, operations=Partial()  # type: ignore[arg-type]
        )
    assert str(error.value) == "host_operations_incomplete"


def test_configuration_never_derives_the_image_from_the_request() -> None:
    request = served_request()
    host = make_host(request)
    configuration = adapter.RealTimeHostConfiguration(executable=EXECUTABLE, operations=host)
    assert configuration.executable == EXECUTABLE
    assert "executable_path" not in as_text(request.data)
    assert "tci_real_time_bridge" not in as_text(request.data)


def test_runner_rejects_a_non_request_and_a_non_boolean_cancellation() -> None:
    request = served_request()
    runner = adapter.RealTimeProcessRunner(
        adapter.RealTimeHostConfiguration(executable=EXECUTABLE, operations=make_host(request))
    )
    with pytest.raises(adapter.RealTimeHostError):
        runner.serve_once(object())  # type: ignore[arg-type]
    with pytest.raises(adapter.RealTimeHostError):
        runner.serve_once(request, cancellation_requested="yes")  # type: ignore[arg-type]
    with pytest.raises(adapter.RealTimeHostError):
        adapter.RealTimeProcessRunner(object())  # type: ignore[arg-type]


def test_launch_spec_binds_only_the_request_identity_and_the_host_path() -> None:
    request = served_request()
    spec = adapter.launch_spec_for(request, EXECUTABLE)
    assert spec.executable == EXECUTABLE
    assert spec.executable_sha256 == request.data["executable"]["executable_digest"]
    assert spec.build_id == request.data["build"]["build_id"]
    assert spec.appcontainer_name == f"ats-tci-{request.digest[:32]}"
    assert spec.environment == adapter.CHILD_ENVIRONMENT_VALUES
    assert adapter.limits_for(request).timeout_ms == request.data["process"]["timeout_ms"]


# ---------------------------------------------------------------------------
# Identity and policy checks before the child is created
# ---------------------------------------------------------------------------


def test_matching_bytes_launch_and_digest_drift_never_creates_a_process() -> None:
    request = served_request()
    good = make_host(request)
    envelope, _ = run_with(request, good)
    assert envelope.disposition == "exited"
    assert good.executable_seen == EXECUTABLE

    drifted = make_host(request)
    drifted.digest = "f" * 64
    envelope, _ = run_with(request, drifted)
    assert facts(envelope) == {
        "disposition": "launch_failed",
        "termination": "launch_failed",
        "exit_code": None,
        "started": False,
        "status": "not_attempted",
        "completeness": "unavailable",
    }
    assert "create_suspended_process" not in drifted.calls
    assert "executable_identity" in envelope.data["diagnostics"]["codes"]


def test_a_pre_existing_appcontainer_profile_is_a_launch_failure() -> None:
    request = served_request()
    host = make_host(request, profile_exists=True)
    envelope, _ = run_with(request, host)
    assert envelope.disposition == "launch_failed"
    assert envelope.data["process"]["isolation"]["status"] == "not_attempted"
    assert "create_suspended_process" not in host.calls
    assert "appcontainer_exists" in envelope.data["diagnostics"]["codes"]


def test_a_loopback_exemption_is_a_launch_failure() -> None:
    request = served_request()
    host = make_host(request, loopback=True)
    envelope, _ = run_with(request, host)
    assert envelope.disposition == "launch_failed"
    assert "resume_and_drain" not in host.calls
    assert "loopback_exemption" in envelope.data["diagnostics"]["codes"]


def test_a_static_runtime_policy_refusal_is_a_launch_failure() -> None:
    request = served_request()
    host = make_host(request, static_policy=False)
    envelope, _ = run_with(request, host)
    assert envelope.disposition == "launch_failed"
    assert "create_empty_sandbox" not in host.calls
    assert "executable_policy" in envelope.data["diagnostics"]["codes"]


def test_an_unverified_job_policy_never_resumes_the_child() -> None:
    request = served_request()
    host = make_host(request, job_policy=False)
    envelope, _ = run_with(request, host)
    assert envelope.disposition == "launch_failed"
    assert envelope.data["process"]["isolation"]["status"] == "failed"
    assert "resume_and_drain" not in host.calls
    assert "job_policy" in envelope.data["diagnostics"]["codes"]


def test_an_appcontainer_without_a_readable_sid_never_resumes_the_child() -> None:
    request = served_request()
    host = make_host(request, sid_bytes=None)
    envelope, _ = run_with(request, host)
    assert envelope.disposition == "launch_failed"
    assert "resume_and_drain" not in host.calls
    assert "appcontainer_identity" in envelope.data["diagnostics"]["codes"]


@pytest.mark.parametrize(
    "stage",
    [
        "executable_sha256",
        "verify_static_runtime_policy",
        "appcontainer_profile_exists",
        "create_empty_sandbox",
        "create_zero_capability_appcontainer",
        "create_suspended_process",
        "assign_constrained_job",
        "resume_and_drain",
    ],
)
def test_a_platform_failure_at_any_acquisition_is_bounded(stage: str) -> None:
    request = served_request()
    host = make_host(request, fail_stage=stage)
    envelope, outcome = run_with(request, host)
    assert envelope.data["process_disposition"] == "launch_failed"
    assert envelope.data["process"]["started"] is False
    assert envelope.data["process"]["stdout"]["byte_count"] == 0
    assert set(outcome.diagnostics) <= adapter.DISPOSITION_CODES
    assert "C:" not in as_text(envelope.data)
    assert "OSError" not in as_text(envelope.data)


# ---------------------------------------------------------------------------
# The integrated isolation sequence
# ---------------------------------------------------------------------------


def test_launch_uses_the_exact_isolation_order_and_closed_environment() -> None:
    request = served_request()
    host = make_host(request, result=TransientProcessResult(0, child_bytes(), b"", 12))
    envelope, outcome = run_with(request, host)
    assert host.calls == [
        "executable_sha256",
        "verify_static_runtime_policy",
        "appcontainer_profile_exists",
        "create_empty_sandbox",
        "create_zero_capability_appcontainer",
        "has_loopback_exemption",
        "create_suspended_process",
        "assign_constrained_job",
        "verify_constrained_job",
        "resume_and_drain",
        "cleanup",
    ]
    assert host.stdin_seen == request.canonical
    assert host.environment_seen == adapter.CHILD_ENVIRONMENT_VALUES
    assert [name for name, _ in host.environment_seen] == ["SYSTEMROOT", "WINDIR"]
    assert host.appcontainer_name_seen == f"ats-tci-{request.digest[:32]}"
    assert host.limits_seen.timeout_ms == request.data["process"]["timeout_ms"]
    assert host.limits_seen.stdout_bytes == request.data["process"]["max_stdout_bytes"]
    assert host.limits_seen.stderr_bytes == request.data["process"]["max_stderr_bytes"]
    assert host.limits_seen.stdin_bytes == request.data["process"]["max_stdin_bytes"]
    assert host.cancellation_seen is False
    assert outcome.elapsed_ms == 12
    assert plain(envelope.data["process"]["isolation"]) == ISOLATION_ESTABLISHED


def test_the_appcontainer_name_is_a_pure_function_of_the_request_digest() -> None:
    request = served_request()
    assert adapter.appcontainer_name_for(request) == f"ats-tci-{request.digest[:32]}"
    assert adapter.appcontainer_name_for(request) == adapter.appcontainer_name_for(request)
    other = served_request(lambda doc: doc["measurement"].__setitem__("seed", 8))
    assert adapter.appcontainer_name_for(other) != adapter.appcontainer_name_for(request)


def test_cancellation_is_forwarded_and_closes_as_cancelled() -> None:
    request = served_request()
    host = make_host(
        request,
        result=TransientProcessResult(None, child_bytes(), b"", 30, cancelled=True),
    )
    envelope, _ = run_with(request, host, cancellation_requested=True)
    assert host.cancellation_seen is True
    assert host.calls[-2] == "terminate_process_tree"
    assert facts(envelope) == {
        "disposition": "cancelled",
        "termination": "cancel_kill",
        "exit_code": None,
        "started": True,
        "status": "established",
        "completeness": "unavailable",
    }
    assert "run" not in envelope.data
    assert "cancelled" in envelope.data["diagnostics"]["codes"]


def test_a_timeout_closes_as_timed_out_with_no_run() -> None:
    request = served_request()
    host = make_host(
        request,
        result=TransientProcessResult(None, child_bytes(), b"", 30, timed_out=True),
    )
    envelope, _ = run_with(request, host)
    assert facts(envelope) == {
        "disposition": "timed_out",
        "termination": "timeout_kill",
        "exit_code": None,
        "started": True,
        "status": "established",
        "completeness": "unavailable",
    }
    assert "run" not in envelope.data
    assert "timeout" in envelope.data["diagnostics"]["codes"]


def test_a_stdout_overflow_closes_as_output_limit_exceeded() -> None:
    request = served_request()
    host = make_host(
        request,
        result=TransientProcessResult(None, b"x" * 4096, b"", 5, stdout_limit_exceeded=True),
    )
    envelope, _ = run_with(request, host)
    assert facts(envelope) == {
        "disposition": "output_limit_exceeded",
        "termination": "output_kill",
        "exit_code": None,
        "started": True,
        "status": "established",
        "completeness": "unavailable",
    }
    assert envelope.data["process"]["stdout"]["complete"] is False
    assert envelope.data["process"]["stdout"]["parsed"] is False
    assert envelope.data["process"]["stdout"]["byte_count"] == 4096


def test_a_stderr_overflow_closes_as_output_limit_exceeded() -> None:
    request = served_request()
    host = make_host(
        request,
        result=TransientProcessResult(None, child_bytes(), b"y" * 64, 5, stderr_limit_exceeded=True),
    )
    envelope, _ = run_with(request, host)
    assert envelope.data["process_disposition"] == "output_limit_exceeded"
    assert envelope.data["process"]["termination"] == "output_kill"


# ---------------------------------------------------------------------------
# Successful wrapping
# ---------------------------------------------------------------------------


def test_a_zero_exit_child_is_wrapped_verbatim_and_validated() -> None:
    request = served_request()
    document = child_document()
    payload = child_bytes(document)
    host = make_host(request, result=TransientProcessResult(0, payload, b"", 44))
    envelope, outcome = run_with(request, host)
    assert facts(envelope) == {
        "disposition": "exited",
        "termination": "normal_exit",
        "exit_code": 0,
        "started": True,
        "status": "established",
        "completeness": "complete",
    }
    assert plain(envelope.data["run"]) == document["run"]
    assert plain(envelope.data["evidence"]) == document["evidence"]
    assert plain(envelope.data["identity"]) == build_identity(request.data)
    assert envelope.data["identity_status"] == "request_bound"
    assert envelope.data["process"]["stdout"]["digest"] == hashlib.sha256(payload).hexdigest()
    assert envelope.data["process"]["stdout"]["byte_count"] == len(payload)
    assert envelope.data["process"]["stdout"]["parsed"] is True
    assert plain(envelope.data["diagnostics"]) == {"codes": [], "truncated": False}
    assert outcome.disposition == "exited"
    assert outcome.exit_code == 0
    assert outcome.diagnostics == ()


def test_the_child_measurements_are_never_interpreted() -> None:
    request = served_request()
    document = child_document()
    document["run"]["p99_controller_lateness_ns"] = 9_999_999_999
    document["run"]["maximum_controller_lateness_ns"] = 9_999_999_999
    document["evidence"]["capture"] = {"input_complete": False, "control_complete": False}
    document["run"]["dropped_control_telemetry_count"] = 1
    host = make_host(
        request, result=TransientProcessResult(0, child_bytes(document), b"", 9)
    )
    envelope, _ = run_with(request, host)
    assert plain(envelope.data["run"]) == document["run"]
    assert plain(envelope.data["evidence"]) == document["evidence"]
    assert envelope.data["evidence_completeness"] == "incomplete"
    assert set(envelope.data["diagnostics"]["codes"]) <= adapter.DISPOSITION_CODES


def test_incomplete_capture_without_reported_loss_still_wraps_as_incomplete() -> None:
    request = served_request()
    document = child_document()
    document["evidence"]["capture"] = {"input_complete": True, "control_complete": False}
    host = make_host(
        request, result=TransientProcessResult(0, child_bytes(document), b"", 9)
    )
    envelope, _ = run_with(request, host)
    assert envelope.data["evidence_completeness"] == "incomplete"


@pytest.mark.parametrize(
    "stdout",
    [
        b"",
        b"not json",
        b"[1, 2, 3]",
        b'"a string"',
        b"null",
        b'{"contract_version": "tci-rt-child/1.0", "run": {}, "evidence": {}} trailing',
        b'{"contract_version": "tci-rt-child/1.0", "run": {}, "evidence": {}}\n{"a": 1}',
        b'{"contract_version": "tci-rt-child/1.0", "run": {}}',
        b'{"contract_version": "other/1", "run": {}, "evidence": {"capture": {}}}',
        b'{"contract_version": "tci-rt-child/1.0", "run": {}, "evidence": {"capture": {}}, "x": 1}',
        b'{"contract_version": "tci-rt-child/1.0", "run": {}, "evidence": 7}',
        b'{"contract_version": "tci-rt-child/1.0", "run": {"nan": float("nan")}}',
    ],
)
def test_malformed_child_output_never_becomes_a_run(stdout: bytes) -> None:
    request = served_request()
    host = make_host(request, result=TransientProcessResult(0, stdout, b"", 7))
    envelope, outcome = run_with(request, host)
    assert envelope.data["process_disposition"] == "adapter_failure"
    assert envelope.data["process"]["termination"] == "adapter_failure"
    assert envelope.data["process"]["exit_code"] is None
    assert envelope.data["process"]["stdout"]["parsed"] is False
    assert "run" not in envelope.data
    assert "evidence" not in envelope.data
    assert envelope.data["evidence_completeness"] == "unavailable"
    assert set(outcome.diagnostics) & {
        "adapter_failure",
        "child_transport_invalid",
        "child_document_invalid",
    }
    assert set(outcome.diagnostics) <= adapter.DISPOSITION_CODES


def test_a_semantically_drifted_child_is_rejected_without_leaking_child_text() -> None:
    request = served_request()
    document = child_document()
    document["run"]["outcome"] = "C:/Users/operator/secret"
    host = make_host(
        request, result=TransientProcessResult(0, child_bytes(document), b"", 7)
    )
    envelope, _ = run_with(request, host)
    assert envelope.data["process_disposition"] == "adapter_failure"
    assert "run" not in envelope.data
    assert "operator" not in as_text(envelope.data)
    assert "child_document_invalid" in envelope.data["diagnostics"]["codes"]


def test_a_nonzero_exit_carries_no_run_and_no_evidence() -> None:
    request = served_request()
    host = make_host(request, result=TransientProcessResult(3, child_bytes(), b"boom", 8))
    envelope, outcome = run_with(request, host)
    assert facts(envelope) == {
        "disposition": "adapter_failure",
        "termination": "adapter_failure",
        "exit_code": None,
        "started": True,
        "status": "established",
        "completeness": "unavailable",
    }
    assert "run" not in envelope.data
    assert "nonzero_exit" in envelope.data["diagnostics"]["codes"]
    assert outcome.exit_code is None


# ---------------------------------------------------------------------------
# Stderr retention
# ---------------------------------------------------------------------------


def test_stderr_is_scrubbed_and_never_retained_verbatim() -> None:
    request = served_request()
    noisy = b"C:\\Users\\operator\\app.exe failed password=hunter2\n"
    host = make_host(request, result=TransientProcessResult(3, b"{}", noisy, 8))
    envelope, _ = run_with(request, host)
    record = envelope.data["process"]["stderr"]
    retained = as_text(envelope.data)
    assert record["redaction_profile"] == "ats-host-secrets-v1"
    assert record["redacted_byte_count"] < len(noisy)
    assert record["source_truncated"] is False
    assert record["retention_truncated"] is False
    assert "hunter2" not in retained
    assert "operator" not in retained


def test_an_oversized_stderr_reports_source_truncation() -> None:
    request = served_request()
    host = make_host(request, result=TransientProcessResult(3, b"{}", b"e" * 20_000, 8))
    envelope, _ = run_with(request, host)
    record = envelope.data["process"]["stderr"]
    assert record["source_truncated"] is True
    assert record["retention_truncated"] is False
    assert record["redacted_byte_count"] <= 16_384


def test_invalid_utf8_stderr_reports_source_truncation() -> None:
    request = served_request()
    host = make_host(request, result=TransientProcessResult(3, b"{}", b"\xff\xfe\x00binary", 8))
    envelope, _ = run_with(request, host)
    record = envelope.data["process"]["stderr"]
    assert record["source_truncated"] is True
    assert record["retention_truncated"] is False


# ---------------------------------------------------------------------------
# Cleanup
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "overrides",
    [
        {},
        {"job_policy": False},
        {"loopback": True},
        {"sid_bytes": None},
        {"result": TransientProcessResult(None, b"", b"", 30, timed_out=True)},
        {"result": TransientProcessResult(None, b"", b"", 30, cancelled=True)},
        {"result": TransientProcessResult(None, b"", b"", 3, stdout_limit_exceeded=True)},
        {"result": TransientProcessResult(4, b"", b"", 3)},
        {"result": TransientProcessResult(0, b"nonsense", b"", 3)},
    ],
)
def test_cleanup_runs_on_every_path(overrides: dict[str, Any]) -> None:
    request = served_request()
    host = make_host(request, **overrides)
    run_with(request, host)
    assert host.calls[-1] == "cleanup"


@pytest.mark.parametrize(
    "overrides",
    [
        {"profile_exists": True},
        {"static_policy": False},
        {"digest": "0" * 64},
        {"fail_stage": "executable_sha256"},
        {"fail_stage": "verify_static_runtime_policy"},
        {"fail_stage": "appcontainer_profile_exists"},
        {"fail_stage": "create_empty_sandbox"},
    ],
)
def test_nothing_is_cleaned_when_nothing_was_acquired(overrides: dict[str, Any]) -> None:
    request = served_request()
    host = make_host(request, **overrides)
    envelope, _ = run_with(request, host)
    assert "cleanup" not in host.calls
    assert "create_suspended_process" not in host.calls
    assert envelope.data["process"]["started"] is False


def test_a_cleanup_failure_stays_visible_after_a_successful_child_exit() -> None:
    request = served_request()
    host = make_host(
        request,
        cleanup_ok=False,
        result=TransientProcessResult(0, child_bytes(), b"", 11),
    )
    envelope, outcome = run_with(request, host)
    assert envelope.data["process_disposition"] == "adapter_failure"
    assert envelope.data["process"]["termination"] == "adapter_failure"
    assert envelope.data["process"]["started"] is True
    assert "cleanup_failure" in envelope.data["diagnostics"]["codes"]
    assert "run" not in envelope.data
    assert outcome.disposition == "adapter_failure"


def test_a_cleanup_failure_after_a_launch_failure_still_reports_launch_failed() -> None:
    request = served_request()
    host = make_host(request, cleanup_ok=False, loopback=True)
    envelope, _ = run_with(request, host)
    assert envelope.data["process_disposition"] == "launch_failed"
    assert envelope.data["process"]["started"] is False
    assert "cleanup_failure" in envelope.data["diagnostics"]["codes"]


def test_a_cleanup_exception_is_bounded() -> None:
    request = served_request()
    host = make_host(request, fail_stage="cleanup")
    envelope, _ = run_with(request, host)
    assert envelope.data["process_disposition"] == "adapter_failure"
    assert envelope.data["process"]["started"] is True
    assert "run" not in envelope.data
    assert "cleanup_failure" in envelope.data["diagnostics"]["codes"]
    assert set(envelope.data["diagnostics"]["codes"]) <= adapter.DISPOSITION_CODES
    assert "OSError" not in as_text(envelope.data)


# ---------------------------------------------------------------------------
# One run, one closed disposition
# ---------------------------------------------------------------------------


def test_the_adapter_launches_exactly_once_and_never_retries() -> None:
    request = served_request()
    host = make_host(request, result=TransientProcessResult(1, b"{}", b"", 4))
    run_with(request, host)
    assert host.calls.count("create_suspended_process") == 1
    assert host.calls.count("resume_and_drain") == 1
    assert host.calls.count("cleanup") == 1
    assert host.calls.count("terminate_process_tree") == 0


def test_no_disposition_outside_the_closed_set_is_reachable() -> None:
    request = served_request()
    seen = set()
    for overrides in _all_overrides():
        host = make_host(request, **overrides)
        envelope, _ = run_with(request, host)
        seen.add(envelope.data["process_disposition"])
    assert seen <= set(adapter.DISPOSITIONS)
    assert {"exited", "launch_failed", "timed_out", "cancelled"} <= seen


def test_every_envelope_is_valid_against_the_request_it_served() -> None:
    request = served_request()
    for overrides in _all_overrides():
        host = make_host(request, **overrides)
        envelope, _ = run_with(request, host)
        validate_result(plain(envelope.data), request.data)


def _all_overrides() -> list[dict[str, Any]]:
    return [
        {},
        {"profile_exists": True},
        {"loopback": True},
        {"static_policy": False},
        {"job_policy": False},
        {"cleanup_ok": False},
        {"digest": "0" * 64},
        {"sid_bytes": None},
        {"fail_stage": "create_zero_capability_appcontainer"},
        {"result": TransientProcessResult(None, b"", b"", 30, timed_out=True)},
        {"result": TransientProcessResult(None, b"", b"", 30, cancelled=True)},
        {"result": TransientProcessResult(None, b"", b"", 3, stdout_limit_exceeded=True)},
        {"result": TransientProcessResult(None, b"", b"", 3, stderr_limit_exceeded=True)},
        {"result": TransientProcessResult(9, b"{}", b"", 3)},
        {"result": TransientProcessResult(0, b"nonsense", b"", 3)},
        {"result": TransientProcessResult(0, child_bytes(), b"", 3)},
    ]


def test_build_result_envelope_refuses_incoherent_arguments() -> None:
    request = served_request()
    with pytest.raises(adapter.RealTimeHostError):
        adapter.build_result_envelope(
            request,
            disposition="exited",
            exit_code=0,
            stdout=b"",
            parsed=True,
            stderr_retained=b"",
            isolation_status="established",
            appcontainer_sid_digest="e" * 64,
            child=None,
            diagnostic_codes=(),
        )
    with pytest.raises(ResultInvalid):
        adapter.build_result_envelope(
            request,
            disposition="exited",
            exit_code=0,
            stdout=b"",
            parsed=True,
            stderr_retained=b"",
            isolation_status="not_attempted",
            appcontainer_sid_digest=None,
            child=child_document(),
            diagnostic_codes=(),
        )
    built = adapter.build_result_envelope(
        request,
        disposition="exited",
        exit_code=0,
        stdout=b"",
        parsed=True,
        stderr_retained=b"",
        isolation_status="established",
        appcontainer_sid_digest="e" * 64,
        child=child_document(),
        diagnostic_codes=(),
    )
    assert built.data["process_disposition"] == "exited"
    with pytest.raises(ResultInvalid):
        adapter.build_result_envelope(
            request,
            disposition="exited",
            exit_code=0,
            stdout=b"",
            parsed=True,
            stderr_retained=b"",
            isolation_status="established",
            appcontainer_sid_digest="e" * 64,
            child=child_document(run={"outcome": "not-an-outcome"}),
            diagnostic_codes=(),
        )


def test_build_result_envelope_never_promotes_a_rejected_request() -> None:
    request = served_request()
    with pytest.raises(adapter.RealTimeHostError):
        adapter.build_result_envelope(
            request,
            disposition="request_rejected",
            exit_code=None,
            stdout=b"",
            parsed=False,
            stderr_retained=b"",
            isolation_status="established",
            appcontainer_sid_digest="e" * 64,
            child=None,
            diagnostic_codes=("launch_configuration",),
        )


def test_outcome_rejects_unknown_dispositions_and_open_diagnostics() -> None:
    with pytest.raises(ValueError):
        adapter.RealTimeProcessOutcome("succeeded", 0, 1)
    with pytest.raises(ValueError):
        adapter.RealTimeProcessOutcome("exited", 0, 1, ("C:/ATS/bin/bridge.exe",))
    with pytest.raises(ValueError):
        adapter.RealTimeProcessOutcome("exited", 0, -1)
    with pytest.raises(ValueError):
        adapter.RealTimeProcessOutcome("exited", 0, True)
    with pytest.raises(ValueError):
        adapter.RealTimeProcessOutcome("exited", 0, 1, tuple(adapter.DISPOSITION_CODES) * 2)


def test_diagnostics_are_bounded_deduplicated_and_closed(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert len(adapter.DISPOSITION_CODES) <= adapter.MAX_DIAGNOSTIC_CODES
    codes = tuple(sorted(adapter.DISPOSITION_CODES)) * 3
    record = adapter._diagnostics(codes)
    assert record["codes"] == sorted(adapter.DISPOSITION_CODES)
    assert record["truncated"] is False
    assert len(set(record["codes"])) == len(record["codes"])
    monkeypatch.setattr(adapter, "MAX_DIAGNOSTIC_CODES", 4)
    capped = adapter._diagnostics(codes)
    assert len(capped["codes"]) == 4
    assert capped["truncated"] is True
    assert adapter._diagnostics(("not-a-code", "also-not")) == {
        "codes": [],
        "truncated": False,
    }


# ---------------------------------------------------------------------------
# Capability boundary
# ---------------------------------------------------------------------------


def test_the_adapter_exposes_no_forbidden_authority() -> None:
    forbidden = (
        "campaign",
        "sink",
        "oracle",
        "model",
        "provider",
        "cache",
        "patch",
        "accept",
        "integration",
        "network",
        "ros",
        "robot",
        "hardware",
        "retry",
        "fallback",
        "discover",
        "search",
        "which",
        "classify",
        "verdict",
        "publish",
        "finding",
        "performance",
    )
    surface = (
        set(adapter.__all__)
        | {name.lower() for name in dir(adapter.RealTimeProcessRunner)}
        | {name.lower() for name in dir(adapter.RealTimeHostConfiguration)}
        | {name.lower() for name in dir(adapter.RealTimeProcessOutcome)}
    )
    for name in sorted(surface):
        for marker in forbidden:
            assert marker not in name, f"{name}:{marker}"
    assert set(adapter.DISPOSITION_CODES).isdisjoint(
        {"retry", "fallback", "discover", "verdict", "accept", "finding"}
    )


def test_the_module_reads_no_ambient_state() -> None:
    source = Path(adapter.__file__).read_text(encoding="utf-8")
    for forbidden in (
        "os.environ",
        "os.getenv",
        "shutil.which",
        "subprocess",
        "socket",
        "urllib",
        "requests",
        "http.client",
        "glob(",
        "os.system",
        "threading",
        "tempfile",
        "time.sleep",
        "for attempt in",
        "while True",
        "range(2, ",
    ):
        assert forbidden not in source, forbidden
    tree = ast.parse(source)
    imported: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            imported.add(node.module.split(".")[0])
    assert imported <= {
        "__future__",
        "collections",
        "dataclasses",
        "hashlib",
        "pathlib",
        "typing",
    }


def test_the_adapter_reuses_the_integrated_boundary_and_adds_no_launch_path() -> None:
    source = inspect.getsource(adapter)
    assert "WindowsIsolationBoundary" in source
    boundary_methods = {
        name
        for name, member in inspect.getmembers(
            windows.WindowsIsolationBoundary, inspect.isfunction
        )
        if not name.startswith("_")
    }
    assert boundary_methods == {"execute"}
    runner_methods = {
        name
        for name, member in inspect.getmembers(
            adapter.RealTimeProcessRunner, inspect.isfunction
        )
        if not name.startswith("_")
    }
    assert runner_methods == {"serve_once"}
    assert "retry" not in source.lower()
    assert "fallback" not in source.lower()


def test_a_deep_copied_request_document_is_the_same_request() -> None:
    document = contract_fixtures.request_document()
    first = validate_request_bytes(json.dumps(document).encode())
    second = validate_request_bytes(json.dumps(copy.deepcopy(document)).encode())
    assert first.digest == second.digest
    assert adapter.appcontainer_name_for(first) == adapter.appcontainer_name_for(second)
