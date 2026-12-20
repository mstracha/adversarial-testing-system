"""Production contract layer for the pinned TCI real-thread process boundary.

This module is the only place the TASK-024 real-thread artifacts are read for validation: the allowlisted
Draft 2020-12 schemas, the pinned identity constants, and the semantic predicates frozen in
``docs/contracts/tci-real-time-bridge-v1.md``. It imports no test helpers.

Target identity comes from a closed set of compiled-in profiles. A request selects one by
identifier and must match every identity member. Virtual-time profiles are a separate lineage.

Validation is a pipeline with no shortcuts:

1. strict bounded JSON transport decoding (shared with the virtual-time contract),
2. schema validation with the strict integer/number type checker the contract requires,
3. the exact request semantic predicates, evaluated after schema validation and before any
   executable lookup,
4. for results, the exact request-binding, process-reconciliation, measurement-reconciliation,
   evidence-completeness, and terminal-reconciliation predicates.

Nothing here launches a process, opens a file other than the allowlisted schema documents,
interprets a performance envelope, declares a defect, or claims hard-real-time behaviour. Timing
members are portable scheduler observations in integer nanoseconds.
"""

from __future__ import annotations

import hashlib
import json
from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path
from types import MappingProxyType
from typing import Any, Final

from jsonschema import Draft202012Validator  # type: ignore[import-untyped]

from adversarial_testing.schema.canonical import canonical_bytes, canonical_digest

from .contract import (
    MAX_STDIN_BYTES,
    MAX_STDOUT_BYTES,
    ContractViolation,
    RequestRejected,
    ResultInvalid,
    SchemaLineage,
    TargetProfile,
    _schema_errors,
    _StrictValidator,
    load_strict_json,
)

__all__ = [
    "AFFINITY_RESULTS",
    "CHILD_CONTRACT_VERSION",
    "CHILD_MAX_BYTES",
    "CONTRACT_VERSION",
    "CORRECTED_REAL_TIME_PROFILE",
    "EARLY_RETURN_OUTCOMES",
    "MAX_AFFINITY_LOGICAL_PROCESSOR",
    "MAX_COMMANDS",
    "MAX_CONFIGURATION_SUM_NS",
    "MAX_CONTROLLER_TICKS",
    "MAX_CONTROLLER_TIME_NS",
    "MAX_DURATION_NS",
    "MAX_MEASUREMENT_SAMPLES",
    "MAX_OFFSET_NS",
    "MAX_REPETITIONS",
    "MAX_TELEMETRY_SAMPLES",
    "PROCESS_DISPOSITIONS",
    "REAL_TIME_OUTCOMES",
    "REAL_TIME_PROFILE",
    "REAL_TIME_SCHEMAS",
    "TERMINATIONS",
    "WAIT_PREFERENCES",
    "WAIT_STRATEGIES",
    "RealTimeRequest",
    "RealTimeResult",
    "build_identity",
    "child_document_semantic_errors",
    "request_schema_validator",
    "request_semantic_errors",
    "result_schema_validator",
    "result_semantic_errors",
    "validate_request_bytes",
    "validate_result",
]

# ---------------------------------------------------------------------------
# Frozen identity constants (docs/contracts/tci-real-time-bridge-v1.md)
# ---------------------------------------------------------------------------

CONTRACT_VERSION: Final[str] = "1.0"
PROFILE_ID: Final[str] = "tci-real-thread-v1.0.1-candidate"
PROFILE_DIGEST: Final[str] = (
    "4584508aad543f0370c61a5f1592fb88c788052b1d59760df3bc3b8862dac279"
)
TARGET_COMMIT: Final[str] = "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1"
BUILD_ID: Final[str] = "tci-1.0.1-candidate-msvc19.50-x64-release-bridge"

REQUEST_SCHEMA_ID: Final[str] = (
    "https://musicshaper.dev/adversarial-testing-system/tci/real-time-request.schema.json"
)
RESULT_SCHEMA_ID: Final[str] = (
    "https://musicshaper.dev/adversarial-testing-system/tci/real-time-result.schema.json"
)

#: The single reviewed real-thread schema lineage. A schema document that differs in any way --
#: a substituted constant, a swapped ``$id``, or reformatted bytes -- fails closed before it can
#: validate anything.
REAL_TIME_SCHEMAS: Final[SchemaLineage] = SchemaLineage(
    request_path="schemas/tci/real-time-request.schema.json",
    result_path="schemas/tci/real-time-result.schema.json",
    request_id=REQUEST_SCHEMA_ID,
    result_id=RESULT_SCHEMA_ID,
    request_digest="7fec74a6ba9bea5148796cc361a54d7fd64eb03f703462a7679fbce91cc7728c",
    result_digest="2f37670eeb2d279ebe5d03cbcfdfe3a20ba6e63a7d5dec75db6b870d2297b287",
    request_file_digest="b599ac1180e3b19e5b3ea2cd3fda74941a25275b6056209b6aea0b24523a0041",
    result_file_digest="4389fdd9cff1fd3b8ab2d1cf98c0dc4a8f8900e2e63163713809d1ad74d3e094",
)

#: The historical compiled-in real-thread target identity. It is a local candidate checkout, never a
#: published release, and it never replaces or rewrites the virtual-time profiles or their
#: evidence.
REAL_TIME_PROFILE: Final[TargetProfile] = TargetProfile(
    profile_id=PROFILE_ID,
    profile_digest=PROFILE_DIGEST,
    contract_version=CONTRACT_VERSION,
    repository_url="https://github.com/mstracha/teleoperation-command-interpolator",
    release="1.0.1-candidate",
    target_commit=TARGET_COMMIT,
    license_id="MIT",
    build_id=BUILD_ID,
    adapter_id=PROFILE_ID,
    adapter_version="1.0.0",
    schemas=REAL_TIME_SCHEMAS,
)

_CORRECTED_REAL_TIME_SCHEMAS: Final[SchemaLineage] = SchemaLineage(
    request_path="schemas/tci/real-time-request-v1.0.1-corrected.schema.json",
    request_id=(
        "https://musicshaper.dev/adversarial-testing-system/tci/"
        "real-time-request-v1.0.1-corrected.schema.json"
    ),
    request_digest="659787a577bb24c78de732ac953a12c1c3d12622b90be8e29f09c948779829b2",
    request_file_digest="9829697bf40c4406bc6f9f59b9ec0a02dfb8911e74b3b483feade8569b5d274e",
    result_path="schemas/tci/real-time-result-v1.0.1-corrected.schema.json",
    result_id=(
        "https://musicshaper.dev/adversarial-testing-system/tci/"
        "real-time-result-v1.0.1-corrected.schema.json"
    ),
    result_digest="67060e957c9a13d2dc9adcccdd9d56c16a6f3506d3fae4694d19d4d9c51ed5bd",
    result_file_digest="4a99c8be8b091c73fdc3288ff6e03d314608e6c5ee31e857e84a6d37acefd04c",
)

CORRECTED_REAL_TIME_PROFILE: Final[TargetProfile] = TargetProfile(
    profile_id="tci-real-thread-v1.0.1-corrected",
    profile_digest="88c75f794ec27ad45b962ea53be7c812eb43de04468095db8bb87c5c562691aa",
    contract_version=CONTRACT_VERSION,
    repository_url=REAL_TIME_PROFILE.repository_url,
    release=REAL_TIME_PROFILE.release,
    target_commit="4f3b869c86f6a2b1edea70243027f849c0e5d6d8",
    license_id=REAL_TIME_PROFILE.license_id,
    build_id="tci-1.0.1-corrected-msvc19.50-x64-release-bridge",
    adapter_id="tci-real-thread-v1.0.1-corrected",
    adapter_version=REAL_TIME_PROFILE.adapter_version,
    schemas=_CORRECTED_REAL_TIME_SCHEMAS,
)

_REAL_TIME_PROFILES: Final[Mapping[str, TargetProfile]] = MappingProxyType(
    {profile.profile_id: profile for profile in (REAL_TIME_PROFILE, CORRECTED_REAL_TIME_PROFILE)}
)


def _profile_for_id(profile_id: object) -> TargetProfile:
    profile = _REAL_TIME_PROFILES.get(profile_id) if isinstance(profile_id, str) else None
    if profile is None:
        raise ContractViolation("profile_unknown")
    return profile


_ROOT: Final[Path] = Path(__file__).resolve().parents[4]

# ---------------------------------------------------------------------------
# Frozen limits
# ---------------------------------------------------------------------------

#: Every duration the bridge can hand the pinned harness is a signed nanosecond count. The
#: contract ceiling is one order of magnitude below ``int64`` nanoseconds so that the derived
#: sums below cannot wrap.
MAX_DURATION_NS: Final[int] = 1_000_000_000_000
MAX_OFFSET_NS: Final[int] = 1_000_000_000_000
MAX_CONTROLLER_TIME_NS: Final[int] = 4_000_000_000_000_000
MAX_CONFIGURATION_SUM_NS: Final[int] = 2_000_000_000_000
MAX_CONTROLLER_TICKS: Final[int] = 10_000_000
MAX_COMMANDS: Final[int] = 4_096
MAX_TELEMETRY_SAMPLES: Final[int] = 2_048
MAX_MEASUREMENT_SAMPLES: Final[int] = 2_048
MAX_REPETITIONS: Final[int] = 1_000

#: The pinned Windows controller affinity is ``SetThreadAffinityMask`` with a ``DWORD_PTR`` mask,
#: so logical processor indices at or above the mask width are unrepresentable. The closed
#: request ceiling is therefore 63; the applied outcome stays an observation.
MAX_AFFINITY_LOGICAL_PROCESSOR: Final[int] = 63

#: The internal child document emitted by the native bridge on stdout. It is not the final result
#: envelope; the trusted host wraps it into the TASK-024 result.
CHILD_CONTRACT_VERSION: Final[str] = "tci-rt-child/1"
CHILD_MAX_BYTES: Final[int] = MAX_STDOUT_BYTES

# ---------------------------------------------------------------------------
# Closed vocabularies (one spelling per pinned enumerator)
# ---------------------------------------------------------------------------

PROCESS_DISPOSITIONS: Final[tuple[str, ...]] = (
    "exited",
    "request_rejected",
    "launch_failed",
    "timed_out",
    "cancelled",
    "output_limit_exceeded",
    "adapter_failure",
)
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
#: ``teleoperation::RealTimeRunOutcome`` in declaration order.
REAL_TIME_OUTCOMES: Final[tuple[str, ...]] = (
    "completed",
    "faulted",
    "invalid_run_duration",
    "invalid_controller_period",
    "invalid_logger_period",
    "invalid_startup_delay",
    "delivery_offsets_out_of_order",
    "controller_tick_limit_exceeded",
)
#: The pinned outcomes that return before any thread is started, so every measurement stays zero.
EARLY_RETURN_OUTCOMES: Final[frozenset[str]] = frozenset(
    {
        "invalid_run_duration",
        "invalid_controller_period",
        "invalid_logger_period",
        "invalid_startup_delay",
        "delivery_offsets_out_of_order",
        "controller_tick_limit_exceeded",
    }
)
#: ``teleoperation::ControllerWaitPreference`` in declaration order.
WAIT_PREFERENCES: Final[tuple[str, ...]] = (
    "automatic",
    "portable_condition_variable",
    "windows_high_resolution_waitable_timer",
)
#: ``teleoperation::ControllerWaitStrategy`` in declaration order: the strategy actually achieved.
WAIT_STRATEGIES: Final[tuple[str, ...]] = (
    "portable_condition_variable",
    "windows_high_resolution_waitable_timer",
)
#: ``teleoperation::ControllerAffinityResult`` in declaration order.
AFFINITY_RESULTS: Final[tuple[str, ...]] = (
    "not_requested",
    "applied",
    "unsupported",
    "invalid_logical_processor",
    "application_failed",
)

# ---------------------------------------------------------------------------
# Schema validators
# ---------------------------------------------------------------------------


def _load_schema(
    path: Path, expected_id: str, expected_digest: str, expected_file_digest: str
) -> dict[str, Any]:
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != expected_file_digest:
        raise ContractViolation("schema_bytes_modified")
    document = json.loads(raw.decode("utf-8"))
    if not isinstance(document, dict) or document.get("$id") != expected_id:
        raise ContractViolation("schema_identity_mismatch")
    if canonical_digest(document) != expected_digest:
        raise ContractViolation("schema_digest_mismatch")
    Draft202012Validator.check_schema(document)
    return document


def _validator_for(which: str, profile_id: object) -> Any:
    lineage = _profile_for_id(profile_id).schemas
    path, schema_id, digest, file_digest = {
        "request": (
            lineage.request_path,
            lineage.request_id,
            lineage.request_digest,
            lineage.request_file_digest,
        ),
        "result": (
            lineage.result_path,
            lineage.result_id,
            lineage.result_digest,
            lineage.result_file_digest,
        ),
    }[which]
    return _StrictValidator(_load_schema(_ROOT / path, schema_id, digest, file_digest))


def request_schema_validator(profile_id: object = PROFILE_ID) -> Any:
    """Fresh strict validator for the allowlisted real-thread request schema."""
    return _validator_for("request", profile_id)


def result_schema_validator(profile_id: object = PROFILE_ID) -> Any:
    """Fresh strict validator for the allowlisted real-thread result schema."""
    return _validator_for("result", profile_id)


# ---------------------------------------------------------------------------
# Request semantic predicates (frozen order)
# ---------------------------------------------------------------------------


def _mapping(value: object) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _request_identity_errors(request: Mapping[str, Any], profile: TargetProfile) -> list[str]:
    errors: list[str] = []
    for field, expected in (
        ("contract_version", profile.contract_version),
        ("target_id", profile.profile_id),
        ("profile_digest", profile.profile_digest),
    ):
        if request.get(field) != expected:
            errors.append(f"identity_mismatch:{field}")
    target = _mapping(request.get("target"))
    for field, expected in (
        ("repository_url", profile.repository_url),
        ("release", profile.release),
        ("commit", profile.target_commit),
        ("license", profile.license_id),
    ):
        if target.get(field) != expected:
            errors.append(f"identity_mismatch:target_{field}")
    if _mapping(request.get("build")).get("build_id") != profile.build_id:
        errors.append("identity_mismatch:build_id")
    return errors


def request_semantic_errors(request: Mapping[str, Any]) -> tuple[str, ...]:
    """The exact TASK-024 request predicates, evaluated in the frozen order.

    Identity resolution is closed: the request names a compiled-in real-thread profile and
    every other identity member must equal that profile's own value. A request that carries a
    virtual-time identity member, or that names a profile that is not compiled in, produces errors
    and is never launched.
    """
    try:
        profile = _profile_for_id(request.get("target_id"))
    except ContractViolation:
        return ("profile_unknown",)
    errors = _request_identity_errors(request, profile)

    scenario = request["scenario"]
    measurement = request["measurement"]
    run_duration_ns = scenario["run_duration_ns"]
    controller_period_ns = scenario["controller_period_ns"]
    startup_delay_ns = scenario["startup_delay_ns"]
    offsets = [command["delivery_offset_ns"] for command in scenario["commands"]]

    if startup_delay_ns + run_duration_ns > MAX_CONTROLLER_TIME_NS:
        errors.append("run_span_overflow")
    if offsets and offsets != sorted(offsets):
        errors.append("delivery_offsets_not_monotonic")
    if offsets and offsets[-1] > MAX_OFFSET_NS:
        errors.append("delivery_offset_overflow")

    config = scenario["interpolator"]["configuration"]
    if config["minimum_message_interval_ns"] + config["sender_interval_margin_ns"] > (
        MAX_CONFIGURATION_SUM_NS
    ):
        errors.append("sender_interval_overflow")
    if config["hold_timeout_ns"] + config["fault_timeout_margin_ns"] > MAX_CONFIGURATION_SUM_NS:
        errors.append("fault_timeout_overflow")
    for index, joint in enumerate(scenario["interpolator"]["joint_limits"]):
        for degree in ("position", "velocity", "acceleration", "jerk"):
            if joint[degree]["minimum"] > joint[degree]["maximum"]:
                errors.append(f"joint_limit_order:{index}:{degree}")

    if len(scenario["commands"]) > measurement["max_messages"]:
        errors.append("message_budget_exceeded")
    if measurement["repetition_index"] > measurement["repetition_count"]:
        errors.append("repetition_index_exceeds_count")
    if startup_delay_ns + run_duration_ns > MAX_DURATION_NS:
        errors.append("run_budget_exceeded")
    if controller_period_ns > run_duration_ns:
        errors.append("controller_period_exceeds_run_duration")
    return tuple(errors)


# ---------------------------------------------------------------------------
# Result semantic predicates
# ---------------------------------------------------------------------------


def build_identity(request: Mapping[str, Any]) -> dict[str, Any]:
    """The closed identity object a bound result must carry for this request.

    The profile-bound members come from the compiled-in profile, never from caller-supplied text,
    so a result can only ever be bound to the selected reviewed real-thread identity. The TASK-023
    workload, probe, seed, and repetition bindings come from the request the run served.
    """
    profile = _profile_for_id(request.get("target_id"))
    measurement = request["measurement"]
    return {
        "request_id": request["request_id"],
        "request_digest": canonical_digest(request),
        "target_id": profile.profile_id,
        "profile_digest": profile.profile_digest,
        "target_commit": profile.target_commit,
        "build_id": profile.build_id,
        "executable_digest": request["executable"]["executable_digest"],
        "workload_digest": measurement["workload_digest"],
        "probe_digest": measurement["probe_digest"],
        "seed": measurement["seed"],
        "repetition_index": measurement["repetition_index"],
    }


def _configured_binding_errors(
    run: Mapping[str, Any], request: Mapping[str, Any]
) -> list[str]:
    """The run must report back exactly the configuration the request handed the harness."""
    errors: list[str] = []
    scenario = request["scenario"]
    for field, expected in (
        ("configured_run_duration_ns", scenario["run_duration_ns"]),
        ("configured_controller_period_ns", scenario["controller_period_ns"]),
        ("configured_logger_poll_period_ns", scenario["logger_poll_period_ns"]),
        ("configured_startup_delay_ns", scenario["startup_delay_ns"]),
        ("configured_wait_preference", scenario["wait_strategy"]),
        ("requested_controller_logical_processor", scenario["controller_logical_processor"]),
    ):
        if run.get(field) != expected:
            errors.append(f"configured_binding_mismatch:{field}")
    if run.get("scheduled_command_count") != len(scenario["commands"]):
        errors.append("scheduled_command_count_mismatch")
    if run.get("delivered_command_count", 0) > len(scenario["commands"]):
        errors.append("delivered_exceeds_scheduled")
    if run.get("controller_tick_count", 0) > scenario["maximum_controller_ticks"]:
        errors.append("tick_budget_exceeded")
    if (
        scenario["wait_strategy"] == "portable_condition_variable"
        and run.get("controller_wait_strategy") != "portable_condition_variable"
    ):
        errors.append("wait_strategy_mismatch")
    return errors


def _measurement_reconciliation_errors(run: Mapping[str, Any]) -> list[str]:
    """Percentiles are order statistics of one lateness sample set, so they are ordered."""
    errors: list[str] = []
    percentiles = (
        run["p50_controller_lateness_ns"],
        run["p95_controller_lateness_ns"],
        run["p99_controller_lateness_ns"],
        run["maximum_controller_lateness_ns"],
    )
    if list(percentiles) != sorted(percentiles):
        errors.append("lateness_ordering_invalid")
    return errors


def result_semantic_errors(
    result: Mapping[str, Any], request: Mapping[str, Any]
) -> tuple[str, ...]:
    """The exact TASK-024 result predicates: binding, reconciliation, completeness, terminal."""
    errors: list[str] = []
    process = result["process"]
    run = result.get("run")
    evidence = result.get("evidence")
    completeness = result["evidence_completeness"]

    if result["identity_status"] == "request_bound":
        identity = result["identity"]
        for field, expected in build_identity(request).items():
            if identity.get(field) != expected:
                errors.append(f"request_binding_mismatch:{field}")

    if run is not None and (
        process["termination"] != "normal_exit"
        or process["exit_code"] != 0
        or not process["stdout"]["complete"]
        or not process["stdout"]["parsed"]
    ):
        errors.append("process_harness_contradiction")

    if isinstance(run, Mapping):
        errors.extend(_configured_binding_errors(run, request))
        errors.extend(_measurement_reconciliation_errors(run))

    if completeness == "complete" and isinstance(evidence, Mapping) and isinstance(run, Mapping):
        inputs = evidence["input_telemetry"]
        controls = evidence["control_telemetry"]
        timing = evidence["controller_timing"]
        if [sample["sequence"] for sample in inputs] != list(range(len(inputs))):
            errors.append("input_sequence_gap")
        if [sample["sequence"] for sample in controls] != list(range(len(controls))):
            errors.append("control_sequence_gap")
        if [sample["sequence"] for sample in timing] != list(range(len(timing))):
            errors.append("timing_sequence_gap")
        if len(inputs) != run["delivered_command_count"]:
            errors.append("input_evidence_count_mismatch")
        if len(controls) != run["controller_tick_count"]:
            errors.append("control_evidence_count_mismatch")
        if len(timing) != run["controller_tick_count"]:
            errors.append("timing_evidence_count_mismatch")
        if run["outcome"] not in EARLY_RETURN_OUTCOMES and (
            not inputs or not controls or not timing
        ):
            errors.append("executed_run_missing_telemetry")
        if run["outcome"] not in EARLY_RETURN_OUTCOMES and run["wall_time_ns"] < 1:
            errors.append("executed_run_missing_wall_time")

    if completeness == "incomplete" and isinstance(evidence, Mapping) and isinstance(run, Mapping):
        capture = evidence["capture"]
        has_loss = (
            not capture["input_complete"]
            or not capture["control_complete"]
            or run["dropped_input_telemetry_count"] > 0
            or run["dropped_control_telemetry_count"] > 0
        )
        if not has_loss:
            errors.append("incomplete_without_loss")

    if isinstance(run, Mapping) and isinstance(evidence, Mapping):
        inputs = evidence["input_telemetry"]
        controls = evidence["control_telemetry"]
        if run["outcome"] in EARLY_RETURN_OUTCOMES:
            if inputs or controls or evidence["controller_timing"]:
                errors.append("early_return_has_telemetry")
        elif not controls:
            errors.append("executed_run_missing_terminal_control")
        else:
            final = controls[-1]
            if final["state"] != run["final_state"]:
                errors.append("terminal_state_mismatch")
            if final["fault_reason"] != run["fault_reason"]:
                errors.append("terminal_fault_mismatch")
            if run["outcome"] == "completed" and (
                final["result"] == "faulted"
                or final["state"] == "faulted"
                or final["fault_reason"] != "none"
            ):
                errors.append("completed_terminal_fault")
            if run["outcome"] == "faulted" and (
                final["result"] != "faulted"
                or final["state"] != "faulted"
                or final["fault_reason"] == "none"
            ):
                errors.append("faulted_terminal_not_faulted")
    return tuple(errors)


# ---------------------------------------------------------------------------
# Closed request and result records
# ---------------------------------------------------------------------------


def _deep_freeze_json(value: Any) -> Any:
    """Detach validated JSON from caller-owned mutable containers."""
    if isinstance(value, dict):
        return MappingProxyType({key: _deep_freeze_json(item) for key, item in value.items()})
    if isinstance(value, list):
        return tuple(_deep_freeze_json(item) for item in value)
    return value


@dataclass(frozen=True, slots=True)
class RealTimeRequest:
    """One closed real-thread request whose constructor enforces the whole boundary.

    The record is the only way a request crosses into the launch layer: it cannot be built from a
    document that fails transport, schema, or semantic validation, and it carries the canonical
    bytes and content digest the result must later bind to.
    """

    data: Mapping[str, Any]
    canonical: bytes
    digest: str

    def __post_init__(self) -> None:
        if not isinstance(self.data, dict):
            raise RequestRejected("validated_request_invalid:data")
        try:
            profile = _profile_for_id(self.data.get("target_id"))
        except ContractViolation:
            raise RequestRejected("validated_request_invalid:profile") from None
        schema_errors = _schema_errors(request_schema_validator(profile.profile_id), self.data)
        if schema_errors or request_semantic_errors(self.data):
            raise RequestRejected("validated_request_invalid:contract")
        try:
            expected = canonical_bytes(self.data)
        except (TypeError, ValueError):
            raise RequestRejected("validated_request_invalid:canonical") from None
        if self.canonical != expected:
            raise RequestRejected("validated_request_invalid:canonical")
        if self.digest != hashlib.sha256(expected).hexdigest():
            raise RequestRejected("validated_request_invalid:digest")
        object.__setattr__(self, "data", _deep_freeze_json(self.data))

    @property
    def identity(self) -> Mapping[str, Any]:
        """The closed identity object any bound result must reproduce exactly."""
        return MappingProxyType(build_identity(self.data))


@dataclass(frozen=True, slots=True)
class RealTimeResult:
    """One closed real-thread result bound to the request it served.

    The record preserves process disposition, harness measurements, and evidence completeness. It
    performs no envelope interpretation, declares no defect, and grants no acceptance authority.
    """

    data: Mapping[str, Any]
    request: Mapping[str, Any]

    def __post_init__(self) -> None:
        if not isinstance(self.data, dict) or not isinstance(self.request, dict):
            raise ResultInvalid("validated_result_invalid:shape")
        validate_result(self.data, self.request)
        object.__setattr__(self, "data", _deep_freeze_json(self.data))

    @property
    def disposition(self) -> str:
        disposition = self.data["process_disposition"]
        return str(disposition)

    @property
    def evidence_completeness(self) -> str:
        return str(self.data["evidence_completeness"])


# ---------------------------------------------------------------------------
# Pipelines
# ---------------------------------------------------------------------------


def validate_request_bytes(data: bytes) -> RealTimeRequest:
    """Decode, schema-validate, and semantically validate one canonical real-thread request.

    Only compiled-in real-thread profiles are selectable; anything else is a
    rejection, never a default. Every failure raises :class:`RequestRejected` with a bounded code;
    nothing about a rejected request may reach executable lookup or launch.
    """
    try:
        value = load_strict_json(data, max_bytes=MAX_STDIN_BYTES)
    except (TypeError, ValueError) as error:
        raise RequestRejected(f"request_transport_invalid:{error}") from None
    if not isinstance(value, dict):
        raise RequestRejected("request_transport_invalid:not_an_object")
    try:
        profile = _profile_for_id(value.get("target_id"))
    except ContractViolation:
        raise RequestRejected("request_profile_unknown") from None
    schema_errors = _schema_errors(request_schema_validator(profile.profile_id), value)
    if schema_errors:
        raise RequestRejected("request_schema_invalid")
    semantic_errors = request_semantic_errors(value)
    if semantic_errors:
        raise RequestRejected("request_semantic_invalid")
    try:
        canonical = canonical_bytes(value)
    except (TypeError, ValueError) as error:
        raise RequestRejected(f"request_canonicalization_failed:{type(error).__name__}") from None
    return RealTimeRequest(
        data=value,
        canonical=canonical,
        digest=hashlib.sha256(canonical).hexdigest(),
    )


def validate_result(result: Any, request: Mapping[str, Any]) -> None:
    """Schema- and semantic-validate a constructed result envelope against its request.

    A result whose identity members do not reproduce the request, or whose measurements contradict
    the process facts or the request configuration, is rejected. Malformed native output can never
    be promoted by this call.
    """
    try:
        profile = _profile_for_id(request.get("target_id") if isinstance(request, Mapping) else None)
    except ContractViolation:
        raise ResultInvalid("result_request_profile_unknown") from None
    if _request_identity_errors(request, profile):
        raise ResultInvalid("result_request_identity_mismatch")
    schema_errors = _schema_errors(result_schema_validator(profile.profile_id), result)
    if schema_errors:
        raise ResultInvalid("result_schema_invalid")
    semantic_errors = result_semantic_errors(result, request)
    if semantic_errors:
        raise ResultInvalid("result_semantic_invalid")


# ---------------------------------------------------------------------------
# Child document predicates
# ---------------------------------------------------------------------------


def child_document_semantic_errors(document: Any) -> tuple[str, ...]:
    """Structural checks the host applies to the bridge child document before wrapping.

    The child document is closed and bounded: exactly ``contract_version``, ``run``, and
    ``evidence``. Full run/evidence validation happens after the host wraps it into the final
    result envelope, so a child that contradicts itself can never produce usable evidence.
    """
    errors: list[str] = []
    if not isinstance(document, dict):
        return ("child_not_object",)
    if set(document) != {"contract_version", "run", "evidence"}:
        errors.append("child_members_invalid")
        return tuple(errors)
    if document["contract_version"] != CHILD_CONTRACT_VERSION:
        errors.append("child_contract_version_mismatch")
    run = document["run"]
    evidence = document["evidence"]
    if not isinstance(run, dict) or not isinstance(evidence, dict):
        errors.append("child_sections_invalid")
        return tuple(errors)
    run_fields = {
        "outcome",
        "final_state",
        "fault_reason",
        "shutdown_phase",
        "configured_run_duration_ns",
        "configured_controller_period_ns",
        "configured_logger_poll_period_ns",
        "configured_startup_delay_ns",
        "configured_wait_preference",
        "controller_wait_strategy",
        "requested_controller_logical_processor",
        "controller_affinity_result",
        "scheduled_command_count",
        "delivered_command_count",
        "controller_tick_count",
        "skipped_controller_period_count",
        "p50_controller_lateness_ns",
        "p95_controller_lateness_ns",
        "p99_controller_lateness_ns",
        "maximum_controller_lateness_ns",
        "maximum_control_call_duration_ns",
        "wall_time_ns",
        "dropped_input_telemetry_count",
        "dropped_control_telemetry_count",
    }
    if set(run) != run_fields:
        errors.append("child_run_members_invalid")
    if set(evidence) != {"capture", "input_telemetry", "control_telemetry", "controller_timing"}:
        errors.append("child_evidence_members_invalid")
    if not isinstance(evidence.get("capture"), dict):
        errors.append("child_capture_invalid")
        return tuple(errors)
    if set(evidence["capture"]) != {"input_complete", "control_complete"}:
        errors.append("child_capture_members_invalid")
    for name, ceiling in (
        ("input_telemetry", MAX_TELEMETRY_SAMPLES),
        ("control_telemetry", MAX_TELEMETRY_SAMPLES),
        ("controller_timing", MAX_MEASUREMENT_SAMPLES),
    ):
        samples = evidence.get(name)
        if (
            not isinstance(samples, list)
            or len(samples) > ceiling
            or any(not isinstance(sample, dict) for sample in samples)
        ):
            errors.append(f"child_{name}_invalid")
    return tuple(errors)
