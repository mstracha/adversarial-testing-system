"""Independent regression boundary for the TASK-024 real-thread contract.

This suite is deliberately separate from the focused contract and bridge suites so that a change to
either cannot silently relax the boundary: no execution, no evidence write, no oracle, no patch, no
acceptance, and no integration capability may enter the real-thread module, its schemas, or its
documentation.
"""

from __future__ import annotations

import ast
import copy
import hashlib
import json
from pathlib import Path
from typing import Any

import pytest

ROOT = Path(__file__).resolve().parents[2]
MODULE = ROOT / "src" / "adversarial_testing" / "adapters" / "tci" / "real_time.py"
PACKAGE_INIT = ROOT / "src" / "adversarial_testing" / "adapters" / "tci" / "__init__.py"
REQUEST_SCHEMA = ROOT / "schemas" / "tci" / "real-time-request.schema.json"
RESULT_SCHEMA = ROOT / "schemas" / "tci" / "real-time-result.schema.json"
BRIDGE_SOURCE = ROOT / "native" / "tci_real_time_bridge" / "main.cpp"
BRIDGE_CMAKE = ROOT / "native" / "tci_real_time_bridge" / "CMakeLists.txt"
CONTRACT_DOC = ROOT / "docs" / "contracts" / "tci-real-time-bridge-v1.md"
OPERATIONS_DOC = ROOT / "docs" / "operations" / "TCI_REAL_TIME_M3.md"

PINNED_COMMIT = "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1"

FORBIDDEN_IMPORT_ROOTS = frozenset(
    {
        "asyncio",
        "ctypes",
        "http",
        "httpx",
        "multiprocessing",
        "os",
        "requests",
        "shutil",
        "signal",
        "socket",
        "sqlite3",
        "subprocess",
        "tempfile",
        "threading",
        "urllib",
    }
)
FORBIDDEN_PACKAGE_ROOTS = (
    "adversarial_testing.campaign",
    "adversarial_testing.evidence",
    "adversarial_testing.model",
    "adversarial_testing.optimization",
    "adversarial_testing.orchestration",
    "adversarial_testing.tci.performance",
)
FORBIDDEN_VERBS = frozenset(
    {
        "accept_finding",
        "apply_patch",
        "calibrate",
        "classify",
        "execute",
        "integrate",
        "invoke",
        "launch",
        "main",
        "run",
        "run_campaign",
        "retain",
        "summarize",
        "verdict",
    }
)


def _imported_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text("utf-8"))
    names: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add(node.module or "")
    return names


def _module_level_names(path: Path) -> set[str]:
    tree = ast.parse(path.read_text("utf-8"))
    names: set[str] = set()
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, ast.Assign):
            names.update(
                target.id for target in node.targets if isinstance(target, ast.Name)
            )
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            names.add(node.target.id)
    return names


def test_real_thread_module_imports_stay_inside_the_boundary() -> None:
    imported = _imported_names(MODULE)
    assert imported.isdisjoint(FORBIDDEN_IMPORT_ROOTS), imported & FORBIDDEN_IMPORT_ROOTS
    for root in FORBIDDEN_PACKAGE_ROOTS:
        matches = {name for name in imported if name.startswith(root)}
        assert not matches, matches
    assert not any(name.startswith("adversarial_testing.adapters") for name in imported)


def test_real_thread_module_exposes_no_execution_or_acceptance_verbs() -> None:
    names = _module_level_names(MODULE)
    assert names.isdisjoint(FORBIDDEN_VERBS), names & FORBIDDEN_VERBS
    for name in names:
        lowered = name.lower()
        assert not lowered.startswith(("launch", "execute", "apply", "accept", "retain"))


def test_real_thread_module_writes_nothing_and_opens_no_socket() -> None:
    source = MODULE.read_text("utf-8")
    for forbidden in (
        ".write(",
        "open(",
        "mkdir",
        "unlink",
        "socket",
        "connect(",
        "send(",
        "Popen",
        "environ",
        "getenv",
    ):
        assert forbidden not in source, forbidden


def test_package_exports_do_not_widen_with_real_thread_execution_surface() -> None:
    exported = _module_level_names(PACKAGE_INIT)
    assert exported.isdisjoint(FORBIDDEN_VERBS)
    assert not any(name.lower().startswith("real_time") for name in exported)


def test_schemas_are_self_contained_and_carry_no_paths_or_references() -> None:
    for path in (REQUEST_SCHEMA, RESULT_SCHEMA):
        document = json.loads(path.read_text("utf-8"))
        text = json.dumps(document)
        assert '"$ref": "http' not in text
        assert "file://" not in text
        assert document["additionalProperties"] is False
        assert document["$schema"].endswith("draft/2020-12/schema")
    request_text = REQUEST_SCHEMA.read_text("utf-8")
    for forbidden in ('"executable_path"', '"executable_name"', '"working_directory"',
                      '"command_line"', '"environment"'):
        assert forbidden not in request_text, forbidden


def test_schemas_pin_the_corrected_candidate_commit() -> None:
    assert PINNED_COMMIT in REQUEST_SCHEMA.read_text("utf-8")
    assert PINNED_COMMIT in RESULT_SCHEMA.read_text("utf-8")


def test_bridge_source_and_cmake_stay_offline_and_pinned() -> None:
    text = BRIDGE_SOURCE.read_text("utf-8")
    cmake = BRIDGE_CMAKE.read_text("utf-8")
    assert "#include <teleoperation/RealTimeHarness.hpp>" in text
    assert PINNED_COMMIT in cmake
    for forbidden in (
        "nlohmann",
        "rapidjson",
        "curl",
        "WinHttp",
        "std::thread",
        "std::ofstream",
        "LoadLibrary",
        "getenv",
        "FetchContent",
        "find_package",
    ):
        assert forbidden not in text, forbidden
    assert "FetchContent" not in cmake
    assert "find_package" not in cmake


def test_documentation_separates_observations_from_claims() -> None:
    contract = CONTRACT_DOC.read_text("utf-8").lower()
    operations = OPERATIONS_DOC.read_text("utf-8").lower()
    for phrase in (
        "later acceptance activities",
        "hard real-time",
        "no defect",
        "scheduler observation",
        PINNED_COMMIT,
    ):
        assert phrase in contract, phrase
    for phrase in (
        "does not compile",
        "no network",
        "not authorization",
        "later acceptance activity",
        PINNED_COMMIT,
    ):
        assert phrase in operations, phrase


def test_module_public_surface_round_trips_one_canonical_request() -> None:
    from adversarial_testing.adapters.tci import real_time
    from adversarial_testing.schema.canonical import canonical_bytes, canonical_digest

    document = _request()
    payload = canonical_bytes(document)
    validated = real_time.validate_request_bytes(payload)
    assert validated.canonical == payload
    assert validated.digest == canonical_digest(document) == hashlib.sha256(payload).hexdigest()
    record = validated
    assert canonical_bytes(record.data) == payload
    assert record.digest == validated.digest
    assert real_time.request_semantic_errors(validated.data) == ()


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda d: d["scenario"].__setitem__("controller_wait_preference", "busy_wait"),
         "schema"),
        (lambda d: d["scenario"].__setitem__("controller_logical_processor", 64), "schema"),
        (lambda d: d["scenario"].__setitem__("maximum_controller_ticks", 10**9 + 1), "schema"),
        (lambda d: d["measurement"].__setitem__("seed", -1), "schema"),
        (lambda d: d["executable"].__setitem__("executable_digest", "abc"), "schema"),
        (lambda d: d["target"].__setitem__("commit", "0" * 40), "schema"),
        (lambda d: d["scenario"]["commands"][0].__setitem__("delivery_offset_ns", -1), "schema"),
        (lambda d: d["scenario"].__setitem__("extra", True), "schema"),
        (lambda d: d["measurement"].__setitem__("repetition_count", 0), "schema"),
        (lambda d: d["process"].__setitem__("shell", True), "schema"),
    ],
)
def test_hostile_requests_fail_closed(mutate: Any, expected: str) -> None:
    from adversarial_testing.adapters.tci import real_time
    from adversarial_testing.adapters.tci.contract import RequestRejected
    from adversarial_testing.schema.canonical import canonical_bytes

    assert expected == "schema"
    document = _request()
    mutate(document)
    with pytest.raises(RequestRejected):
        real_time.validate_request_bytes(canonical_bytes(document))


def test_non_monotonic_schedule_and_identity_drift_are_rejected_semantically() -> None:
    from adversarial_testing.adapters.tci import real_time

    document = _request()
    document["scenario"]["commands"][7]["delivery_offset_ns"] = 10**13
    errors = real_time.request_semantic_errors(document)
    assert "delivery_offset_overflow" in errors

    document = _request()
    document["scenario"]["commands"][1]["delivery_offset_ns"] = 5_000_000
    assert "delivery_offsets_not_monotonic" in real_time.request_semantic_errors(document)

    document = _request()
    document["target_id"] = "tci-virtual-time-candidate"
    assert "profile_unknown" in real_time.request_semantic_errors(document)

    document = _request()
    document["target"]["commit"] = "0" * 40
    assert "identity_mismatch:target_commit" in real_time.request_semantic_errors(document)


def test_malformed_native_output_cannot_be_promoted() -> None:
    from adversarial_testing.adapters.tci import real_time
    from adversarial_testing.adapters.tci.contract import ResultInvalid

    request = _request()
    child = {"contract_version": "tci-rt-child/1"}
    assert "child_members_invalid" in real_time.child_document_semantic_errors(child)
    assert real_time.child_document_semantic_errors({"contract_version": 1})

    complete = _result(request)
    complete["run"]["controller_tick_count"] = 0
    with pytest.raises(ResultInvalid):
        real_time.validate_result(complete, request)


def test_request_and_result_digests_are_byte_stable() -> None:
    from adversarial_testing.adapters.tci import real_time
    from adversarial_testing.schema.canonical import canonical_bytes

    request = _request()
    first = canonical_bytes(request)
    assert canonical_bytes(copy.deepcopy(request)) == first
    result = _result(request)
    assert canonical_bytes(result) == canonical_bytes(copy.deepcopy(result))
    real_time.validate_result(result, request)
    assert real_time.result_semantic_errors(result, request) == ()


def _limit(unit: str, minimum: float, maximum: float) -> dict[str, Any]:
    return {"unit": unit, "minimum": minimum, "maximum": maximum}


def _joint_limit() -> dict[str, Any]:
    return {
        "position": _limit("radians", -3.0, 3.0),
        "velocity": _limit("radians_per_second", -10.0, 10.0),
        "acceleration": _limit("radians_per_second_squared", -100.0, 100.0),
        "jerk": _limit("radians_per_second_cubed", -1000.0, 1000.0),
    }


def _request() -> dict[str, Any]:
    from adversarial_testing.adapters.tci import real_time

    return {
        "contract_version": "1.0",
        "request_id": "rt-regression-1",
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
            "warmup_iterations": 1,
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
            "commands": [
                {
                    "delivery_offset_ns": index * 1_000_000,
                    "sender_time_ns": index * 1_000_000,
                    "unit": "nanoseconds",
                    "joint_positions": [index * 0.01] * 6,
                }
                for index in range(8)
            ],
        },
    }


def _instant(domain: str, ns: int) -> dict[str, Any]:
    return {"domain": domain, "ns": ns}


def _input_sample(sequence: int) -> dict[str, Any]:
    return {
        "sequence": sequence,
        "received_time": _instant("controller", sequence * 1_000_000),
        "sender_time": _instant("sender", sequence * 1_000_000),
        "commanded_positions": [sequence * 0.01] * 6,
        "result": "accepted",
    }


def _control_sample(sequence: int) -> dict[str, Any]:
    return {
        "sequence": sequence,
        "controller_time": _instant("controller", sequence * 1_000_000),
        "target_positions": [sequence * 0.01] * 6,
        "segment_elapsed_ns": 500_000,
        "segment_duration_ns": 1_000_000,
        "result": "target_produced",
        "state": "running",
        "fault_reason": "none",
        "failed_command": 4,
        "failed_joint": 6,
        "has_target": True,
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


def _result(request: dict[str, Any]) -> dict[str, Any]:
    from adversarial_testing.adapters.tci import real_time

    return {
        "contract_version": "1.0",
        "process_disposition": "exited",
        "identity_status": "request_bound",
        "identity": real_time.build_identity(request),
        "process": {
            "started": True,
            "termination": "normal_exit",
            "exit_code": 0,
            "stdout": {
                "digest": "d" * 64,
                "byte_count": 4096,
                "complete": True,
                "parsed": True,
            },
            "stderr": {
                "redaction_profile": "ats-host-secrets-v1",
                "redacted_digest": (
                    "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
                ),
                "redacted_byte_count": 0,
                "source_truncated": False,
                "retention_truncated": False,
            },
            "isolation": {
                "policy": "appcontainer-zero-capabilities-job-v1",
                "network_policy": "appcontainer-zero-capabilities-v1",
                "status": "established",
                "appcontainer_sid_digest": "e" * 64,
                "capability_count": 0,
                "job_kill_on_close": True,
                "active_process_limit": 1,
                "breakaway_denied": True,
                "child_assigned_before_resume": True,
            },
        },
        "evidence_completeness": "complete",
        "run": {
            "outcome": "completed",
            "final_state": "running",
            "fault_reason": "none",
            "shutdown_phase": "complete",
            "configured_run_duration_ns": request["scenario"]["run_duration_ns"],
            "configured_controller_period_ns": request["scenario"]["controller_period_ns"],
            "configured_logger_poll_period_ns": request["scenario"]["logger_poll_period_ns"],
            "configured_startup_delay_ns": request["scenario"]["startup_delay_ns"],
            "configured_wait_preference": "automatic",
            "controller_wait_strategy": "portable_condition_variable",
            "requested_controller_logical_processor": None,
            "controller_affinity_result": "not_requested",
            "scheduled_command_count": 8,
            "delivered_command_count": 3,
            "controller_tick_count": 3,
            "skipped_controller_period_count": 0,
            "p50_controller_lateness_ns": 100,
            "p95_controller_lateness_ns": 200,
            "p99_controller_lateness_ns": 300,
            "maximum_controller_lateness_ns": 400,
            "maximum_control_call_duration_ns": 50_000,
            "wall_time_ns": 100_000_000,
            "dropped_input_telemetry_count": 0,
            "dropped_control_telemetry_count": 0,
        },
        "evidence": {
            "capture": {"input_complete": True, "control_complete": True},
            "input_telemetry": [_input_sample(index) for index in range(3)],
            "control_telemetry": [_control_sample(index) for index in range(3)],
            "controller_timing": [_timing_sample(index) for index in range(3)],
        },
        "diagnostics": {"codes": [], "truncated": False},
    }
