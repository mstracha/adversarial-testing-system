"""Deterministic real-thread probe-calibration scheduling and collection boundary.

This module sits between the pure TASK-023 performance contract and an injected effect boundary. The
caller supplies one closed :class:`CaseRequestMatrix` that binds every selected axis case to its own
repetition-complete set of :class:`RealTimeRequest` stimuli; no request is ever shared between two
cases. From that matrix the module freezes one canonical schedule -- excluded warmup steps first, then
the configured alternating probe-off/probe-on measured steps for every measured repetition of every
admitted axis case -- serves each step through an injected executor, admits only a
:class:`RealTimeResult` bound to the exact request the step was served, retains bounded semantic
digests, closed dispositions, counts, the closed case-request matrix projection and its digest, and
allowlisted nonnegative integer metric samples, and calls the integrated :func:`calibrate_probe`
unchanged.

The module itself creates no process, discovers no executable, reads no environment variable, opens
no socket, writes no retained campaign evidence, and contacts no provider or model. Every effect is
an injected callable, and every injected return value is re-validated here. Probe mode is a boolean
measurement condition and cannot change a request or any non-probe identity: both modes of one
repetition are served the same pinned request object. The schedule records probe mode only to
distinguish paired steps. Each step cites its own case and that case's own request for the step's
repetition, so no step can be served by another case's request. Warmup observations stay visible as
excluded execution facts, are served only by their owning case's repetition-one request, and never
enter a calibration sample. Missing, failed, mismatched, or malformed observations fail closed or
yield the contract's explicit inconclusive calibration; they never become a zero, a success, a
performance verdict, or a TCI defect.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from typing import Any, Final, Protocol, runtime_checkable

from adversarial_testing.adapters.tci.real_time import (
    PROCESS_DISPOSITIONS,
    REAL_TIME_OUTCOMES,
    RealTimeRequest,
    RealTimeResult,
)
from adversarial_testing.schema.canonical import canonical_digest
from adversarial_testing.tci.performance import (
    MAX_INTEGER,
    MAX_REPETITIONS,
    AxisKind,
    CalibratedObservation,
    CalibrationPair,
    ExperimentIdentity,
    MetricDefinition,
    ObservationSample,
    PerformancePlan,
    calibrate_probe,
    expand_performance_axes,
)

__all__ = [
    "EXECUTION_CONTRACT_VERSION",
    "MAX_CALIBRATIONS",
    "MAX_DIAGNOSTIC_CODES",
    "MAX_METRICS_PER_STEP",
    "MAX_STEPS",
    "OBSERVATION_DISPOSITIONS",
    "OBSERVED",
    "PROCESS_DISPOSITIONS",
    "RUN_REJECTION_REASONS",
    "AxisCase",
    "CalibrationRecord",
    "CalibrationRunConfiguration",
    "CaseRequestBinding",
    "CaseRequestMatrix",
    "ExecutionSchedule",
    "ExecutionStep",
    "MetricExtractor",
    "ObservationDisposition",
    "PerformanceExecutionError",
    "PerformanceExecutionRecord",
    "ProbeMode",
    "ProbeStepExecutor",
    "StepKind",
    "StepObservation",
    "build_execution_schedule",
    "case_request_matrix_digest",
    "run_probe_calibration",
]

EXECUTION_CONTRACT_VERSION: Final[str] = "1.0"

#: Ceilings on retained evidence -- limits, never targets.
MAX_STEPS: Final[int] = 8_192
MAX_CALIBRATIONS: Final[int] = 4_096
MAX_DIAGNOSTIC_CODES: Final[int] = 32
MAX_METRICS_PER_STEP: Final[int] = 128
EXIT_CODE_MIN: Final[int] = -2_147_483_648
EXIT_CODE_MAX: Final[int] = 2_147_483_647

#: The closed reason a scheduled step produced no usable observation.
OBSERVED: Final[str] = "observed"
OBSERVATION_DISPOSITIONS: Final[tuple[str, ...]] = (
    OBSERVED,
    "failed",
    "mismatched",
    "malformed",
)
#: The closed reason a run is refused before a single effect is attempted.
RUN_REJECTION_REASONS: Final[tuple[str, ...]] = (
    "plan_required",
    "case_values_required",
    "case_request_matrix_required",
    "configuration_required",
    "executor_required",
    "extractor_required",
    "case_axis_members_invalid",
    "case_axis_value_out_of_range",
    "case_duplicate",
    "case_count_exceeds_budget",
    "step_count_exceeds_bound",
    "calibration_count_exceeds_bound",
    "plan_worker_budget_conflict",
    "plan_duration_budget_conflict",
    "request_count_exceeds_bound",
    "request_identity_conflict",
    "request_repetition_conflict",
    "request_warmup_conflict",
    "request_message_budget_conflict",
    "request_elapsed_budget_conflict",
    "request_output_budget_conflict",
    "request_binding_incomplete",
    "request_binding_duplicate",
    "request_binding_unknown_case",
    "request_binding_case_mismatch",
    "request_binding_digest_mismatch",
    "request_shared_across_cases",
    "request_scenario_conflict",
)
_EVIDENCE_COMPLETENESS: Final[tuple[str, ...]] = ("complete", "incomplete", "unavailable")

_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_DIAGNOSTIC_CODE = re.compile(r"^[a-z0-9][a-z0-9._:-]{0,63}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")


class PerformanceExecutionError(ValueError):
    """Input is malformed, inconsistent, unbounded, or outside this closed boundary.

    For a rejection raised before any effect, :attr:`reason` is a member of
    :data:`RUN_REJECTION_REASONS`; otherwise it is a bounded structural code. No message carries a
    path, stream content, or caller-supplied text.
    """

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class ProbeMode(str, Enum):
    """The measurement condition supplied to the injected executor.

    It is the only thing a step may vary, and it is never part of a request: both modes of one
    repetition are served the same pinned request object.
    """

    OFF = "probe_off"
    ON = "probe_on"

    @property
    def enabled(self) -> bool:
        return self is ProbeMode.ON


class StepKind(str, Enum):
    WARMUP = "warmup"
    MEASURED = "measured"


class ObservationDisposition(str, Enum):
    OBSERVED = OBSERVED
    FAILED = "failed"
    MISMATCHED = "mismatched"
    MALFORMED = "malformed"


# ---------------------------------------------------------------------------
# Bounded primitives
# ---------------------------------------------------------------------------


def _reject(reason: str) -> PerformanceExecutionError:
    return PerformanceExecutionError(reason)


def _identifier(value: object, label: str) -> str:
    if not isinstance(value, str) or _IDENTIFIER.fullmatch(value) is None:
        raise _reject(f"{label} is not a bounded identifier")
    return value


def _digest(value: object, label: str) -> str:
    if not isinstance(value, str) or _DIGEST.fullmatch(value) is None:
        raise _reject(f"{label} is not a lowercase SHA-256 digest")
    return value


def _uint(value: object, label: str, *, positive: bool = False, maximum: int = MAX_INTEGER) -> int:
    minimum = 1 if positive else 0
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise _reject(f"{label} is outside its integer bound")
    return value


def _choice(value: object, choices: Sequence[str], label: str) -> str:
    if not isinstance(value, str) or value not in choices:
        raise _reject(f"{label} is outside the closed vocabulary")
    return value


def _enum(enum_type: type[Any], value: object, label: str) -> Any:
    try:
        return enum_type(value)
    except (TypeError, ValueError) as error:
        raise _reject(f"{label} is unknown") from error


def _sequence(
    value: object, label: str, *, maximum: int, allow_empty: bool = False
) -> tuple[Any, ...]:
    if isinstance(value, (str, bytes, Mapping)) or not isinstance(value, Sequence):
        raise _reject(f"{label} must be a sequence")
    result = tuple(value)
    if not (0 if allow_empty else 1) <= len(result) <= maximum:
        raise _reject(f"{label} is outside its collection bound")
    return result


def _closed(value: object, fields: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, Mapping) or set(value) != fields:
        raise _reject(f"{label} members differ from the closed contract")
    if any(not isinstance(key, str) for key in value):
        raise _reject(f"{label} keys must be strings")
    return dict(value)


def _members(pairs: Sequence[tuple[str, int]], label: str) -> list[dict[str, object]]:
    return [{f"{label}_id": key, "value": value} for key, value in pairs]


def _axis_pairs(value: object, label: str, *, maximum: int) -> tuple[tuple[str, int], ...]:
    """Project a mapping or pair sequence onto ``axis_id``-ordered integer pairs."""
    if isinstance(value, Mapping):
        items: Sequence[Any] = tuple(value.items())
    else:
        items = _sequence(value, label, maximum=maximum)
    if not 1 <= len(items) <= maximum:
        raise _reject(f"{label} is outside its collection bound")
    result: list[tuple[str, int]] = []
    for item in items:
        if isinstance(item, str) or not isinstance(item, Sequence) or len(item) != 2:
            raise _reject(f"{label} contains an invalid pair")
        result.append((_identifier(item[0], f"{label} identifier"), _uint(item[1], f"{label} value")))
    if len({key for key, _ in result}) != len(result):
        raise _reject(f"{label} contains a duplicate identifier")
    return tuple(sorted(result))


# ---------------------------------------------------------------------------
# Closed axis case
# ---------------------------------------------------------------------------


def axis_case_digest(values: Sequence[tuple[str, int]]) -> str:
    """Content identity of one closed axis case."""
    return canonical_digest({"values": _members(values, "axis")})


@dataclass(frozen=True, slots=True)
class AxisCase:
    """One closed, ordered, integer-valued point of the plan's axis expansion."""

    values: tuple[tuple[str, int], ...]
    case_digest: str = ""

    def __post_init__(self) -> None:
        object.__setattr__(self, "values", _axis_pairs(self.values, "axis values", maximum=128))
        expected = axis_case_digest(self.values)
        if self.case_digest == "":
            object.__setattr__(self, "case_digest", expected)
        elif self.case_digest != expected:
            raise _reject("axis case digest differs from its values")

    @property
    def expected_digest(self) -> str:
        return axis_case_digest(self.values)

    def to_canonical(self) -> dict[str, object]:
        return {"values": _members(self.values, "axis"), "case_digest": self.case_digest}

    @classmethod
    def from_mapping(cls, value: object) -> AxisCase:
        data = _closed(value, {"values", "case_digest"}, "axis case")
        items = _sequence(data["values"], "axis values", maximum=128)
        pairs: list[tuple[str, int]] = []
        for item in items:
            member = _closed(item, {"axis_id", "value"}, "axis value")
            pairs.append((member["axis_id"], member["value"]))
        return cls(values=tuple(pairs), case_digest=data["case_digest"])


# ---------------------------------------------------------------------------
# Closed case-request matrix
# ---------------------------------------------------------------------------


def _scenario_digest(request: RealTimeRequest) -> str:
    """Content identity of one request's stimulus, excluding its id and repetition position.

    Two requests of one case differ only in ``request_id`` and ``repetition_index``; anything else
    that differs is a different stimulus and belongs to a different case.
    """
    data = dict(request.data)
    measurement = dict(data["measurement"])
    measurement.pop("repetition_index", None)
    data.pop("request_id", None)
    data["measurement"] = measurement
    return canonical_digest(data)


_EVIDENCE_MEMBERS: Final[tuple[str, ...]] = (
    "case",
    "request_digests",
    "scenario_digest",
    "binding_digest",
)


def case_request_evidence_identity(
    case: AxisCase, request_digests: Sequence[str], scenario_digest: str
) -> dict[str, object]:
    return {
        "case": case.to_canonical(),
        "request_digests": list(request_digests),
        "scenario_digest": scenario_digest,
    }


def case_request_evidence_digest(
    case: AxisCase, request_digests: Sequence[str], scenario_digest: str
) -> str:
    """Content identity of one closed case-request binding projection."""
    return canonical_digest(case_request_evidence_identity(case, request_digests, scenario_digest))


@dataclass(frozen=True, slots=True)
class CaseRequestEvidence:
    """The closed, parseable projection of one case's request binding.

    It carries the canonical axis case, the request digest of every measured repetition in
    repetition order, and the scenario digest those requests share. It retains no request source
    text, path, credential, or child output.
    """

    case: AxisCase
    request_digests: tuple[str, ...]
    scenario_digest: str
    binding_digest_value: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.case, AxisCase):
            raise _reject("request binding case must be an AxisCase")
        digests = _sequence(self.request_digests, "request binding request digests", maximum=MAX_STEPS)
        for item in digests:
            _digest(item, "request binding request digest")
        if len(set(digests)) != len(digests):
            raise _reject("request binding request digests contain a duplicate")
        _digest(self.scenario_digest, "request binding scenario_digest")
        object.__setattr__(self, "request_digests", digests)
        expected = self.expected_digest
        if self.binding_digest_value == "":
            object.__setattr__(self, "binding_digest_value", expected)
        elif self.binding_digest_value != expected:
            raise _reject("request binding digest differs from its members")

    @property
    def case_digest(self) -> str:
        return self.case.case_digest

    @property
    def expected_digest(self) -> str:
        return case_request_evidence_digest(self.case, self.request_digests, self.scenario_digest)

    def request_digest_for(self, repetition: int) -> str:
        index = _uint(repetition, "repetition", positive=True, maximum=MAX_REPETITIONS)
        if index > len(self.request_digests):
            raise _reject("request binding has no request for that repetition")
        return self.request_digests[index - 1]

    def to_canonical(self) -> dict[str, object]:
        return {
            "case": self.case.to_canonical(),
            "request_digests": list(self.request_digests),
            "scenario_digest": self.scenario_digest,
            "binding_digest": self.binding_digest_value,
        }

    @classmethod
    def from_mapping(cls, value: object) -> CaseRequestEvidence:
        data = _closed(value, set(_EVIDENCE_MEMBERS), "case-request binding evidence")
        digests = _sequence(data["request_digests"], "request binding request digests", maximum=MAX_STEPS)
        return cls(
            case=AxisCase.from_mapping(data["case"]),
            request_digests=tuple(digests),
            scenario_digest=data["scenario_digest"],
            binding_digest_value=data["binding_digest"],
        )


def case_request_matrix_identity(bindings: Sequence[CaseRequestEvidence]) -> dict[str, object]:
    return {
        "version": EXECUTION_CONTRACT_VERSION,
        "bindings": [item.to_canonical() for item in bindings],
    }


def case_request_matrix_digest(bindings: Sequence[CaseRequestEvidence]) -> str:
    """Content identity of one complete closed case-request matrix."""
    return canonical_digest(case_request_matrix_identity(bindings))


@dataclass(frozen=True, slots=True)
class CaseRequestBinding:
    """One closed axis case and the exact repetition-complete request set that case owns.

    The requests are held in repetition order, cite one shared scenario digest, and carry one
    distinct request per measured repetition. A binding never borrows a request from another case.
    """

    case: AxisCase
    requests: tuple[RealTimeRequest, ...]
    scenario_digest: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.case, AxisCase):
            raise _reject("request binding case must be an AxisCase")
        requests = _sequence(self.requests, "request binding requests", maximum=MAX_STEPS)
        if any(not isinstance(item, RealTimeRequest) for item in requests):
            raise _reject("request binding requests contain an invalid member")
        for item in requests:
            if item.data["scenario"]["scenario_id"] != self.case.case_digest:
                raise _reject("request_binding_case_mismatch")
        digests = [item.digest for item in requests]
        if len(set(digests)) != len(digests):
            raise _reject("request_binding_duplicate")
        positions = [item.data["measurement"]["repetition_index"] for item in requests]
        if len(set(positions)) != len(positions):
            raise _reject("request_repetition_conflict")
        if sorted(positions) != list(range(1, len(positions) + 1)):
            raise _reject("request_binding_incomplete")
        scenarios = {_scenario_digest(item) for item in requests}
        if len(scenarios) != 1:
            raise _reject("request_scenario_conflict")
        ordered = tuple(
            sorted(requests, key=lambda item: item.data["measurement"]["repetition_index"])
        )
        object.__setattr__(self, "requests", ordered)
        expected = next(iter(scenarios))
        if self.scenario_digest == "":
            object.__setattr__(self, "scenario_digest", expected)
        elif self.scenario_digest != expected:
            raise _reject("request_scenario_conflict")

    @property
    def case_digest(self) -> str:
        return self.case.case_digest

    @property
    def request_digests(self) -> tuple[str, ...]:
        return tuple(item.digest for item in self.requests)

    @property
    def evidence(self) -> CaseRequestEvidence:
        return CaseRequestEvidence(self.case, self.request_digests, self.scenario_digest)

    def request_for(self, repetition: int) -> RealTimeRequest:
        index = _uint(repetition, "repetition", positive=True, maximum=MAX_REPETITIONS)
        if index > len(self.requests):
            raise _reject("request_binding_incomplete")
        return self.requests[index - 1]


@dataclass(frozen=True, slots=True)
class CaseRequestMatrix:
    """The closed, immutable case-to-request matrix one run is bound to.

    Every selected axis case appears exactly once, every binding is repetition-complete, and no
    request object is shared between two cases, so two differently labeled cases can never execute
    the same stimulus.
    """

    bindings: tuple[CaseRequestBinding, ...]
    matrix_digest_value: str = ""

    def __post_init__(self) -> None:
        bindings = _sequence(self.bindings, "matrix bindings", maximum=MAX_STEPS)
        if any(not isinstance(item, CaseRequestBinding) for item in bindings):
            raise _reject("matrix bindings contain an invalid member")
        case_digests = [item.case_digest for item in bindings]
        if len(set(case_digests)) != len(case_digests):
            raise _reject("request_binding_duplicate")
        served: set[str] = set()
        for item in bindings:
            for digest in item.request_digests:
                if digest in served:
                    raise _reject("request_shared_across_cases")
                served.add(digest)
        object.__setattr__(self, "bindings", bindings)
        expected = self.expected_digest
        if self.matrix_digest_value == "":
            object.__setattr__(self, "matrix_digest_value", expected)
        elif self.matrix_digest_value != expected:
            raise _reject("matrix digest differs from its bindings")

    @property
    def expected_digest(self) -> str:
        return case_request_matrix_digest(self.evidence)

    @property
    def evidence(self) -> tuple[CaseRequestEvidence, ...]:
        return tuple(item.evidence for item in self.bindings)

    @property
    def case_digests(self) -> tuple[str, ...]:
        return tuple(item.case_digest for item in self.bindings)

    def binding_for(self, case_digest: str) -> CaseRequestBinding:
        _digest(case_digest, "case digest")
        for item in self.bindings:
            if item.case_digest == case_digest:
                return item
        raise _reject("request_binding_unknown_case")

    def request_for(self, case_digest: str, repetition: int) -> RealTimeRequest:
        return self.binding_for(case_digest).request_for(repetition)

    def to_canonical(self) -> dict[str, object]:
        return {
            "version": EXECUTION_CONTRACT_VERSION,
            "bindings": [item.to_canonical() for item in self.evidence],
            "matrix_digest": self.matrix_digest_value,
        }


# ---------------------------------------------------------------------------
# Canonical schedule step
# ---------------------------------------------------------------------------

_STEP_MEMBERS: Final[tuple[str, ...]] = (
    "sequence",
    "case_digest",
    "kind",
    "warmup_index",
    "repetition",
    "probe_mode",
    "request_digest",
)


def step_identity(step: ExecutionStep) -> dict[str, object]:
    return {
        "sequence": step.sequence,
        "case_digest": step.case_digest,
        "kind": step.kind.value,
        "warmup_index": step.warmup_index,
        "repetition": step.repetition,
        "probe_mode": step.probe_mode.value,
        "request_digest": step.request_digest,
    }


def step_digest(step: ExecutionStep) -> str:
    """Content identity of one scheduled step."""
    return canonical_digest(step_identity(step))


@dataclass(frozen=True, slots=True)
class ExecutionStep:
    """One frozen position in the canonical schedule.

    A step carries no executable, path, environment value, command line, or host fact. Warmup steps
    carry ``repetition == 0`` and a positive warmup index; measured steps carry a positive repetition
    and ``warmup_index == 0``. Every step cites its own case digest together with the digest of the
    single request that case's own binding pins to the step: the repetition request for a measured
    step, and that case's repetition-one request for a warmup step. There is no request position
    index, so a step cannot cite another case's request. Probe mode distinguishes the two schedule
    positions without changing that request identity.
    """

    sequence: int
    case_digest: str
    kind: StepKind
    warmup_index: int
    repetition: int
    probe_mode: ProbeMode
    request_digest: str
    step_digest_value: str = ""

    def __post_init__(self) -> None:
        _uint(self.sequence, "sequence", positive=True, maximum=MAX_STEPS)
        _digest(self.case_digest, "step case_digest")
        _digest(self.request_digest, "step request_digest")
        if not isinstance(self.kind, StepKind):
            raise _reject("step kind is unknown")
        if not isinstance(self.probe_mode, ProbeMode):
            raise _reject("step probe mode is unknown")
        _uint(self.warmup_index, "warmup_index", maximum=1_000)
        _uint(self.repetition, "repetition", maximum=MAX_REPETITIONS)
        if self.kind is StepKind.WARMUP:
            if self.repetition != 0 or self.warmup_index < 1:
                raise _reject("warmup step carries a measured position")
        elif self.repetition < 1 or self.warmup_index != 0:
            raise _reject("measured step carries a warmup position")
        expected = step_digest(self)
        if self.step_digest_value == "":
            object.__setattr__(self, "step_digest_value", expected)
        elif self.step_digest_value != expected:
            raise _reject("step digest differs from its members")

    @property
    def expected_digest(self) -> str:
        return step_digest(self)

    @property
    def is_warmup(self) -> bool:
        return self.kind is StepKind.WARMUP

    def to_canonical(self) -> dict[str, object]:
        return {**step_identity(self), "step_digest": self.step_digest_value}

    @classmethod
    def from_mapping(cls, value: object) -> ExecutionStep:
        data = _closed(value, {*_STEP_MEMBERS, "step_digest"}, "execution step")
        return cls(
            sequence=data["sequence"],
            case_digest=data["case_digest"],
            kind=_enum(StepKind, data["kind"], "step kind"),
            warmup_index=data["warmup_index"],
            repetition=data["repetition"],
            probe_mode=_enum(ProbeMode, data["probe_mode"], "step probe mode"),
            request_digest=data["request_digest"],
            step_digest_value=data["step_digest"],
        )


# ---------------------------------------------------------------------------
# Admitted observation
# ---------------------------------------------------------------------------

_OBSERVATION_MEMBERS: Final[tuple[str, ...]] = (
    "step",
    "disposition",
    "process_disposition",
    "harness_outcome",
    "exit_code",
    "evidence_completeness",
    "request_digest",
    "result_digest",
    "diagnostics",
    "metrics",
)


def observation_identity(
    step: ExecutionStep,
    disposition: str,
    process_disposition: str | None,
    harness_outcome: str | None,
    exit_code: int | None,
    evidence_completeness: str | None,
    request_digest: str,
    result_digest: str | None,
    diagnostics: Sequence[str],
    metrics: Sequence[tuple[str, int]],
) -> dict[str, object]:
    return {
        "step_digest": step.step_digest_value,
        "disposition": disposition,
        "process_disposition": process_disposition,
        "harness_outcome": harness_outcome,
        "exit_code": exit_code,
        "evidence_completeness": evidence_completeness,
        "request_digest": request_digest,
        "result_digest": result_digest,
        "diagnostics": list(diagnostics),
        "metrics": _members(metrics, "metric"),
    }


def observation_digest(
    step: ExecutionStep,
    disposition: str,
    process_disposition: str | None,
    harness_outcome: str | None,
    exit_code: int | None,
    evidence_completeness: str | None,
    request_digest: str,
    result_digest: str | None,
    diagnostics: Sequence[str],
    metrics: Sequence[tuple[str, int]],
) -> str:
    """Content identity of one admitted step observation."""
    return canonical_digest(
        observation_identity(
            step,
            disposition,
            process_disposition,
            harness_outcome,
            exit_code,
            evidence_completeness,
            request_digest,
            result_digest,
            diagnostics,
            metrics,
        )
    )


@dataclass(frozen=True, slots=True)
class StepObservation:
    """One closed execution fact for one scheduled step.

    Only bounded semantic digests, closed dispositions, one bounded exit code, bounded diagnostic
    codes, and allowlisted nonnegative integer metric samples are retained. No path, raw stderr,
    credential, source text, or unrestricted child output can be expressed by this record.
    """

    step: ExecutionStep
    disposition: str
    request_digest: str
    process_disposition: str | None = None
    harness_outcome: str | None = None
    exit_code: int | None = None
    evidence_completeness: str | None = None
    result_digest: str | None = None
    diagnostics: tuple[str, ...] = ()
    metrics: tuple[tuple[str, int], ...] = ()
    observation_digest_value: str = ""

    def __post_init__(self) -> None:
        if not isinstance(self.step, ExecutionStep):
            raise _reject("observation step must be an ExecutionStep")
        _choice(self.disposition, OBSERVATION_DISPOSITIONS, "observation disposition")
        _digest(self.request_digest, "observation request_digest")
        if self.request_digest != self.step.request_digest:
            raise _reject("observation is not bound to its scheduled request")
        codes = tuple(self.diagnostics)
        if len(codes) > MAX_DIAGNOSTIC_CODES:
            raise _reject("observation diagnostics are outside their bound")
        for code in codes:
            if not isinstance(code, str) or _DIAGNOSTIC_CODE.fullmatch(code) is None:
                raise _reject("observation diagnostic is not a bounded code")
        if len(set(codes)) != len(codes):
            raise _reject("observation diagnostics contain a duplicate")
        object.__setattr__(self, "diagnostics", tuple(sorted(codes)))
        if self.exit_code is not None and not EXIT_CODE_MIN <= self.exit_code <= EXIT_CODE_MAX:
            raise _reject("observation exit code is outside its bound")
        if self.result_digest is not None:
            _digest(self.result_digest, "observation result_digest")
        for name, choices in (
            ("process_disposition", PROCESS_DISPOSITIONS),
            ("harness_outcome", REAL_TIME_OUTCOMES),
            ("evidence_completeness", _EVIDENCE_COMPLETENESS),
        ):
            member = getattr(self, name)
            if member is not None:
                _choice(str(member), choices, f"observation {name}")
        if self.disposition == OBSERVED:
            if self.process_disposition != "exited" or self.exit_code != 0:
                raise _reject("an observed step must be a clean exited run")
            _choice(str(self.harness_outcome), REAL_TIME_OUTCOMES, "observation harness outcome")
            _choice(
                str(self.evidence_completeness),
                _EVIDENCE_COMPLETENESS,
                "observation evidence completeness",
            )
            _digest(str(self.result_digest), "observation result_digest")
            object.__setattr__(self, "metrics", self._validated_metrics())
        else:
            if tuple(self.metrics):
                raise _reject("a non-observed step may not carry a sample")
            object.__setattr__(self, "metrics", ())
            if self.disposition != "failed" and self.result_digest is not None:
                raise _reject("only a failed step may bind a refused result")
        expected = self.expected_digest
        if self.observation_digest_value == "":
            object.__setattr__(self, "observation_digest_value", expected)
        elif self.observation_digest_value != expected:
            raise _reject("observation digest differs from its members")

    def _validated_metrics(self) -> tuple[tuple[str, int], ...]:
        items = _sequence(self.metrics, "metric samples", maximum=MAX_METRICS_PER_STEP)
        result: list[tuple[str, int]] = []
        for item in items:
            if isinstance(item, str) or not isinstance(item, Sequence) or len(item) != 2:
                raise _reject("metric samples contain an invalid pair")
            result.append(
                (_identifier(item[0], "metric identifier"), _uint(item[1], "metric sample"))
            )
        if len({key for key, _ in result}) != len(result):
            raise _reject("metric samples contain a duplicate metric")
        return tuple(sorted(result))

    @property
    def expected_digest(self) -> str:
        return observation_digest(
            self.step,
            self.disposition,
            self.process_disposition,
            self.harness_outcome,
            self.exit_code,
            self.evidence_completeness,
            self.request_digest,
            self.result_digest,
            self.diagnostics,
            self.metrics,
        )

    @property
    def observed(self) -> bool:
        return self.disposition == OBSERVED

    def to_canonical(self) -> dict[str, object]:
        return {
            "step": self.step.to_canonical(),
            "disposition": self.disposition,
            "process_disposition": self.process_disposition,
            "harness_outcome": self.harness_outcome,
            "exit_code": self.exit_code,
            "evidence_completeness": self.evidence_completeness,
            "request_digest": self.request_digest,
            "result_digest": self.result_digest,
            "diagnostics": list(self.diagnostics),
            "metrics": _members(self.metrics, "metric"),
            "observation_digest": self.observation_digest_value,
        }

    @classmethod
    def from_mapping(cls, value: object) -> StepObservation:
        data = _closed(value, {*_OBSERVATION_MEMBERS, "observation_digest"}, "step observation")
        codes = _sequence(
            data["diagnostics"], "observation diagnostics", maximum=MAX_DIAGNOSTIC_CODES, allow_empty=True
        )
        samples = _sequence(
            data["metrics"], "metric samples", maximum=MAX_METRICS_PER_STEP, allow_empty=True
        )
        pairs: list[tuple[str, int]] = []
        for item in samples:
            member = _closed(item, {"metric_id", "value"}, "metric sample")
            pairs.append((member["metric_id"], member["value"]))
        return cls(
            step=ExecutionStep.from_mapping(data["step"]),
            disposition=data["disposition"],
            request_digest=data["request_digest"],
            process_disposition=data["process_disposition"],
            harness_outcome=data["harness_outcome"],
            exit_code=data["exit_code"],
            evidence_completeness=data["evidence_completeness"],
            result_digest=data["result_digest"],
            diagnostics=tuple(codes),
            metrics=tuple(pairs),
            observation_digest_value=data["observation_digest"],
        )


# ---------------------------------------------------------------------------
# Frozen schedule
# ---------------------------------------------------------------------------


def schedule_identity(
    plan_digest: str,
    identity: ExperimentIdentity,
    cases: Sequence[AxisCase],
    steps: Sequence[ExecutionStep],
    matrix: CaseRequestMatrix,
) -> dict[str, object]:
    return {
        "version": EXECUTION_CONTRACT_VERSION,
        "plan_digest": plan_digest,
        "identity_digest": identity.digest,
        "cases": [item.case_digest for item in cases],
        "steps": [item.step_digest_value for item in steps],
        "matrix_digest": matrix.matrix_digest_value,
    }


def schedule_digest(
    plan_digest: str,
    identity: ExperimentIdentity,
    cases: Sequence[AxisCase],
    steps: Sequence[ExecutionStep],
    matrix: CaseRequestMatrix,
) -> str:
    """Content identity of one canonical execution schedule."""
    return canonical_digest(schedule_identity(plan_digest, identity, cases, steps, matrix))


@dataclass(frozen=True, slots=True)
class ExecutionSchedule:
    """The one immutable schedule a plan, one closed case set, and one matrix produce.

    Building it performs no effect: it reads the validated plan and the injected case-request matrix
    and refuses a plan whose declared budgets cannot hold, or a matrix that does not bind every
    selected case to its own repetition-complete request set, before any executor exists.
    """

    plan_digest: str
    identity: ExperimentIdentity
    cases: tuple[AxisCase, ...]
    steps: tuple[ExecutionStep, ...]
    matrix: CaseRequestMatrix
    schedule_digest_value: str = ""

    def __post_init__(self) -> None:
        _digest(self.plan_digest, "schedule plan_digest")
        if not isinstance(self.identity, ExperimentIdentity):
            raise _reject("schedule identity must be an ExperimentIdentity")
        if not isinstance(self.matrix, CaseRequestMatrix):
            raise _reject("schedule matrix must be a CaseRequestMatrix")
        cases = _sequence(self.cases, "schedule cases", maximum=MAX_STEPS)
        steps = _sequence(self.steps, "schedule steps", maximum=MAX_STEPS)
        if any(not isinstance(item, AxisCase) for item in cases):
            raise _reject("schedule cases contain an invalid member")
        if any(not isinstance(item, ExecutionStep) for item in steps):
            raise _reject("schedule steps contain an invalid member")
        if len({item.case_digest for item in cases}) != len(cases):
            raise _reject("schedule cases contain a duplicate")
        if [item.sequence for item in steps] != list(range(1, len(steps) + 1)):
            raise _reject("schedule sequences are not contiguous and ordered")
        if len({item.step_digest_value for item in steps}) != len(steps):
            raise _reject("schedule steps contain a duplicate")
        if {item.case_digest for item in cases} != set(self.matrix.case_digests):
            raise _reject("schedule cases differ from the matrix bindings")
        for step in steps:
            binding = self.matrix.binding_for(step.case_digest)
            repetition = 1 if step.is_warmup else step.repetition
            if repetition > len(binding.request_digests):
                raise _reject("schedule step cites a repetition its case does not own")
            if step.request_digest != binding.request_digests[repetition - 1]:
                raise _reject("schedule step cites a request its own case does not own")
        object.__setattr__(self, "cases", cases)
        object.__setattr__(self, "steps", steps)
        expected = self.expected_digest
        if self.schedule_digest_value == "":
            object.__setattr__(self, "schedule_digest_value", expected)
        elif self.schedule_digest_value != expected:
            raise _reject("schedule digest differs from its members")

    @property
    def expected_digest(self) -> str:
        return schedule_digest(self.plan_digest, self.identity, self.cases, self.steps, self.matrix)

    @property
    def warmup_steps(self) -> tuple[ExecutionStep, ...]:
        return tuple(item for item in self.steps if item.kind is StepKind.WARMUP)

    @property
    def measured_steps(self) -> tuple[ExecutionStep, ...]:
        return tuple(item for item in self.steps if item.kind is StepKind.MEASURED)

    def request_for(self, step: ExecutionStep) -> RealTimeRequest:
        """The single request this step's own case owns for this step's repetition."""
        if not isinstance(step, ExecutionStep):
            raise _reject("schedule request lookup requires an ExecutionStep")
        if step.case_digest not in {item.case_digest for item in self.cases}:
            raise _reject("schedule step cites an unknown case")
        binding = self.matrix.binding_for(step.case_digest)
        return binding.request_for(1 if step.is_warmup else step.repetition)

    def to_canonical(self) -> dict[str, object]:
        return {
            "version": EXECUTION_CONTRACT_VERSION,
            "plan_digest": self.plan_digest,
            "identity": self.identity.to_canonical(),
            "cases": [item.to_canonical() for item in self.cases],
            "steps": [item.to_canonical() for item in self.steps],
            "matrix": self.matrix.to_canonical(),
            "schedule_digest": self.schedule_digest_value,
        }


# ---------------------------------------------------------------------------
# Calibration record
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class CalibrationRecord:
    """One metric-and-case calibration: the exact pair, and the contract's answer for it."""

    case_digest: str
    metric: MetricDefinition
    pair: CalibrationPair
    calibration: CalibratedObservation

    def __post_init__(self) -> None:
        _digest(self.case_digest, "calibration case_digest")
        if not isinstance(self.metric, MetricDefinition):
            raise _reject("calibration metric must be a MetricDefinition")
        if not isinstance(self.pair, CalibrationPair):
            raise _reject("calibration pair must be a CalibrationPair")
        if not isinstance(self.calibration, CalibratedObservation):
            raise _reject("calibration must be a CalibratedObservation")
        if self.pair.metric.metric_id != self.metric.metric_id:
            raise _reject("calibration metric differs from its pair")
        if self.calibration.pair_digest != self.pair.digest:
            raise _reject("calibration does not bind its own pair")

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    def to_canonical(self) -> dict[str, object]:
        return {
            "case_digest": self.case_digest,
            "metric": self.metric.to_canonical(),
            "pair": self.pair.to_canonical(),
            "calibration": self.calibration.to_canonical(),
        }

    @classmethod
    def from_mapping(cls, value: object) -> CalibrationRecord:
        data = _closed(
            value, {"case_digest", "metric", "pair", "calibration"}, "calibration record"
        )
        return cls(
            case_digest=data["case_digest"],
            metric=MetricDefinition.from_mapping(data["metric"]),
            pair=CalibrationPair.from_mapping(data["pair"]),
            calibration=CalibratedObservation.from_mapping(data["calibration"]),
        )


# ---------------------------------------------------------------------------
# Execution evidence record
# ---------------------------------------------------------------------------


def execution_record_identity(
    plan_digest: str,
    identity: ExperimentIdentity,
    schedule_digest_value: str,
    matrix_evidence: Sequence[CaseRequestEvidence],
    matrix_digest_value: str,
    observations: Sequence[StepObservation],
    calibrations: Sequence[CalibrationRecord],
    warmup_step_count: int,
    measured_step_count: int,
    observed_step_count: int,
    excluded_warmup_count: int,
) -> dict[str, object]:
    return {
        "version": EXECUTION_CONTRACT_VERSION,
        "plan_digest": plan_digest,
        "identity_digest": identity.digest,
        "schedule_digest": schedule_digest_value,
        "matrix_digest": matrix_digest_value,
        "observations": [item.observation_digest_value for item in observations],
        "calibrations": [item.digest for item in calibrations],
        "warmup_step_count": warmup_step_count,
        "measured_step_count": measured_step_count,
        "observed_step_count": observed_step_count,
        "excluded_warmup_count": excluded_warmup_count,
    }


@dataclass(frozen=True, slots=True)
class PerformanceExecutionRecord:
    """One replay-comparable execution-evidence record.

    The record is closed and bounded: unknown members, duplicate or reordered sequence identities,
    gaps, mixed plans, mixed cases, an incomplete or inconsistent case-request matrix, and
    inconsistent counts are all refused. The retained matrix projection and its digest let a reviewer
    reconstruct which request every step of every case was served without storing any request source
    text. It carries no verdict, no defect, no finding, and no acceptance authority.
    """

    version: str
    plan_digest: str
    identity: ExperimentIdentity
    schedule_digest_value: str
    matrix_evidence: tuple[CaseRequestEvidence, ...]
    matrix_digest_value: str
    observations: tuple[StepObservation, ...]
    calibrations: tuple[CalibrationRecord, ...]
    warmup_step_count: int
    measured_step_count: int
    observed_step_count: int
    excluded_warmup_count: int
    record_digest: str = ""

    def __post_init__(self) -> None:
        if self.version != EXECUTION_CONTRACT_VERSION:
            raise _reject("unsupported execution contract version")
        _digest(self.plan_digest, "record plan_digest")
        if not isinstance(self.identity, ExperimentIdentity):
            raise _reject("record identity must be an ExperimentIdentity")
        _digest(self.schedule_digest_value, "record schedule_digest")
        matrix_evidence = _sequence(self.matrix_evidence, "matrix bindings", maximum=MAX_STEPS)
        if any(not isinstance(item, CaseRequestEvidence) for item in matrix_evidence):
            raise _reject("matrix bindings contain an invalid member")
        if len({item.case_digest for item in matrix_evidence}) != len(matrix_evidence):
            raise _reject("request_binding_duplicate")
        served: set[str] = set()
        for item in matrix_evidence:
            for digest in item.request_digests:
                if digest in served:
                    raise _reject("request_shared_across_cases")
                served.add(digest)
        _digest(self.matrix_digest_value, "matrix digest")
        if self.matrix_digest_value != case_request_matrix_digest(matrix_evidence):
            raise _reject("matrix digest differs from its bindings")
        observations = _sequence(self.observations, "observations", maximum=MAX_STEPS)
        if any(not isinstance(item, StepObservation) for item in observations):
            raise _reject("observations contain an invalid member")
        sequences = [item.step.sequence for item in observations]
        if sequences != list(range(1, len(observations) + 1)):
            raise _reject("observation sequences are not contiguous and ordered")
        if len({item.step.step_digest_value for item in observations}) != len(observations):
            raise _reject("observations contain a duplicate step")
        if len({item.observation_digest_value for item in observations}) != len(observations):
            raise _reject("observations contain a duplicate")
        case_digests = {item.step.case_digest for item in observations}
        evidence_by_case = {item.case_digest: item for item in matrix_evidence}
        if case_digests != set(evidence_by_case):
            raise _reject("record observations differ from the matrix cases")
        for observation in observations:
            step = observation.step
            binding = evidence_by_case[step.case_digest]
            repetition = 1 if step.is_warmup else step.repetition
            if repetition > len(binding.request_digests):
                raise _reject("record observation cites a repetition its case does not own")
            if observation.request_digest != binding.request_digests[repetition - 1]:
                raise _reject("record observation cites a request its case does not own")
        warmup = sum(1 for item in observations if item.step.kind is StepKind.WARMUP)
        measured = len(observations) - warmup
        observed = sum(1 for item in observations if item.observed)
        excluded = sum(
            1 for item in observations if item.step.kind is StepKind.WARMUP and item.observed
        )
        for name, stated, derived in (
            ("warmup_step_count", self.warmup_step_count, warmup),
            ("measured_step_count", self.measured_step_count, measured),
            ("observed_step_count", self.observed_step_count, observed),
            ("excluded_warmup_count", self.excluded_warmup_count, excluded),
        ):
            _uint(stated, name, maximum=MAX_STEPS)
            if stated != derived:
                raise _reject(f"{name} disagrees with the observations")
        calibrations = _sequence(
            self.calibrations, "calibrations", maximum=MAX_CALIBRATIONS, allow_empty=True
        )
        if any(not isinstance(item, CalibrationRecord) for item in calibrations):
            raise _reject("calibrations contain an invalid member")
        if len({item.digest for item in calibrations}) != len(calibrations):
            raise _reject("calibrations contain a duplicate")
        grouped: dict[str, set[str]] = {}
        for item in calibrations:
            if item.case_digest not in case_digests:
                raise _reject("calibration cites an unknown case")
            if item.pair.plan_digest != self.plan_digest:
                raise _reject("calibration pair cites a different plan")
            if item.pair.identity.digest != self.identity.digest:
                raise _reject("calibration pair cites a different identity")
            grouped.setdefault(item.case_digest, set()).add(item.metric.metric_id)
        metric_sets = {frozenset(members) for members in grouped.values()}
        if len(metric_sets) > 1:
            raise _reject("calibrations mix cases with different metric sets")
        if len(grouped) != len(case_digests):
            raise _reject("calibrations do not cover every scheduled case")
        object.__setattr__(self, "matrix_evidence", matrix_evidence)
        object.__setattr__(self, "observations", observations)
        object.__setattr__(self, "calibrations", calibrations)
        expected = canonical_digest(
            execution_record_identity(
                self.plan_digest,
                self.identity,
                self.schedule_digest_value,
                matrix_evidence,
                self.matrix_digest_value,
                observations,
                calibrations,
                warmup,
                measured,
                observed,
                excluded,
            )
        )
        if self.record_digest == "":
            object.__setattr__(self, "record_digest", expected)
        elif self.record_digest != expected:
            raise _reject("record digest differs from its members")

    @property
    def digest(self) -> str:
        return self.record_digest

    @property
    def warmup_observations(self) -> tuple[StepObservation, ...]:
        return tuple(item for item in self.observations if item.step.kind is StepKind.WARMUP)

    @property
    def measured_observations(self) -> tuple[StepObservation, ...]:
        return tuple(item for item in self.observations if item.step.kind is StepKind.MEASURED)

    def to_canonical(self) -> dict[str, object]:
        return {
            "version": EXECUTION_CONTRACT_VERSION,
            "plan_digest": self.plan_digest,
            "identity": self.identity.to_canonical(),
            "schedule_digest": self.schedule_digest_value,
            "matrix": {
                "version": EXECUTION_CONTRACT_VERSION,
                "bindings": [item.to_canonical() for item in self.matrix_evidence],
                "matrix_digest": self.matrix_digest_value,
            },
            "observations": [item.to_canonical() for item in self.observations],
            "calibrations": [item.to_canonical() for item in self.calibrations],
            "warmup_step_count": self.warmup_step_count,
            "measured_step_count": self.measured_step_count,
            "observed_step_count": self.observed_step_count,
            "excluded_warmup_count": self.excluded_warmup_count,
            "record_digest": self.record_digest,
        }

    @classmethod
    def from_mapping(cls, value: object) -> PerformanceExecutionRecord:
        data = _closed(
            value,
            {
                "version",
                "plan_digest",
                "identity",
                "schedule_digest",
                "matrix",
                "observations",
                "calibrations",
                "warmup_step_count",
                "measured_step_count",
                "observed_step_count",
                "excluded_warmup_count",
                "record_digest",
            },
            "execution record",
        )
        matrix = _closed(
            data["matrix"], {"version", "bindings", "matrix_digest"}, "case-request matrix"
        )
        if matrix["version"] != EXECUTION_CONTRACT_VERSION:
            raise _reject("unsupported execution contract version")
        bindings = _sequence(matrix["bindings"], "matrix bindings", maximum=MAX_STEPS)
        return cls(
            version=data["version"],
            plan_digest=data["plan_digest"],
            identity=ExperimentIdentity.from_mapping(data["identity"]),
            schedule_digest_value=data["schedule_digest"],
            matrix_evidence=tuple(CaseRequestEvidence.from_mapping(item) for item in bindings),
            matrix_digest_value=matrix["matrix_digest"],
            observations=tuple(
                StepObservation.from_mapping(item)
                for item in _sequence(
                    data["observations"], "observations", maximum=MAX_STEPS, allow_empty=True
                )
            ),
            calibrations=tuple(
                CalibrationRecord.from_mapping(item)
                for item in _sequence(
                    data["calibrations"], "calibrations", maximum=MAX_CALIBRATIONS, allow_empty=True
                )
            ),
            warmup_step_count=data["warmup_step_count"],
            measured_step_count=data["measured_step_count"],
            observed_step_count=data["observed_step_count"],
            excluded_warmup_count=data["excluded_warmup_count"],
            record_digest=data["record_digest"],
        )


# ---------------------------------------------------------------------------
# Injected effect boundary
# ---------------------------------------------------------------------------


@runtime_checkable
class ProbeStepExecutor(Protocol):
    """Serve one pinned request once, under one probe measurement condition.

    The executor is the only effect the runner can reach. It receives the exact request object the
    schedule pinned to the step and a :class:`ProbeMode`; it cannot receive a mutated request,
    because the runner never builds one.
    """

    def __call__(self, request: RealTimeRequest, *, probe_mode: ProbeMode) -> RealTimeResult: ...


MetricExtractor = Callable[[RealTimeResult], Mapping[str, int]]
"""An allowlisted projection of one admitted result onto closed integer metric samples."""


@dataclass(frozen=True, slots=True)
class CalibrationRunConfiguration:
    """The tolerance and order-effect ceilings the caller declares before observing anything."""

    tolerance_numerator: int
    tolerance_denominator: int
    max_order_effect: int

    def __post_init__(self) -> None:
        _uint(self.tolerance_numerator, "tolerance numerator")
        _uint(self.tolerance_denominator, "tolerance denominator", positive=True)
        _uint(self.max_order_effect, "max_order_effect")
        if self.tolerance_numerator > self.tolerance_denominator:
            raise _reject("tolerance must not exceed one")


# ---------------------------------------------------------------------------
# Schedule construction
# ---------------------------------------------------------------------------


def _admit_cases(
    plan: PerformancePlan, case_values: Sequence[Mapping[str, int]]
) -> tuple[AxisCase, ...]:
    """Admit the closed case set the caller chose from the plan's own axis expansion."""
    if len(case_values) > plan.budgets.max_cases:
        raise _reject("case_count_exceeds_budget")
    axis_ids = [axis.axis_id for axis in plan.axes]
    allowed = {tuple(sorted(item)) for item in expand_performance_axes(plan)}
    cases: list[AxisCase] = []
    for item in case_values:
        if not isinstance(item, Mapping):
            raise _reject("case_values_required")
        if {key for key in item} != set(axis_ids):
            raise _reject("case_axis_members_invalid")
        try:
            pairs = tuple(sorted((key, _uint(value, "axis value")) for key, value in item.items()))
        except PerformanceExecutionError as error:
            raise _reject("case_axis_value_out_of_range") from error
        if pairs not in allowed:
            raise _reject("case_axis_value_out_of_range")
        case = AxisCase(pairs)
        if any(case.case_digest == existing.case_digest for existing in cases):
            raise _reject("case_duplicate")
        cases.append(case)
    return tuple(cases)


def _admit_binding_requests(plan: PerformancePlan, binding: CaseRequestBinding) -> None:
    """Validate one case's own request set against the plan, independently of every other case."""
    identity = plan.identity
    if len(binding.requests) != plan.repetitions.repetitions:
        raise _reject("request_repetition_conflict")
    for request in binding.requests:
        measurement = request.data["measurement"]
        process = request.data["process"]
        if (
            request.data["executable"]["executable_digest"] != identity.executable_digest
            or measurement["workload_digest"] != identity.workload_digest
            or measurement["probe_digest"] != identity.probe_digest
            or measurement["seed"] != identity.seed
        ):
            raise _reject("request_identity_conflict")
        if measurement["repetition_count"] != plan.repetitions.repetitions:
            raise _reject("request_repetition_conflict")
        if measurement["warmup_iterations"] != plan.warmup.iterations:
            raise _reject("request_warmup_conflict")
        if measurement["max_messages"] > plan.budgets.max_messages_per_case:
            raise _reject("request_message_budget_conflict")
        if process["timeout_ms"] > plan.budgets.max_elapsed_ms:
            raise _reject("request_elapsed_budget_conflict")
        if process["max_stdout_bytes"] > plan.budgets.max_output_bytes:
            raise _reject("request_output_budget_conflict")


def _admit_matrix(
    plan: PerformancePlan, cases: Sequence[AxisCase], matrix: object
) -> CaseRequestMatrix:
    """Close the case-request matrix over the admitted case set before any effect exists.

    Every selected case must own exactly one binding, every binding must cite the exact canonical
    case, and no request may be shared between two cases. A binding that cites a case the caller did
    not select, a case whose axis values differ, or another case's request is refused here.
    """
    if not isinstance(matrix, CaseRequestMatrix):
        raise _reject("case_request_matrix_required")
    if sum(len(item.requests) for item in matrix.bindings) > MAX_STEPS:
        raise _reject("request_count_exceeds_bound")
    selected = {item.case_digest: item for item in cases}
    allowed = {tuple(sorted(item)) for item in expand_performance_axes(plan)}
    axis_ids = {axis.axis_id for axis in plan.axes}
    for binding in matrix.bindings:
        case = selected.get(binding.case_digest)
        if case is not None:
            if binding.case != case:
                raise _reject("request_binding_case_mismatch")
            _admit_binding_requests(plan, binding)
            continue
        values = tuple(binding.case.values)
        if {key for key, _ in values} == axis_ids and values not in allowed:
            raise _reject("request_binding_case_mismatch")
        raise _reject("request_binding_unknown_case")
    if {item.case_digest for item in matrix.bindings} != set(selected):
        raise _reject("request_binding_incomplete")
    return matrix


def _recheck_plan_budgets(plan: PerformancePlan) -> None:
    """Re-derive the plan's own budget invariants before any effect is scheduled.

    A validated :class:`PerformancePlan` already enforces these, and a frozen dataclass is not
    supposed to change after construction. Re-deriving them here means a plan whose members were
    rewritten after validation is still refused before a single step is served.
    """
    if len(expand_performance_axes(plan)) > plan.budgets.max_cases:
        raise _reject("case_count_exceeds_budget")
    contention = next(
        (axis.maximum for axis in plan.axes if axis.kind is AxisKind.HOST_CONTENTION), 0
    )
    duration = next(
        (axis.maximum for axis in plan.axes if axis.kind is AxisKind.SUSTAINED_DURATION), 0
    )
    if contention > plan.budgets.max_workers:
        raise _reject("plan_worker_budget_conflict")
    if duration > plan.budgets.max_elapsed_ms:
        raise _reject("plan_duration_budget_conflict")


def build_execution_schedule(
    plan: PerformancePlan,
    case_values: Sequence[Mapping[str, int]],
    matrix: CaseRequestMatrix,
    configuration: CalibrationRunConfiguration,
) -> ExecutionSchedule:
    """Freeze the one canonical schedule for one plan, one closed case set, and one matrix.

    Every budget, binding, and identity check happens here, before any executor exists: a run whose
    declared budgets cannot hold, or whose matrix does not give every selected case its own
    repetition-complete request set, never reaches an effect. Warmup steps are served by their owning
    case's repetition-one request -- the same pinned workload with its observations excluded -- and
    each measured repetition is served by the single request of that same case that cites it, in both
    probe modes.
    """
    if not isinstance(plan, PerformancePlan):
        raise _reject("plan_required")
    if isinstance(case_values, (str, bytes, Mapping)) or not isinstance(case_values, Sequence):
        raise _reject("case_values_required")
    if not isinstance(matrix, CaseRequestMatrix):
        raise _reject("case_request_matrix_required")
    if not isinstance(configuration, CalibrationRunConfiguration):
        raise _reject("configuration_required")
    if not case_values:
        raise _reject("case_values_required")
    if not matrix.bindings:
        raise _reject("case_request_matrix_required")

    cases = _admit_cases(plan, case_values)
    _recheck_plan_budgets(plan)
    admitted = _admit_matrix(plan, cases, matrix)
    steps = len(cases) * (plan.warmup.iterations + 2 * plan.repetitions.repetitions)
    if steps > MAX_STEPS:
        raise _reject("step_count_exceeds_bound")
    if len(cases) * len(plan.metrics) > MAX_CALIBRATIONS:
        raise _reject("calibration_count_exceeds_bound")

    modes = (
        (ProbeMode.OFF, ProbeMode.ON)
        if plan.repetitions.interleaving.endswith("off_first")
        else (ProbeMode.ON, ProbeMode.OFF)
    )
    schedule: list[ExecutionStep] = []
    for case in cases:
        binding = admitted.binding_for(case.case_digest)
        warmup_digest = binding.request_for(1).digest
        for warmup_index in range(1, plan.warmup.iterations + 1):
            schedule.append(
                ExecutionStep(
                    sequence=len(schedule) + 1,
                    case_digest=case.case_digest,
                    kind=StepKind.WARMUP,
                    warmup_index=warmup_index,
                    repetition=0,
                    probe_mode=ProbeMode.OFF,
                    request_digest=warmup_digest,
                )
            )
        for repetition in range(1, plan.repetitions.repetitions + 1):
            request_digest = binding.request_for(repetition).digest
            for mode in modes:
                schedule.append(
                    ExecutionStep(
                        sequence=len(schedule) + 1,
                        case_digest=case.case_digest,
                        kind=StepKind.MEASURED,
                        warmup_index=0,
                        repetition=repetition,
                        probe_mode=mode,
                        request_digest=request_digest,
                    )
                )
    return ExecutionSchedule(plan.digest, plan.identity, cases, tuple(schedule), admitted)


# ---------------------------------------------------------------------------
# Collection
# ---------------------------------------------------------------------------


def _refuse(step: ExecutionStep, disposition: str, code: str) -> StepObservation:
    return StepObservation(
        step=step,
        disposition=disposition,
        request_digest=step.request_digest,
        diagnostics=(code,),
    )


def _extract(
    extractor: MetricExtractor, response: RealTimeResult, metric_ids: frozenset[str]
) -> tuple[tuple[str, int], ...] | None:
    """Project one admitted result onto allowlisted integer samples, or refuse the projection."""
    try:
        supplied = extractor(response)
    except Exception:  # noqa: BLE001 - an extractor failure is a refused step, never a zero
        return None
    if not isinstance(supplied, Mapping):
        return None
    retained: list[tuple[str, int]] = []
    for key, value in supplied.items():
        if not isinstance(key, str) or key not in metric_ids:
            return None
        if isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_INTEGER:
            return None
        retained.append((key, value))
    if not retained or len(retained) > MAX_METRICS_PER_STEP:
        return None
    return tuple(sorted(retained))


def _collect(
    step: ExecutionStep,
    request: RealTimeRequest,
    executor: ProbeStepExecutor,
    extractor: MetricExtractor,
    metric_ids: frozenset[str],
) -> StepObservation:
    """Admit or refuse one executor response against the exact request the step was served."""
    try:
        response = executor(request, probe_mode=step.probe_mode)
    except Exception:  # noqa: BLE001 - an executor failure is a refused step, never a zero
        return _refuse(step, "failed", "executor_raised")
    if not isinstance(response, RealTimeResult):
        return _refuse(step, "malformed", "result_type_invalid")
    try:
        served_digest = canonical_digest(dict(response.request))
    except (TypeError, ValueError):
        return _refuse(step, "mismatched", "request_binding_unreadable")
    if served_digest != step.request_digest:
        return _refuse(step, "mismatched", "request_binding_mismatch")
    try:
        data = dict(response.data)
        process = dict(data["process"])
        codes = tuple(data["diagnostics"]["codes"])
        disposition = data["process_disposition"]
        completeness = data["evidence_completeness"]
        identity_status = data["identity_status"]
        bound_identity = data.get("identity")
    except (KeyError, TypeError):
        return _refuse(step, "malformed", "result_members_invalid")
    if any(not isinstance(code, str) for code in codes):
        return _refuse(step, "malformed", "result_members_invalid")
    if disposition not in PROCESS_DISPOSITIONS or completeness not in _EVIDENCE_COMPLETENESS:
        return _refuse(step, "malformed", "result_members_invalid")
    retained_codes = codes[:MAX_DIAGNOSTIC_CODES]
    result_digest = canonical_digest(data)
    exit_code = process.get("exit_code")
    bounded_exit = exit_code if isinstance(exit_code, int) and not isinstance(exit_code, bool) else None
    if disposition != "exited":
        # The boundary refused, killed, or never started the run: no measurement exists, and no
        # friendly wrapper turns that into a sample.
        return StepObservation(
            step=step,
            disposition="failed",
            request_digest=step.request_digest,
            process_disposition=disposition,
            exit_code=bounded_exit,
            evidence_completeness=completeness,
            result_digest=result_digest,
            diagnostics=retained_codes,
        )
    if identity_status != "request_bound" or not isinstance(bound_identity, Mapping):
        return _refuse(step, "mismatched", "request_binding_missing")
    if dict(bound_identity) != dict(request.identity):
        return _refuse(step, "mismatched", "request_binding_mismatch")
    if bounded_exit != 0:
        return StepObservation(
            step=step,
            disposition="failed",
            request_digest=step.request_digest,
            process_disposition=disposition,
            exit_code=bounded_exit,
            evidence_completeness=completeness,
            result_digest=result_digest,
            diagnostics=retained_codes,
        )
    run = data.get("run")
    if not isinstance(run, Mapping) or run.get("outcome") not in REAL_TIME_OUTCOMES:
        return _refuse(step, "malformed", "result_members_invalid")
    samples = _extract(extractor, response, metric_ids)
    if samples is None:
        return StepObservation(
            step=step,
            disposition="malformed",
            request_digest=step.request_digest,
            process_disposition=disposition,
            harness_outcome=str(run["outcome"]),
            exit_code=0,
            evidence_completeness=completeness,
            result_digest=result_digest,
            diagnostics=("metric_extraction_failed",),
        )
    return StepObservation(
        step=step,
        disposition=OBSERVED,
        request_digest=step.request_digest,
        process_disposition=disposition,
        harness_outcome=str(run["outcome"]),
        exit_code=0,
        evidence_completeness=completeness,
        result_digest=result_digest,
        diagnostics=retained_codes,
        metrics=samples,
    )


def _build_pair(
    plan: PerformancePlan,
    configuration: CalibrationRunConfiguration,
    metric: MetricDefinition,
    samples: Sequence[ObservationSample],
) -> CalibrationPair:
    return CalibrationPair(
        plan.digest,
        plan.identity,
        metric,
        plan.repetitions,
        tuple(samples),
        configuration.tolerance_numerator,
        configuration.tolerance_denominator,
        configuration.max_order_effect,
    )


def run_probe_calibration(
    plan: PerformancePlan,
    case_values: Sequence[Mapping[str, int]],
    matrix: CaseRequestMatrix,
    configuration: CalibrationRunConfiguration,
    *,
    executor: ProbeStepExecutor,
    metric_extractor: MetricExtractor,
) -> PerformanceExecutionRecord:
    """Serve the frozen schedule once and collect closed evidence and exact calibrations.

    Each step is served the request its own case owns for that step's repetition, so two differently
    labeled cases can never be handed the same stimulus. Nothing here interprets a result: warmups
    stay excluded, every calibration comes from the integrated :func:`calibrate_probe`, and a run
    whose budgets, bindings, or identity cannot hold is refused before the executor is called once.
    """
    if not callable(executor):
        raise _reject("executor_required")
    if not callable(metric_extractor):
        raise _reject("extractor_required")
    schedule = build_execution_schedule(plan, case_values, matrix, configuration)
    metric_ids = frozenset(item.metric_id for item in plan.metrics)

    observations = tuple(
        _collect(step, schedule.request_for(step), executor, metric_extractor, metric_ids)
        for step in schedule.steps
    )

    retained: dict[tuple[str, str, int, str], int] = {}
    for observation in observations:
        step = observation.step
        if step.kind is not StepKind.MEASURED or not observation.observed:
            continue
        for metric_id, value in observation.metrics:
            retained[(step.case_digest, step.probe_mode.value, step.repetition, metric_id)] = value

    calibrations: list[CalibrationRecord] = []
    for case in schedule.cases:
        for metric in plan.metrics:
            samples: list[ObservationSample] = []
            for step in schedule.measured_steps:
                if step.case_digest != case.case_digest:
                    continue
                stored = retained.get(
                    (case.case_digest, step.probe_mode.value, step.repetition, metric.metric_id)
                )
                if stored is not None:
                    samples.append(
                        ObservationSample(step.repetition, step.probe_mode.enabled, stored)
                    )
            pair = _build_pair(plan, configuration, metric, samples)
            calibrations.append(
                CalibrationRecord(case.case_digest, metric, pair, calibrate_probe(pair))
            )

    return PerformanceExecutionRecord(
        EXECUTION_CONTRACT_VERSION,
        plan.digest,
        plan.identity,
        schedule.schedule_digest_value,
        schedule.matrix.evidence,
        schedule.matrix.matrix_digest_value,
        observations,
        tuple(calibrations),
        len(schedule.warmup_steps),
        len(schedule.measured_steps),
        sum(1 for item in observations if item.observed),
        sum(1 for item in observations if item.step.kind is StepKind.WARMUP and item.observed),
    )
