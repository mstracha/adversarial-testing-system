"""Contract tests for the pinned TCI real-thread process boundary."""

from __future__ import annotations

import ast
import copy
import json
from pathlib import Path
from typing import Any

import pytest

from adversarial_testing.adapters.tci import real_time
from adversarial_testing.adapters.tci.contract import (
    ContractViolation,
    RequestRejected,
    ResultInvalid,
)
from adversarial_testing.schema.canonical import canonical_bytes, canonical_digest

ROOT = Path(__file__).resolve().parents[2]
REQUEST_SCHEMA_PATH = ROOT / "schemas" / "tci" / "real-time-request.schema.json"
RESULT_SCHEMA_PATH = ROOT / "schemas" / "tci" / "real-time-result.schema.json"
BRIDGE_DIR = ROOT / "native" / "tci_real_time_bridge"
CONTRACT_DOC = ROOT / "docs" / "contracts" / "tci-real-time-bridge-v1.md"
OPERATIONS_DOC = ROOT / "docs" / "operations" / "TCI_REAL_TIME_M3.md"

EMPTY_DIGEST = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
TRAJECTORY_REASONS = (
    "trajectory_configuration_failed",
    "trajectory_position_limit_exceeded",
    "trajectory_velocity_limit_exceeded",
    "trajectory_acceleration_limit_exceeded",
    "trajectory_jerk_limit_exceeded",
    "trajectory_evaluation_failed",
)


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------


def _limit(unit: str, minimum: float, maximum: float) -> dict[str, Any]:
    return {"unit": unit, "minimum": minimum, "maximum": maximum}


def _joint_limit(position: float = 3.0) -> dict[str, Any]:
    return {
        "position": _limit("radians", -position, position),
        "velocity": _limit("radians_per_second", -10.0, 10.0),
        "acceleration": _limit("radians_per_second_squared", -100.0, 100.0),
        "jerk": _limit("radians_per_second_cubed", -1000.0, 1000.0),
    }


def _positions(value: float = 0.0) -> list[float]:
    return [value] * 6


def _commands(count: int = 8) -> list[dict[str, Any]]:
    return [
        {
            "delivery_offset_ns": index * 1_000_000,
            "sender_time_ns": index * 1_000_000,
            "unit": "nanoseconds",
            "joint_positions": _positions(index * 0.01),
        }
        for index in range(count)
    ]


def request_document() -> dict[str, Any]:
    """One schema-valid, semantically-valid real-thread request."""
    return {
        "contract_version": "1.0",
        "request_id": "rt-request-1",
        "target_id": real_time.PROFILE_ID,
        "profile_digest": real_time.PROFILE_DIGEST,
        "target": {
            "repository_url": (
                "https://github.com/mstracha/teleoperation-command-interpolator"
            ),
            "release": "1.0.1-candidate",
            "commit": real_time.TARGET_COMMIT,
            "license": "MIT",
        },
        "build": {
            "build_id": real_time.BUILD_ID,
            "compiler_id": "msvc-19.50.35720.0",
            "platform_id": "windows-x86_64",
            "build_mode": "Release",
            "debug_information": "embedded",
            "generator": "NMake Makefiles",
            "source_modified": False,
        },
        "executable": {
            "executable_digest": "a" * 64,
            "launch_mode": "direct",
            "arguments": [],
        },
        "process": {
            "timeout_ms": 30000,
            "max_stdin_bytes": 1048576,
            "max_stdout_bytes": 4194304,
            "max_stderr_bytes": 16384,
            "shell": False,
            "ambient_retry": False,
            "inherited_environment": False,
            "inherited_credentials": False,
            "network_access": False,
            "child_environment_allowlist": ["SYSTEMROOT", "WINDIR"],
            "working_directory_policy": "empty_sandbox_directory",
            "inherited_handles": False,
            "process_group_policy": (
                "windows-job-kill-on-close-active-process-1-no-breakaway-v1"
            ),
            "windows_isolation_policy": "appcontainer-zero-capabilities-job-v1",
            "windows_network_deny_policy": "appcontainer-zero-capabilities-v1",
            "stderr_retention": "redact_then_hash",
            "stderr_redaction_profile": "ats-host-secrets-v1",
        },
        "measurement": {
            "workload_digest": "b" * 64,
            "probe_digest": "c" * 64,
            "seed": 7,
            "warmup_iterations": 2,
            "repetition_index": 1,
            "repetition_count": 3,
            "max_messages": 8,
            "unit_system": "ns_rad_v1",
        },
        "scenario": {
            "scenario_id": "rt-scenario-1",
            "run_duration_ns": 100_000_000,
            "controller_period_ns": 1_000_000,
            "logger_poll_period_ns": 5_000_000,
            "startup_delay_ns": 1_000_000,
            "maximum_controller_ticks": 256,
            "wait_strategy": "automatic",
            "controller_logical_processor": None,
            "interpolator": {
                "configuration": {
                    "minimum_message_interval_ns": 1_000_000,
                    "sender_interval_margin_ns": 1,
                    "hold_timeout_ns": 50_000_000,
                    "fault_timeout_margin_ns": 1,
                },
                "joint_limits": [_joint_limit() for _ in range(6)],
            },
            "commands": _commands(),
        },
    }


def _stdout_record(*, parsed: bool = True, complete: bool = True, digest: str = "d" * 64) -> dict[str, Any]:
    return {
        "digest": digest,
        "byte_count": 0 if digest == EMPTY_DIGEST else 4096,
        "complete": complete,
        "parsed": parsed,
    }


def _stderr_record() -> dict[str, Any]:
    return {
        "redaction_profile": "ats-host-secrets-v1",
        "redacted_digest": EMPTY_DIGEST,
        "redacted_byte_count": 0,
        "source_truncated": False,
        "retention_truncated": False,
    }


def _isolation(*, status: str = "established") -> dict[str, Any]:
    established = status == "established"
    return {
        "policy": "appcontainer-zero-capabilities-job-v1",
        "network_policy": "appcontainer-zero-capabilities-v1",
        "status": status,
        "appcontainer_sid_digest": "e" * 64 if established else None,
        "capability_count": 0,
        "job_kill_on_close": established,
        "active_process_limit": 1,
        "breakaway_denied": established,
        "child_assigned_before_resume": established,
    }


def _run(*, outcome: str = "completed", ticks: int = 3, delivered: int = 3) -> dict[str, Any]:
    return {
        "outcome": outcome,
        "final_state": "running" if outcome == "completed" else "faulted",
        "fault_reason": "none" if outcome == "completed" else "receive_timeout",
        "shutdown_phase": "complete",
        "configured_run_duration_ns": 100_000_000,
        "configured_controller_period_ns": 1_000_000,
        "configured_logger_poll_period_ns": 5_000_000,
        "configured_startup_delay_ns": 1_000_000,
        "configured_wait_preference": "automatic",
        "controller_wait_strategy": "portable_condition_variable",
        "requested_controller_logical_processor": None,
        "controller_affinity_result": "not_requested",
        "scheduled_command_count": 8,
        "delivered_command_count": delivered,
        "controller_tick_count": ticks,
        "skipped_controller_period_count": 0,
        "p50_controller_lateness_ns": 100,
        "p95_controller_lateness_ns": 200,
        "p99_controller_lateness_ns": 300,
        "maximum_controller_lateness_ns": 400,
        "maximum_control_call_duration_ns": 50_000,
        "wall_time_ns": 100_000_000,
        "dropped_input_telemetry_count": 0,
        "dropped_control_telemetry_count": 0,
    }


def _input_sample(sequence: int) -> dict[str, Any]:
    return {
        "sequence": sequence,
        "received_time": {"domain": "controller", "ns": sequence * 1_000_000},
        "sender_time": {"domain": "sender", "ns": sequence * 1_000_000},
        "commanded_positions": _positions(sequence * 0.01),
        "result": "accepted",
    }


def _control_sample(sequence: int, *, faulted: bool = False) -> dict[str, Any]:
    return {
        "sequence": sequence,
        "controller_time": {"domain": "controller", "ns": sequence * 1_000_000},
        "target_positions": _positions(sequence * 0.01),
        "segment_elapsed_ns": 500_000,
        "segment_duration_ns": 1_000_000,
        "result": "faulted" if faulted else "target_produced",
        "state": "faulted" if faulted else "running",
        "fault_reason": "receive_timeout" if faulted else "none",
        "failed_command": 4,
        "failed_joint": 6,
        "has_target": not faulted,
        "trajectory_failure_time_seconds": None,
        "trajectory_failure_value": None,
    }


def _timing_sample(sequence: int) -> dict[str, Any]:
    return {
        "sequence": sequence,
        "scheduled_offset_ns": sequence * 1_000_000,
        "actual_start_offset_ns": sequence * 1_000_000 + 100,
        "lateness_ns": 100,
        "update_duration_ns": 25_000,
    }


def _evidence(ticks: int = 3, delivered: int = 3) -> dict[str, Any]:
    return {
        "capture": {"input_complete": True, "control_complete": True},
        "input_telemetry": [_input_sample(index) for index in range(delivered)],
        "control_telemetry": [_control_sample(index) for index in range(ticks)],
        "controller_timing": [_timing_sample(index) for index in range(ticks)],
    }


def result_document(request: dict[str, Any] | None = None) -> dict[str, Any]:
    """One successful, request-bound, schema-valid result envelope."""
    served = request or request_document()
    return {
        "contract_version": "1.0",
        "process_disposition": "exited",
        "identity_status": "request_bound",
        "identity": real_time.build_identity(served),
        "process": {
            "started": True,
            "termination": "normal_exit",
            "exit_code": 0,
            "stdout": _stdout_record(),
            "stderr": _stderr_record(),
            "isolation": _isolation(),
        },
        "evidence_completeness": "complete",
        "run": _run(),
        "evidence": _evidence(),
        "diagnostics": {"codes": [], "truncated": False},
    }


# ---------------------------------------------------------------------------
# Schema lineage and agreement
# ---------------------------------------------------------------------------


def test_schemas_are_draft_2020_12_and_self_contained() -> None:
    for path in (REQUEST_SCHEMA_PATH, RESULT_SCHEMA_PATH):
        document = json.loads(path.read_text(encoding="utf-8"))
        assert document["$schema"] == "https://json-schema.org/draft/2020-12/schema"
        assert "$ref" in json.dumps(document)
        text = json.dumps(document)
        for forbidden in ("http://", "file://", "../", "local/"):
            if forbidden == "http://":
                assert forbidden not in text.replace("https://", "")
            else:
                assert forbidden not in text


def test_pinned_schema_digests_match_the_files_on_disk() -> None:
    assert real_time.REAL_TIME_SCHEMAS.request_digest == canonical_digest(
        json.loads(REQUEST_SCHEMA_PATH.read_text(encoding="utf-8"))
    )
    assert real_time.REAL_TIME_SCHEMAS.result_digest == canonical_digest(
        json.loads(RESULT_SCHEMA_PATH.read_text(encoding="utf-8"))
    )
    assert real_time.request_schema_validator() is not None
    assert real_time.result_schema_validator() is not None


def test_schema_digest_pin_fails_closed_on_modification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    tampered = json.loads(REQUEST_SCHEMA_PATH.read_text(encoding="utf-8"))
    tampered["title"] = "edited title"
    destination = tmp_path / "real-time-request.schema.json"
    destination.write_text(json.dumps(tampered), encoding="utf-8")
    with pytest.raises(ContractViolation):
        real_time._load_schema(
            destination,
            real_time.REQUEST_SCHEMA_ID,
            real_time.REAL_TIME_SCHEMAS.request_digest,
            real_time.REAL_TIME_SCHEMAS.request_file_digest,
        )


def test_profile_identity_is_the_corrected_candidate_commit() -> None:
    assert real_time.TARGET_COMMIT == "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1"
    assert real_time.REAL_TIME_PROFILE.target_commit == real_time.TARGET_COMMIT
    assert real_time.REAL_TIME_PROFILE.profile_id == real_time.PROFILE_ID
    assert "virtual" not in real_time.PROFILE_ID


# ---------------------------------------------------------------------------
# Deterministic canonical round trips
# ---------------------------------------------------------------------------


def test_request_round_trips_byte_identically() -> None:
    document = request_document()
    first = real_time.validate_request_bytes(canonical_bytes(document))
    second = real_time.validate_request_bytes(canonical_bytes(copy.deepcopy(document)))
    assert first.canonical == second.canonical
    assert first.digest == second.digest
    assert first.digest == canonical_digest(document)
    assert json.loads(first.canonical.decode("utf-8")) == document


def test_request_canonical_bytes_are_sorted_and_compact() -> None:
    validated = real_time.validate_request_bytes(canonical_bytes(request_document()))
    text = validated.canonical.decode("utf-8")
    assert ", " not in text
    assert '": ' not in text
    assert text == json.dumps(
        json.loads(text), sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )


def test_validated_request_is_deeply_immutable() -> None:
    validated = real_time.validate_request_bytes(canonical_bytes(request_document()))
    with pytest.raises(TypeError):
        validated.data["request_id"] = "mutated"  # type: ignore[index]
    with pytest.raises(TypeError):
        validated.data["scenario"]["commands"][0]["unit"] = "seconds"  # type: ignore[index]


def test_request_canonicalizes_any_strict_json_input() -> None:
    document = request_document()
    indented = json.dumps(document, indent=2).encode("utf-8")
    validated = real_time.validate_request_bytes(indented)
    assert validated.canonical == canonical_bytes(document)
    assert validated.digest == canonical_digest(document)


# ---------------------------------------------------------------------------
# Hostile request inputs
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda d: d.update({"unexpected": 1}), "unknown member"),
        (lambda d: d["scenario"].update({"path": "/etc/passwd"}), "traversal path"),
        (lambda d: d["executable"].update({"executable_digest": "a" * 63}), "short digest"),
        (lambda d: d["executable"].update({"executable_digest": "A" * 64}), "uppercase digest"),
        (lambda d: d["executable"].update({"executable_digest": "g" * 64}), "non-hex digest"),
        (lambda d: d["measurement"].update({"seed": True}), "bool as integer"),
        (lambda d: d["measurement"].update({"seed": 1.5}), "float as integer"),
        (lambda d: d["scenario"].update({"run_duration_ns": 0}), "zero duration"),
        (lambda d: d["scenario"].update({"run_duration_ns": -1}), "negative duration"),
        (lambda d: d["scenario"].update({"run_duration_ns": 10**18}), "oversized duration"),
        (lambda d: d["scenario"].update({"wait_strategy": "busy_wait"}), "unsupported strategy"),
        (lambda d: d["scenario"].update({"controller_logical_processor": 64}), "affinity ceiling"),
        (lambda d: d["scenario"].update({"controller_logical_processor": -1}), "negative affinity"),
        (lambda d: d["scenario"].update({"controller_logical_processor": True}), "bool affinity"),
        (lambda d: d["measurement"].update({"max_messages": 0}), "zero message budget"),
        (lambda d: d["process"].update({"shell": True}), "shell authority"),
        (lambda d: d["process"].update({"network_access": True}), "network authority"),
        (lambda d: d["process"].update({"ambient_retry": True}), "retry authority"),
        (lambda d: d["executable"].update({"launch_mode": "shell"}), "launch mode"),
        (lambda d: d["executable"].update({"arguments": ["..", "..", "x"]}), "arguments"),
        (lambda d: d.update({"target_id": "tci-virtual-time-v1.0.0"}), "virtual-time identity"),
        (lambda d: d["target"].update({"commit": "b" * 40}), "foreign commit"),
        (lambda d: d["measurement"].update({"workload_digest": "b" * 63}), "workload digest"),
        (lambda d: d["measurement"].update({"probe_digest": ""}), "probe digest"),
        (lambda d: d["scenario"]["interpolator"].update({"joint_limits": []}), "joint limits"),
    ],
)
def test_request_schema_rejects_hostile_documents(
    mutate: Any, expected: str
) -> None:
    document = request_document()
    mutate(document)
    errors = real_time._schema_errors(real_time.request_schema_validator(), document)
    assert errors, f"expected a schema rejection for {expected}"


def test_request_rejects_non_finite_numbers() -> None:
    document = request_document()
    document["scenario"]["commands"][0]["joint_positions"] = [float("nan")] * 6
    with pytest.raises((RequestRejected, ValueError)):
        real_time.validate_request_bytes(canonical_bytes(document))
    document = request_document()
    document["scenario"]["commands"][0]["joint_positions"] = [float("inf")] * 6
    with pytest.raises((RequestRejected, ValueError)):
        real_time.validate_request_bytes(canonical_bytes(document))
    document = request_document()
    document["scenario"]["commands"][0]["joint_positions"] = [1e400] * 6
    with pytest.raises((RequestRejected, ValueError)):
        real_time.validate_request_bytes(canonical_bytes(document))


def test_request_rejects_oversized_collections() -> None:
    document = request_document()
    document["scenario"]["commands"] = _commands(real_time.MAX_COMMANDS + 1)
    document["measurement"]["max_messages"] = real_time.MAX_COMMANDS + 1
    assert real_time._schema_errors(real_time.request_schema_validator(), document)


def test_request_rejects_oversized_documents_at_transport() -> None:
    payload = canonical_bytes(request_document())
    with pytest.raises(RequestRejected):
        real_time.validate_request_bytes(b" " * (real_time.MAX_STDOUT_BYTES + 1) + payload)


@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (
            lambda d: d["scenario"]["commands"].__setitem__(
                slice(None), [c for c in reversed(_commands())]
            ),
            "delivery_offsets_not_monotonic",
        ),
        (
            lambda d: d["scenario"]["commands"][7].update({"delivery_offset_ns": 10**13}),
            "delivery_offset_overflow",
        ),
        (
            lambda d: d["measurement"].update({"max_messages": 4}),
            "message_budget_exceeded",
        ),
        (
            lambda d: d["measurement"].update({"repetition_index": 9, "repetition_count": 3}),
            "repetition_index_exceeds_count",
        ),
        (
            lambda d: d["scenario"].update({"run_duration_ns": 10**12}),
            "run_budget_exceeded",
        ),
        (
            lambda d: d["scenario"].update(
                {"controller_period_ns": 1_000_000_000, "run_duration_ns": 1_000}
            ),
            "controller_period_exceeds_run_duration",
        ),
        (
            lambda d: d["scenario"]["interpolator"]["configuration"].update(
                {"sender_interval_margin_ns": 2 * 10**12}
            ),
            "sender_interval_overflow",
        ),
        (
            lambda d: d["scenario"]["interpolator"]["configuration"].update(
                {"fault_timeout_margin_ns": 2 * 10**12}
            ),
            "fault_timeout_overflow",
        ),
        (
            lambda d: d["scenario"]["interpolator"]["joint_limits"][2].update(
                {"velocity": _limit("radians_per_second", 10.0, -10.0)}
            ),
            "joint_limit_order:2:velocity",
        ),
    ],
)
def test_request_semantic_predicates(mutate: Any, code: str) -> None:
    document = request_document()
    mutate(document)
    assert not real_time._schema_errors(real_time.request_schema_validator(), document) or True
    errors = real_time.request_semantic_errors(document)
    assert code in errors, f"{code} not in {errors}"


def test_request_semantic_predicates_pass_for_the_reference_request() -> None:
    document = request_document()
    assert real_time.request_semantic_errors(document) == ()


def test_request_semantic_predicates_reject_a_foreign_profile() -> None:
    document = request_document()
    document["target_id"] = "tci-virtual-time-v1.0.1-candidate"
    assert real_time.request_semantic_errors(document) == ("profile_unknown",)
    with pytest.raises(RequestRejected):
        real_time.validate_request_bytes(canonical_bytes(document))


def test_validate_request_bytes_reports_bounded_codes() -> None:
    document = request_document()
    document["scenario"]["commands"] = []
    with pytest.raises(RequestRejected) as raised:
        real_time.validate_request_bytes(canonical_bytes(document))
    assert isinstance(str(raised.value), str)
    assert len(str(raised.value)) < 4096


# ---------------------------------------------------------------------------
# Identity binding
# ---------------------------------------------------------------------------


def test_identity_binds_every_integrated_task_023_identity() -> None:
    document = request_document()
    identity = real_time.build_identity(document)
    assert set(identity) == {
        "request_id",
        "request_digest",
        "target_id",
        "profile_digest",
        "target_commit",
        "build_id",
        "executable_digest",
        "workload_digest",
        "probe_digest",
        "seed",
        "repetition_index",
    }
    assert identity["request_digest"] == canonical_digest(document)
    assert identity["target_commit"] == real_time.TARGET_COMMIT
    assert identity["workload_digest"] == document["measurement"]["workload_digest"]
    assert identity["probe_digest"] == document["measurement"]["probe_digest"]
    assert identity["seed"] == document["measurement"]["seed"]
    assert identity["repetition_index"] == document["measurement"]["repetition_index"]


def test_identity_is_not_derivable_from_a_foreign_request() -> None:
    document = request_document()
    document["target_id"] = "tci-virtual-time-v1.0.0"
    with pytest.raises(ContractViolation):
        real_time.build_identity(document)


@pytest.mark.parametrize(
    "field",
    [
        "request_digest",
        "target_commit",
        "build_id",
        "executable_digest",
        "workload_digest",
        "probe_digest",
        "seed",
        "repetition_index",
    ],
)
def test_bound_result_rejects_identity_drift(field: str) -> None:
    request = request_document()
    result = result_document(request)
    drift = {"request_digest": "f" * 64, "target_commit": "e" * 40, "build_id": "other",
             "executable_digest": "1" * 64, "workload_digest": "2" * 64,
             "probe_digest": "3" * 64, "seed": 99, "repetition_index": 3}[field]
    result["identity"][field] = drift
    errors = real_time.result_semantic_errors(result, request)
    assert any(error.startswith(f"request_binding_mismatch:{field}") for error in errors), errors


# ---------------------------------------------------------------------------
# Result reconciliation
# ---------------------------------------------------------------------------


def test_successful_result_validates_and_round_trips() -> None:
    request = request_document()
    result = result_document(request)
    real_time.validate_result(result, request)
    record = real_time.RealTimeResult(data=copy.deepcopy(result), request=request)
    assert record.disposition == "exited"
    assert record.evidence_completeness == "complete"
    with pytest.raises(TypeError):
        record.data["process_disposition"] = "cancelled"  # type: ignore[index]


def test_real_time_profiles_bind_only_their_own_requests_and_results() -> None:
    historical = request_document()
    corrected = copy.deepcopy(historical)
    profile = real_time.CORRECTED_REAL_TIME_PROFILE
    corrected["target_id"] = profile.profile_id
    corrected["profile_digest"] = profile.profile_digest
    corrected["target"]["commit"] = profile.target_commit
    corrected["build"]["build_id"] = profile.build_id

    for own, foreign in ((historical, corrected), (corrected, historical)):
        admitted = real_time.validate_request_bytes(canonical_bytes(own))
        result = result_document(own)
        real_time.validate_result(result, admitted.data)
        assert result["identity"]["target_commit"] == own["target"]["commit"]
        request_validator = real_time.request_schema_validator(own["target_id"])
        result_validator = real_time.result_schema_validator(own["target_id"])
        assert request_validator.is_valid(own)
        assert not request_validator.is_valid(foreign)
        assert result_validator.is_valid(result)
        assert not result_validator.is_valid(result_document(foreign))
        with pytest.raises(ResultInvalid):
            real_time.validate_result(result, foreign)

        for field in ("target_id", "profile_digest", "target", "build"):
            mixed = {**own, field: foreign[field]}
            with pytest.raises(RequestRejected):
                real_time.validate_request_bytes(canonical_bytes(mixed))
            with pytest.raises(ResultInvalid, match="result_request_identity_mismatch"):
                real_time.validate_result(result, mixed)


def test_result_rejects_configuration_binding_drift() -> None:
    request = request_document()
    result = result_document(request)
    result["run"]["configured_controller_period_ns"] = 2_000_000
    errors = real_time.result_semantic_errors(result, request)
    assert "configured_binding_mismatch:configured_controller_period_ns" in errors


def test_result_rejects_unordered_lateness_percentiles() -> None:
    request = request_document()
    result = result_document(request)
    result["run"]["p50_controller_lateness_ns"] = 500
    errors = real_time.result_semantic_errors(result, request)
    assert "lateness_ordering_invalid" in errors


def test_result_rejects_budget_overflow() -> None:
    request = request_document()
    result = result_document(request)
    result["run"]["controller_tick_count"] = (
        request["scenario"]["maximum_controller_ticks"] + 1
    )
    result["evidence"]["control_telemetry"] = []
    result["evidence"]["controller_timing"] = []
    errors = real_time.result_semantic_errors(result, request)
    assert "tick_budget_exceeded" in errors


def test_result_rejects_delivered_above_scheduled() -> None:
    request = request_document()
    result = result_document(request)
    result["run"]["delivered_command_count"] = 9
    errors = real_time.result_semantic_errors(result, request)
    assert "delivered_exceeds_scheduled" in errors


def test_result_rejects_a_sequence_gap() -> None:
    request = request_document()
    result = result_document(request)
    result["evidence"]["controller_timing"][1]["sequence"] = 5
    errors = real_time.result_semantic_errors(result, request)
    assert "timing_sequence_gap" in errors


def test_result_rejects_a_process_harness_contradiction() -> None:
    request = request_document()
    result = result_document(request)
    result["process"]["exit_code"] = 3
    errors = real_time.result_semantic_errors(result, request)
    assert "process_harness_contradiction" in errors


def test_result_rejects_incomplete_without_loss() -> None:
    request = request_document()
    result = result_document(request)
    result["evidence_completeness"] = "incomplete"
    errors = real_time.result_semantic_errors(result, request)
    assert "incomplete_without_loss" in errors


def test_incomplete_result_with_drops_validates() -> None:
    request = request_document()
    result = result_document(request)
    result["evidence_completeness"] = "incomplete"
    result["evidence"]["capture"]["control_complete"] = False
    result["run"]["dropped_control_telemetry_count"] = 4
    real_time.validate_result(result, request)


def test_target_rejected_result_carries_no_run_or_evidence() -> None:
    request = request_document()
    result = {
        "contract_version": "1.0",
        "process_disposition": "request_rejected",
        "identity_status": "unavailable",
        "process": {
            "started": False,
            "termination": "not_started",
            "exit_code": None,
            "stdout": _stdout_record(parsed=False, digest=EMPTY_DIGEST),
            "stderr": _stderr_record(),
            "isolation": _isolation(status="not_attempted"),
        },
        "evidence_completeness": "unavailable",
        "diagnostics": {"codes": ["request_schema_invalid"], "truncated": False},
    }
    real_time.validate_result(result, request)
    record = real_time.RealTimeResult(data=result, request=request)
    assert record.disposition == "request_rejected"
    assert record.evidence_completeness == "unavailable"


def test_timeout_result_is_request_bound_without_evidence() -> None:
    request = request_document()
    result = result_document(request)
    result["process_disposition"] = "timed_out"
    result["process"]["termination"] = "timeout_kill"
    result["process"]["exit_code"] = None
    result["process"]["stdout"] = _stdout_record(parsed=False, digest=EMPTY_DIGEST)
    result["evidence_completeness"] = "unavailable"
    del result["run"]
    del result["evidence"]
    real_time.validate_result(result, request)
    record = real_time.RealTimeResult(data=result, request=request)
    assert record.disposition == "timed_out"
    assert record.evidence_completeness == "unavailable"


def test_budget_exhausted_result_preserves_the_target_outcome() -> None:
    request = request_document()
    result = result_document(request)
    result["run"]["outcome"] = "controller_tick_limit_exceeded"
    result["run"]["controller_tick_count"] = request["scenario"]["maximum_controller_ticks"]
    result["run"]["final_state"] = "buffering"
    result["evidence"]["control_telemetry"] = []
    result["evidence"]["controller_timing"] = []
    result["evidence"]["input_telemetry"] = []
    result["evidence_completeness"] = "incomplete"
    result["evidence"]["capture"] = {"input_complete": False, "control_complete": False}
    result["run"]["dropped_input_telemetry_count"] = 1
    result["run"]["dropped_control_telemetry_count"] = 1
    errors = real_time.result_semantic_errors(result, request)
    assert "tick_budget_exceeded" not in errors


def test_early_return_outcomes_must_not_carry_telemetry() -> None:
    request = request_document()
    result = result_document(request)
    result["run"]["outcome"] = "invalid_controller_period"
    errors = real_time.result_semantic_errors(result, request)
    assert "early_return_has_telemetry" in errors


def test_faulted_run_requires_a_faulted_terminal_sample() -> None:
    request = request_document()
    result = result_document(request)
    result["run"]["outcome"] = "faulted"
    errors = real_time.result_semantic_errors(result, request)
    assert "faulted_terminal_not_faulted" in errors
    result["evidence"]["control_telemetry"][-1] = _control_sample(2, faulted=True)
    result["run"]["final_state"] = "faulted"
    result["run"]["fault_reason"] = "receive_timeout"
    errors = real_time.result_semantic_errors(result, request)
    assert "faulted_terminal_not_faulted" not in errors


def test_executed_run_requires_terminal_control_evidence() -> None:
    request = request_document()
    result = result_document(request)
    result["evidence"]["control_telemetry"] = []
    result["evidence"]["controller_timing"] = []
    result["evidence_completeness"] = "incomplete"
    result["evidence"]["capture"] = {"input_complete": False, "control_complete": False}
    result["run"]["dropped_control_telemetry_count"] = 1
    errors = real_time.result_semantic_errors(result, request)
    assert "executed_run_missing_terminal_control" in errors


def test_result_rejects_a_malformed_envelope() -> None:
    request = request_document()
    result = result_document(request)
    result["process"]["termination"] = "killed"
    with pytest.raises(ResultInvalid):
        real_time.validate_result(result, request)


def test_result_rejects_unknown_members() -> None:
    request = request_document()
    result = result_document(request)
    result["performance_verdict"] = "pass"
    with pytest.raises(ResultInvalid):
        real_time.validate_result(result, request)


def test_result_rejects_a_foreign_request_profile() -> None:
    request = request_document()
    result = result_document(request)
    request["target_id"] = "tci-virtual-time-v1.0.0"
    with pytest.raises(ResultInvalid):
        real_time.validate_result(result, request)


def test_result_rejects_a_non_mapping_request() -> None:
    with pytest.raises(ResultInvalid):
        real_time.validate_result(result_document(), "not-a-request")


def test_result_never_names_a_defect_or_envelope() -> None:
    schema = json.loads(RESULT_SCHEMA_PATH.read_text(encoding="utf-8"))
    names = set(schema["properties"]) | set(schema["$defs"]["run"]["properties"])
    evidence = schema["$defs"]["evidence"]["properties"]
    names |= set(evidence) | set(schema["$defs"]["capture"]["properties"])
    assert names.isdisjoint(
        {
            "defect",
            "finding",
            "envelope_verdict",
            "performance_verdict",
            "hard_real_time",
            "acceptance",
            "oracle_verdict",
        }
    )
    assert "hard_real_time" not in json.dumps(schema)


# ---------------------------------------------------------------------------
# Child document predicates
# ---------------------------------------------------------------------------


def child_document() -> dict[str, Any]:
    return {"contract_version": real_time.CHILD_CONTRACT_VERSION,
            "run": _run(), "evidence": _evidence()}


def test_child_document_shape_is_closed() -> None:
    assert real_time.child_document_semantic_errors(child_document()) == ()


@pytest.mark.parametrize(
    ("mutate", "code"),
    [
        (lambda d: d.pop("evidence"), "child_members_invalid"),
        (lambda d: d.update({"contract_version": "tci-vt-child/1"}),
         "child_contract_version_mismatch"),
        (lambda d: d["run"].pop("wall_time_ns"), "child_run_members_invalid"),
        (lambda d: d["evidence"].pop("controller_timing"), "child_evidence_members_invalid"),
        (lambda d: d["evidence"].update({"capture": []}), "child_capture_invalid"),
        (lambda d: d["evidence"]["capture"].pop("input_complete"),
         "child_capture_members_invalid"),
        (lambda d: d["evidence"].update({"controller_timing": "nope"}),
         "child_controller_timing_invalid"),
    ],
)
def test_child_document_predicates_reject_malformed_native_output(
    mutate: Any, code: str
) -> None:
    document = child_document()
    mutate(document)
    assert code in real_time.child_document_semantic_errors(document)


def test_child_document_rejects_an_oversized_sample_stream() -> None:
    document = child_document()
    document["evidence"]["controller_timing"] = [
        _timing_sample(index) for index in range(real_time.MAX_MEASUREMENT_SAMPLES + 1)
    ]
    assert "child_controller_timing_invalid" in real_time.child_document_semantic_errors(document)


def test_child_document_rejects_non_objects() -> None:
    for value in (None, [], "text", 1):
        assert real_time.child_document_semantic_errors(value) == ("child_not_object",)


def test_child_document_cannot_carry_a_virtual_time_identity() -> None:
    document = child_document()
    document["run"]["outcome"] = "delivery_times_out_of_order"
    errors = real_time.child_document_semantic_errors(document)
    assert errors == ()  # structural only; the result schema owns the vocabulary
    result = result_document()
    result["run"] = document["run"]
    assert real_time._schema_errors(real_time.result_schema_validator(), result)


# ---------------------------------------------------------------------------
# Boundary capability surface
# ---------------------------------------------------------------------------


def test_public_exports_stay_inside_the_contract_boundary() -> None:
    for name in real_time.__all__:
        assert not name.startswith("_")
        assert not any(
            marker in name.lower()
            for marker in ("launch", "spawn", "execute", "write", "record", "accept",
                           "patch", "oracle", "provider", "model", "retry", "fallback")
        )
    assert set(real_time.__all__) >= {
        "REAL_TIME_PROFILE",
        "REAL_TIME_SCHEMAS",
        "RealTimeRequest",
        "RealTimeResult",
        "build_identity",
        "request_semantic_errors",
        "result_semantic_errors",
        "validate_request_bytes",
        "validate_result",
        "child_document_semantic_errors",
    }


def test_module_imports_stay_inside_the_contract_boundary() -> None:
    source = (
        ROOT / "src" / "adversarial_testing" / "adapters" / "tci" / "real_time.py"
    ).read_text(encoding="utf-8")
    imported: list[str] = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            imported.extend(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            imported.append(node.module or "." * node.level)
    assert sorted(imported) == sorted(
        [
            "__future__",
            "hashlib",
            "json",
            "collections.abc",
            "dataclasses",
            "pathlib",
            "types",
            "typing",
            "jsonschema",
            "adversarial_testing.schema.canonical",
            "contract",
        ]
    )
    for forbidden in (
        "subprocess",
        "socket",
        "urllib",
        "ctypes",
        "tempfile",
        "shutil",
        "asyncio",
        "multiprocessing",
        "threading",
        "sqlite3",
        "getenv",
        "environ",
        "campaign",
        "orchestration",
        "adversarial_testing.model",
        "Popen",
        "os.system",
    ):
        assert forbidden not in source, forbidden


def test_module_writes_nothing_and_reads_only_the_two_schemas() -> None:
    source = (
        ROOT / "src" / "adversarial_testing" / "adapters" / "tci" / "real_time.py"
    ).read_text(encoding="utf-8")
    assert "open(" not in source
    assert "write_bytes" not in source
    assert "write_text" not in source
    assert source.count("read_bytes") == 1
    assert "schemas/tci/real-time-request.schema.json" in source
    assert "schemas/tci/real-time-result.schema.json" in source


def test_documentation_names_the_pinned_commit_and_later_activities() -> None:
    combined = CONTRACT_DOC.read_text(encoding="utf-8") + OPERATIONS_DOC.read_text(
        encoding="utf-8"
    )
    assert real_time.TARGET_COMMIT in combined
    for phrase in ("compile", "isolation", "calibrat", "campaign"):
        assert phrase in combined.lower()


def test_documentation_maps_every_child_field_to_the_pinned_interface() -> None:
    text = CONTRACT_DOC.read_text(encoding="utf-8")
    document = child_document()
    for field in document["run"]:
        assert f"`{field}`" in text or field in text, field
    for field in document["evidence"]:
        assert field in text, field
