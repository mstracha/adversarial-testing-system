"""Production-isolated real-thread host adapter for the pinned TCI bridge.

This module is the TASK-025 boundary. It accepts exactly three things: one already validated
:class:`~adversarial_testing.adapters.tci.real_time.RealTimeRequest`, one explicit host-owned
executable path whose bytes the injected host proves match the request digest, and one injected
:class:`~adversarial_testing.adapters.tci.windows.WindowsOperations` implementation. It returns one
request-bound :class:`~adversarial_testing.adapters.tci.real_time.RealTimeResult`.

It adds no isolation policy of its own and forks none. The zero-capability AppContainer,
kill-on-close Job Object, active-process-one, no-breakaway, closed child environment, bounded
streams, timeout, scrubbed-stderr, and cleanup semantics are the ones already integrated in
:mod:`adversarial_testing.adapters.tci.windows` and
:mod:`adversarial_testing.adapters.tci.windows_native`. This module drives them through that single
:class:`~adversarial_testing.adapters.tci.windows.WindowsIsolationBoundary` sequence and wraps what
the sequence returns.

Three rules govern everything here.

*One run, one disposition.* The adapter runs at most once per request. It never retries, falls back,
discovers an ambient executable, or synthesizes a successful run. Every path -- normal exit, nonzero
exit, timeout, cancellation, malformed output, output overflow, isolation failure, and cleanup
failure -- resolves to exactly one closed disposition in :data:`DISPOSITIONS`, and the returned
envelope carries it.

*Nothing ambient.* The executable path and the injected operations come from the caller that owns the
host; the AppContainer name, the child environment, and the process budgets come from the request. No
environment variable, ``PATH`` entry, registry value, or working directory is consulted, and no
executable is ever searched for.

*No interpretation.* On a normal zero exit the child document is parsed once, checked with
:func:`~adversarial_testing.adapters.tci.real_time.child_document_semantic_errors`, and embedded
verbatim. No measurement is altered, rescaled, compared, or promoted into a finding.
"""

from __future__ import annotations

import hashlib
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import PureWindowsPath
from typing import Any, Final, cast

from .contract import (
    REDACTION_PROFILE,
    RequestRejected,
    ResultInvalid,
    ValidatedRequest,
    load_strict_json,
)
from .process import (
    LaunchSpec,
    ProcessLimits,
    TransientProcessResult,
)
from .real_time import (
    CHILD_MAX_BYTES,
    CONTRACT_VERSION,
    RealTimeRequest,
    RealTimeResult,
    build_identity,
    child_document_semantic_errors,
    validate_result,
)
from .windows import WindowsIsolationBoundary, WindowsOperations

__all__ = [
    "APPCONTAINER_NAME_PREFIX",
    "CHILD_ENVIRONMENT_VALUES",
    "DISPOSITIONS",
    "DISPOSITION_CODES",
    "MAX_DIAGNOSTIC_CODES",
    "TERMINATIONS",
    "RealTimeHostConfiguration",
    "RealTimeHostError",
    "RealTimeProcessOutcome",
    "RealTimeProcessRunner",
    "appcontainer_name_for",
    "build_result_envelope",
    "launch_spec_for",
    "limits_for",
]

#: The AppContainer profile prefix. It is the prefix the integrated Windows host layer already uses,
#: so the adapter can never select a differently scoped profile.
APPCONTAINER_NAME_PREFIX: Final[str] = "ats-tci-"

#: The closed process dispositions of the frozen result schema.
DISPOSITIONS: Final[tuple[str, ...]] = (
    "exited",
    "request_rejected",
    "launch_failed",
    "timed_out",
    "cancelled",
    "output_limit_exceeded",
    "adapter_failure",
)

#: The closed termination reasons of the frozen result schema.
TERMINATIONS: Final[tuple[str, ...]] = (
    "not_started",
    "launch_failed",
    "normal_exit",
    "nonzero_exit",
    "timeout_kill",
    "cancel_kill",
    "output_kill",
    "adapter_failure",
)

#: The closed diagnostic vocabulary. Every diagnostic the adapter can emit is one of these fixed
#: codes; no host text, path, credential, or stream content ever enters a diagnostic.
DISPOSITION_CODES: Final[frozenset[str]] = frozenset(
    {
        "adapter_failure",
        "appcontainer_exists",
        "appcontainer_identity",
        "build_identity",
        "cancelled",
        "child_document_invalid",
        "child_transport_invalid",
        "cleanup_failure",
        "executable_identity",
        "executable_path_invalid",
        "executable_policy",
        "host_operations_incomplete",
        "job_policy",
        "launch_configuration",
        "launch_failed",
        "loopback_exemption",
        "nonzero_exit",
        "output_limit_exceeded",
        "platform_failure",
        "request_build_identity",
        "request_executable_identity",
        "sandbox_identity",
        "stdin_limit",
        "stream_limit",
        "termination_failure",
        "timeout",
        "timeout_exceeds_request",
    }
)

#: The result schema caps ``diagnostics.codes`` at 32 unique members.
MAX_DIAGNOSTIC_CODES: Final[int] = 32

#: The frozen two-name child environment. The integrated host layer adds only the profile-local
#: directory it derives from the freshly created AppContainer profile; nothing ambient is forwarded.
CHILD_ENVIRONMENT_VALUES: Final[tuple[tuple[str, str], ...]] = (
    ("SYSTEMROOT", "C:\\Windows"),
    ("WINDIR", "C:\\Windows"),
)

_SOURCE_LIMIT_MARKER: Final[bytes] = b"[SOURCE_LIMIT_EXCEEDED]\n"
_INVALID_UTF8_MARKER: Final[bytes] = b"[INVALID_UTF8]\n"
_RETENTION_MARKER: Final[bytes] = b"\n[REDACTED_TRUNCATED]\n"

#: The one schema disposition each terminal condition resolves to. It is a total function of the
#: observed condition, so no path can choose a friendlier outcome. ``cleanup_failed`` and a nonzero
#: exit both land on ``adapter_failure`` because the frozen envelope admits no run or evidence
#: alongside either. A stream overflow that happened before the child was created is a launch
#: failure, not an output kill, because nothing was ever running to kill.
_DISPOSITION_BY_CAUSE: Final[Mapping[str, str]] = {
    "cancelled": "cancelled",
    "cleanup_failed": "adapter_failure",
    "completed": "exited",
    "launch_failed": "launch_failed",
    "nonzero_exit": "adapter_failure",
    "output_limit": "output_limit_exceeded",
    "timed_out": "timed_out",
}

#: The dispositions that assert a child actually ran. The adapter may only claim one of them when it
#: both resumed a child and proved the isolation boundary around it; anything else is a launch
#: failure, which is the only disposition the frozen envelope allows for a run it cannot attest.
_STARTED_DISPOSITIONS: Final[frozenset[str]] = frozenset(
    {
        "exited",
        "timed_out",
        "cancelled",
        "output_limit_exceeded",
        "adapter_failure",
    }
)

#: The termination reason each disposition implies, so one condition cannot pick two spellings.
_TERMINATION_BY_DISPOSITION: Final[Mapping[str, str]] = {
    "request_rejected": "not_started",
    "launch_failed": "launch_failed",
    "exited": "normal_exit",
    "timed_out": "timeout_kill",
    "cancelled": "cancel_kill",
    "output_limit_exceeded": "output_kill",
    "adapter_failure": "adapter_failure",
}

#: The operations a host must expose. Checked structurally because the integrated
#: :class:`WindowsOperations` protocol is intentionally not runtime-checkable.
_REQUIRED_OPERATIONS: Final[tuple[str, ...]] = (
    "appcontainer_profile_exists",
    "assign_constrained_job",
    "cleanup",
    "create_empty_sandbox",
    "create_suspended_process",
    "create_zero_capability_appcontainer",
    "executable_sha256",
    "has_loopback_exemption",
    "resume_and_drain",
    "terminate_process_tree",
    "verify_constrained_job",
    "verify_static_runtime_policy",
)


class RealTimeHostError(ValueError):
    """A request can never be served by this adapter. The message is always one bounded code."""

    def __init__(self, code: str) -> None:
        super().__init__(code)
        self.code = code


# ---------------------------------------------------------------------------
# Injected host configuration
# ---------------------------------------------------------------------------


#: The Windows reserved device names. A path member equal to one of these is a device, not a
#: host-owned image, and reparse-point style indirection through one is not resolvable here.
_RESERVED_DEVICE_NAMES: Final[frozenset[str]] = frozenset(
    {
        "CON", "PRN", "AUX", "NUL",
        *(f"COM{index}" for index in range(1, 10)),
        *(f"LPT{index}" for index in range(1, 10)),
    }
)


def _require_image_path(executable: PureWindowsPath) -> None:
    """Accept only a fully qualified, traversal-free, drive-qualified Windows image path.

    The path is never resolved, searched for, stat-ed, or opened here. It either has the shape of one
    absolute executable path the calling host owns, or the request can never be served. A drive root,
    a UNC or device prefix, a reserved device name, a traversal segment, or a missing ``.exe`` suffix
    each fails, because none of them names one host-owned image the caller controls.
    """
    if not isinstance(executable, PureWindowsPath):
        raise RealTimeHostError("executable_path_invalid")
    if not executable.drive or not executable.is_absolute():
        raise RealTimeHostError("executable_path_invalid")
    if ".." in executable.parts or len(executable.parts) < 3:
        raise RealTimeHostError("executable_path_invalid")
    if executable.suffix.lower() != ".exe":
        raise RealTimeHostError("executable_path_invalid")
    if any(part.split(".")[0].upper() in _RESERVED_DEVICE_NAMES for part in executable.parts[1:]):
        raise RealTimeHostError("executable_path_invalid")


@dataclass(frozen=True, slots=True)
class RealTimeHostConfiguration:
    """The explicit host-owned image path and the injected host operations for one runner.

    Both fields are supplied by the caller that owns the host. Nothing is resolved, searched for, or
    defaulted from ambient state, and neither field is derived from the request.
    """

    executable: PureWindowsPath
    operations: WindowsOperations

    def __post_init__(self) -> None:
        _require_image_path(self.executable)
        if not all(
            callable(getattr(self.operations, name, None)) for name in _REQUIRED_OPERATIONS
        ):
            raise RealTimeHostError("host_operations_incomplete")


class _HostFactRecorder:
    """Delegates every host call and records only the isolation facts an envelope must attest.

    The integrated host layer proves the AppContainer and Job Object facts but returns them inside
    its own process object, which the orchestration boundary does not surface. This recorder occupies
    the single seam the boundary is given, forwards each call unchanged, and keeps three facts: a
    profile was created, its read-back security identifier, and the job was read back constrained. It
    adds no operation, no capability, and no ordering of its own, and it retains no path or handle.
    """

    def __init__(self, operations: WindowsOperations) -> None:
        self._operations = operations
        self.calls: list[str] = []
        self.resumed = False
        self.failure_code: str | None = None
        self._profile_created = False
        self._job_verified = False
        self._sid_digest: str | None = None

    @property
    def isolation_status(self) -> str:
        """The one attestation the recorded facts support.

        ``established`` means a profile was created, its identity was read back, the job was read
        back constrained, and a child actually ran inside that boundary. ``failed`` means a profile
        was created but no child ever ran under the fully proven boundary, which is a fact about this
        run and is reported as such. ``not_attempted`` means no profile was ever created.
        """
        if (
            self._profile_created
            and self._job_verified
            and self._sid_digest is not None
            and self.resumed
        ):
            return "established"
        return "failed" if self._profile_created else "not_attempted"

    @property
    def sid_digest(self) -> str | None:
        return self._sid_digest

    def executable_sha256(self, path: PureWindowsPath) -> str:
        self.calls.append("executable_sha256")
        return self._operations.executable_sha256(path)

    def verify_static_runtime_policy(self, path: PureWindowsPath) -> bool:
        self.calls.append("verify_static_runtime_policy")
        return self._operations.verify_static_runtime_policy(path)

    def appcontainer_profile_exists(self, name: str) -> bool:
        self.calls.append("appcontainer_profile_exists")
        return self._operations.appcontainer_profile_exists(name)

    def create_empty_sandbox(self) -> object:
        self.calls.append("create_empty_sandbox")
        return self._operations.create_empty_sandbox()

    def create_zero_capability_appcontainer(self, name: str) -> object:
        self.calls.append("create_zero_capability_appcontainer")
        appcontainer = self._operations.create_zero_capability_appcontainer(name)
        # The profile exists from here on, whatever its identity turns out to be, so a later failure
        # still reports that a profile was created rather than claiming none was.
        self._profile_created = True
        sid_bytes = getattr(appcontainer, "sid_bytes", None)
        if not isinstance(sid_bytes, bytes) or not sid_bytes:
            # The boundary records an untyped platform failure for anything this seam raises, so the
            # bounded code is recorded here and read back by the adapter.
            self.failure_code = "appcontainer_identity"
            raise RealTimeHostError("appcontainer_identity")
        self._sid_digest = hashlib.sha256(sid_bytes).hexdigest()
        return appcontainer

    def has_loopback_exemption(self, appcontainer: object) -> bool:
        self.calls.append("has_loopback_exemption")
        return self._operations.has_loopback_exemption(appcontainer)

    def create_suspended_process(
        self,
        executable: PureWindowsPath,
        stdin: bytes,
        environment: tuple[tuple[str, str], ...],
        sandbox: object,
        appcontainer: object,
    ) -> object:
        self.calls.append("create_suspended_process")
        return self._operations.create_suspended_process(
            executable, stdin, environment, sandbox, appcontainer
        )

    def assign_constrained_job(self, process: object) -> object:
        self.calls.append("assign_constrained_job")
        return self._operations.assign_constrained_job(process)

    def verify_constrained_job(self, job: object) -> bool:
        self.calls.append("verify_constrained_job")
        verified = self._operations.verify_constrained_job(job)
        self._job_verified = self._job_verified or bool(verified)
        return verified

    def resume_and_drain(
        self,
        process: object,
        job: object,
        limits: ProcessLimits,
        cancellation_requested: bool,
    ) -> TransientProcessResult:
        self.calls.append("resume_and_drain")
        resumed = self._operations.resume_and_drain(process, job, limits, cancellation_requested)
        self.resumed = True
        return resumed

    def terminate_process_tree(self, job: object) -> None:
        self.calls.append("terminate_process_tree")
        self._operations.terminate_process_tree(job)

    def cleanup(
        self,
        process: object | None,
        job: object | None,
        sandbox: object | None,
        appcontainer: object | None,
        appcontainer_name: str,
    ) -> bool:
        self.calls.append("cleanup")
        return self._operations.cleanup(process, job, sandbox, appcontainer, appcontainer_name)


# ---------------------------------------------------------------------------
# Request-derived launch facts
# ---------------------------------------------------------------------------


def appcontainer_name_for(request: RealTimeRequest) -> str:
    """Name the one AppContainer profile for one request digest.

    The name is the integrated host layer's own form, so the adapter can never select a pre-existing
    or differently scoped profile.
    """
    return f"{APPCONTAINER_NAME_PREFIX}{request.digest[:32]}"


def limits_for(request: RealTimeRequest) -> ProcessLimits:
    """Project the request's closed process budgets onto the integrated process limits."""
    process = request.data["process"]
    return ProcessLimits(
        stdin_bytes=process["max_stdin_bytes"],
        stdout_bytes=process["max_stdout_bytes"],
        stderr_bytes=process["max_stderr_bytes"],
        timeout_ms=process["timeout_ms"],
    )


def launch_spec_for(request: RealTimeRequest, executable: PureWindowsPath) -> LaunchSpec:
    """Build the integrated launch specification from the request and the host path alone."""
    _require_image_path(executable)
    return LaunchSpec(
        executable=executable,
        executable_sha256=request.data["executable"]["executable_digest"],
        build_id=request.data["build"]["build_id"],
        appcontainer_name=appcontainer_name_for(request),
        environment=CHILD_ENVIRONMENT_VALUES,
    )


# ---------------------------------------------------------------------------
# Bounded process records
# ---------------------------------------------------------------------------


def _stdout_record(stdout: bytes, *, parsed: bool, complete: bool) -> dict[str, Any]:
    return {
        "digest": hashlib.sha256(stdout).hexdigest(),
        "byte_count": len(stdout),
        "complete": complete,
        "parsed": parsed,
    }


def _stderr_record(retained: bytes) -> dict[str, Any]:
    """Project the retained stderr onto the schema record, reading back the profile's markers.

    The integrated boundary already applied the frozen ``ats-host-secrets-v1`` profile, so the only
    facts left to record are the two truncation flags. They are read back from that profile's own
    fixed markers rather than re-derived, so a record can never claim more retention than it holds.
    """
    return {
        "redaction_profile": REDACTION_PROFILE,
        "redacted_digest": hashlib.sha256(retained).hexdigest(),
        "redacted_byte_count": len(retained),
        "source_truncated": retained in (_SOURCE_LIMIT_MARKER, _INVALID_UTF8_MARKER),
        "retention_truncated": retained.endswith(_RETENTION_MARKER),
    }


def _isolation_record(status: str, sid_digest: str | None) -> dict[str, Any]:
    """Project the recorded isolation facts onto the schema record.

    The record is closed and its constants are the schema's own. Only ``status`` and the profile
    digest vary, and they vary only together: an established profile carries a digest and the three
    enforcement facts, and a profile that never got fully established attests none of them, because
    an unproven fact is never reported as a proven one.
    """
    established = status == "established"
    return {
        "policy": "appcontainer-zero-capabilities-job-v1",
        "network_policy": "appcontainer-zero-capabilities-v1",
        "status": status,
        "appcontainer_sid_digest": sid_digest if established else None,
        "capability_count": 0,
        "job_kill_on_close": established,
        "active_process_limit": 1,
        "breakaway_denied": established,
        "child_assigned_before_resume": established,
    }


# ---------------------------------------------------------------------------
# Result envelope
# ---------------------------------------------------------------------------


def _diagnostics(codes: tuple[str, ...]) -> dict[str, Any]:
    """Close the diagnostic set: fixed vocabulary only, deduplicated, order-preserving, bounded."""
    unique = tuple(dict.fromkeys(code for code in codes if code in DISPOSITION_CODES))
    truncated = len(unique) > MAX_DIAGNOSTIC_CODES
    return {"codes": list(unique[:MAX_DIAGNOSTIC_CODES]), "truncated": truncated}


def _capture_complete(evidence: Mapping[str, Any]) -> bool:
    capture = evidence.get("capture")
    if not isinstance(capture, Mapping):
        return False
    return capture.get("input_complete") is True and capture.get("control_complete") is True


def _loss_reported(run: Mapping[str, Any]) -> bool:
    """Whether the child itself reported dropped telemetry. Values are not yet schema-checked."""
    for name in ("dropped_input_telemetry_count", "dropped_control_telemetry_count"):
        value = run.get(name)
        if isinstance(value, int) and not isinstance(value, bool) and value > 0:
            return True
    return False


def build_result_envelope(
    request: RealTimeRequest,
    *,
    disposition: str,
    exit_code: int | None,
    stdout: bytes,
    parsed: bool,
    stderr_retained: bytes,
    isolation_status: str,
    appcontainer_sid_digest: str | None,
    child: Mapping[str, Any] | None,
    diagnostic_codes: tuple[str, ...],
) -> RealTimeResult:
    """Assemble one envelope and validate it before it can be returned.

    ``child`` is embedded verbatim as ``run`` and ``evidence``; nothing here reads, reorders,
    rescales, or re-derives one of its members. Evidence completeness is the child's own claim:
    complete only when the child's capture flags both say complete and it reported no drop,
    incomplete when it claimed less than it counted, and unavailable whenever there is no child.

    The termination reason, the exit code, and the identity status all follow from the disposition
    alone, so no caller can pair a disposition with a friendlier process record.
    """
    if disposition not in DISPOSITIONS or isolation_status not in {
        "not_attempted",
        "failed",
        "established",
    }:
        raise RealTimeHostError("adapter_failure")
    if (disposition == "exited") != (child is not None):
        raise RealTimeHostError("adapter_failure")
    if disposition == "request_rejected" and isolation_status != "not_attempted":
        raise RealTimeHostError("adapter_failure")

    rejected = disposition == "request_rejected"
    envelope: dict[str, Any] = {
        "contract_version": CONTRACT_VERSION,
        "process_disposition": disposition,
        "identity_status": "unavailable" if rejected else "request_bound",
        "process": {
            "started": disposition not in {"request_rejected", "launch_failed"},
            "termination": _TERMINATION_BY_DISPOSITION[disposition],
            "exit_code": exit_code if disposition == "exited" else None,
            "stdout": _stdout_record(
                stdout,
                parsed=parsed,
                complete=disposition != "output_limit_exceeded",
            ),
            "stderr": _stderr_record(stderr_retained),
            "isolation": _isolation_record(isolation_status, appcontainer_sid_digest),
        },
        "evidence_completeness": "unavailable",
        "diagnostics": _diagnostics(diagnostic_codes),
    }
    if not rejected:
        envelope["identity"] = build_identity(request.data)
    if child is not None:
        run = child["run"]
        evidence = child["evidence"]
        envelope["run"] = dict(run)
        envelope["evidence"] = dict(evidence)
        complete = _capture_complete(evidence)
        loss = _loss_reported(run)
        envelope["evidence_completeness"] = (
            "complete" if complete and not loss else "incomplete"
        )
    try:
        validate_result(envelope, request.data)
    except ResultInvalid:
        raise
    except (TypeError, ValueError) as error:
        raise ResultInvalid("result_schema_invalid") from error
    # ``RealTimeResult`` binds the envelope to a plain request mapping; the validated request itself
    # stays deep-frozen and unmodified.
    return RealTimeResult(data=envelope, request=dict(request.data))


def _envelope_for_rejection(
    request: RealTimeRequest, codes: tuple[str, ...]
) -> RealTimeResult:
    """The one envelope a request rejection may produce: nothing started, nothing attempted."""
    return build_result_envelope(
        request,
        disposition="request_rejected",
        exit_code=None,
        stdout=b"",
        parsed=False,
        stderr_retained=b"",
        isolation_status="not_attempted",
        appcontainer_sid_digest=None,
        child=None,
        diagnostic_codes=codes,
    )


def _envelope_for(
    request: RealTimeRequest,
    *,
    disposition: str,
    exit_code: int | None,
    stdout: bytes,
    parsed: bool,
    stderr_retained: bytes,
    isolation_status: str,
    appcontainer_sid_digest: str | None,
    child: Mapping[str, Any] | None,
    diagnostic_codes: tuple[str, ...],
) -> RealTimeResult:
    """Build the envelope for what was observed, degrading a rejected child to a bounded failure.

    A child that passed the frozen structural checks can still contradict the frozen result
    schema or the request it served. Such a child is never returned, never repaired, and never
    described: it is dropped, and the run closes as one ``adapter_failure`` envelope whose only
    child-derived facts are the closed codes the schema and semantic checks reported.
    """
    try:
        return build_result_envelope(
            request,
            disposition=disposition,
            exit_code=exit_code,
            stdout=stdout,
            parsed=parsed,
            stderr_retained=stderr_retained,
            isolation_status=isolation_status,
            appcontainer_sid_digest=appcontainer_sid_digest,
            child=child,
            diagnostic_codes=diagnostic_codes,
        )
    except ResultInvalid:
        codes = list(diagnostic_codes)
        if child is not None:
            codes.append("child_document_invalid")
        return build_result_envelope(
            request,
            disposition="adapter_failure",
            exit_code=None,
            stdout=stdout,
            parsed=False,
            stderr_retained=stderr_retained,
            isolation_status=isolation_status,
            appcontainer_sid_digest=appcontainer_sid_digest,
            child=None,
            diagnostic_codes=tuple(codes),
        )


def _parse_child(stdout: bytes) -> tuple[Mapping[str, Any] | None, tuple[str, ...]]:
    """Parse exactly one bounded child object and apply the frozen semantic checks to it.

    A child that fails transport yields no document and the transport code; a child that fails the
    frozen structural checks yields no document and the document code. Only those two fixed names are
    ever emitted, so no child text, value, or path can reach a diagnostic.
    """
    try:
        document = load_strict_json(stdout, max_bytes=CHILD_MAX_BYTES)
    except (TypeError, ValueError):
        return None, ("child_transport_invalid",)
    if child_document_semantic_errors(document):
        return None, ("child_document_invalid",)
    return document, ()


# ---------------------------------------------------------------------------
# Observed run facts
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class RealTimeProcessOutcome:
    """What one adapter call observed, alongside the envelope it produced.

    The outcome carries the closed disposition, the exit code the child reported, the bounded
    diagnostic codes, and the elapsed wall time. It carries no stream content, no path, and no host
    text, and it grants no authority of any kind.
    """

    disposition: str
    exit_code: int | None
    elapsed_ms: int
    diagnostics: tuple[str, ...] = ()

    def __post_init__(self) -> None:
        if self.disposition not in DISPOSITIONS:
            raise ValueError("unknown real-thread disposition")
        if len(self.diagnostics) > MAX_DIAGNOSTIC_CODES or any(
            code not in DISPOSITION_CODES for code in self.diagnostics
        ):
            raise ValueError("real-thread diagnostics are not closed")
        if isinstance(self.elapsed_ms, bool) or not 0 <= self.elapsed_ms <= 2**63 - 1:
            raise ValueError("elapsed_ms is not bounded")


# ---------------------------------------------------------------------------
# The adapter
# ---------------------------------------------------------------------------


class RealTimeProcessRunner:
    """Serve one validated real-thread request once, under the integrated isolation policy.

    The runner holds no authority beyond that one call. It has no campaign, evidence sink, oracle,
    model, provider, cache, patch, finding-acceptance, integration, network, ROS2, robot, or hardware
    surface, and it exposes no path, command line, environment value, or stream content.
    """

    def __init__(self, configuration: RealTimeHostConfiguration) -> None:
        if not isinstance(configuration, RealTimeHostConfiguration):
            raise RealTimeHostError("host_operations_incomplete")
        self._configuration = configuration

    def serve_once(
        self, request: RealTimeRequest, *, cancellation_requested: bool = False
    ) -> tuple[RealTimeResult, RealTimeProcessOutcome]:
        """Serve one request exactly once, returning its validated envelope with its outcome.

        A request this host cannot serve produces a ``request_rejected`` envelope whose process never
        started and whose isolation was never attempted, without a single privileged host call. A
        served request produces exactly one disposition, and that disposition is never softened by a
        later attempt because there is never a later attempt.
        """
        if not isinstance(request, RealTimeRequest):
            raise RealTimeHostError("launch_configuration")
        if not isinstance(cancellation_requested, bool):
            raise RealTimeHostError("launch_configuration")
        try:
            spec = launch_spec_for(request, self._configuration.executable)
            limits = limits_for(request)
        except (RealTimeHostError, RequestRejected, ValueError):
            return self._rejected(request, ("launch_configuration",))
        if spec.executable_sha256 != request.data["executable"]["executable_digest"]:
            return self._rejected(request, ("executable_identity",))
        if spec.build_id != request.data["build"]["build_id"]:
            return self._rejected(request, ("build_identity",))
        if limits.timeout_ms != request.data["process"]["timeout_ms"]:
            return self._rejected(request, ("timeout_exceeds_request",))

        recorder = _HostFactRecorder(self._configuration.operations)
        boundary = WindowsIsolationBoundary(recorder)
        retained = boundary.execute(
            cast(ValidatedRequest, request),
            spec,
            limits=limits,
            cancellation_requested=cancellation_requested,
        )
        disposition = _DISPOSITION_BY_CAUSE.get(retained.disposition, "adapter_failure")
        isolation_status = recorder.isolation_status
        if disposition in _STARTED_DISPOSITIONS and not (
            recorder.resumed and isolation_status == "established"
        ):
            # The boundary reported a terminal condition for a child this adapter cannot show ever
            # ran under a proven boundary. That is a launch failure, and it is never reported as a
            # completed, killed, or failed run. The attestation still says what the host actually
            # reached, because a profile that was created stays a fact about this run.
            disposition = "launch_failed"
        stdout = b"" if disposition == "launch_failed" else bytes(retained.stdout)
        codes = [
            code
            for code in retained.diagnostics
            if code in DISPOSITION_CODES and code != "completed"
        ]
        if recorder.failure_code is not None and recorder.failure_code not in codes:
            codes.append(recorder.failure_code)

        child: Mapping[str, Any] | None = None
        parsed = False
        if disposition == "exited":
            child, child_codes = _parse_child(stdout)
            if child is None:
                disposition = "adapter_failure"
                codes.extend(child_codes)
            else:
                parsed = True

        if disposition == "adapter_failure" and retained.disposition == "nonzero_exit":
            codes.append("nonzero_exit")
        if retained.disposition == "cleanup_failed":
            # A run whose AppContainer cleanup the host could not complete is never wrapped as a
            # success: the failure stays visible and the child measurements stay unasserted, because
            # a profile, handle, or sandbox may still exist. A failure before the child was created
            # stays the launch failure it already is, with the cleanup failure recorded alongside it.
            codes.append("cleanup_failure")
            if recorder.resumed:
                disposition = "adapter_failure"
                child, parsed = None, False
        if not codes:
            codes.append(_TERMINATION_BY_DISPOSITION[disposition])

        envelope = _envelope_for(
            request,
            disposition=disposition,
            exit_code=retained.exit_code,
            stdout=stdout,
            parsed=parsed,
            stderr_retained=bytes(retained.stderr_redacted),
            isolation_status=recorder.isolation_status,
            appcontainer_sid_digest=recorder.sid_digest,
            child=child,
            diagnostic_codes=tuple(codes),
        )
        outcome = RealTimeProcessOutcome(
            disposition=envelope.disposition,
            exit_code=envelope.data["process"]["exit_code"],
            elapsed_ms=retained.elapsed_ms,
            diagnostics=tuple(envelope.data["diagnostics"]["codes"]),
        )
        return envelope, outcome

    def _rejected(
        self, request: RealTimeRequest, codes: tuple[str, ...]
    ) -> tuple[RealTimeResult, RealTimeProcessOutcome]:
        envelope = _envelope_for_rejection(request, codes)
        outcome = RealTimeProcessOutcome(
            disposition=envelope.disposition,
            exit_code=None,
            elapsed_ms=0,
            diagnostics=tuple(envelope.data["diagnostics"]["codes"]),
        )
        return envelope, outcome
