"""Pure, deterministic contract for source-informed TCI performance experiments.

The records in this module describe experiments and interpret supplied observations.  They do
not execute TCI, inspect a host, call a model, retain evidence, classify oracle truth, or mutate
source.  Exact integer and rational arithmetic is used throughout the calibration boundary.
"""

from __future__ import annotations

import json
import math
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from enum import Enum
from itertools import product
from pathlib import PurePosixPath
from typing import Any, Final

from adversarial_testing.campaign.models import canonical_bytes, canonical_digest

PERFORMANCE_CONTRACT_VERSION: Final[str] = "1.0"
MAX_DOCUMENT_BYTES: Final[int] = 524_288
MAX_TEXT: Final[int] = 512
MAX_COLLECTION: Final[int] = 128
MAX_REPETITIONS: Final[int] = 1000
MAX_CASES: Final[int] = 100_000
MAX_INTEGER: Final[int] = 2**63 - 1

_IDENTIFIER = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._:-]{0,127}$")
_DIGEST = re.compile(r"^[0-9a-f]{64}$")
_COMMIT = re.compile(r"^[0-9a-f]{40}$")
_SOURCE_PATH = re.compile(r"^[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)*$")


class PerformanceContractError(ValueError):
    """Input is malformed, inconsistent, unbounded, or outside this closed contract."""


class AxisKind(str, Enum):
    RATE = "rate"
    BURST = "burst"
    JITTER = "jitter"
    SENDER_TIME_SKEW = "sender_time_skew"
    DUPLICATE_PERCENT = "duplicate_percent"
    REORDER_PERCENT = "reorder_percent"
    SUSTAINED_DURATION = "sustained_duration"
    HOST_CONTENTION = "host_contention"
    RECOVERY = "recovery"


class MetricDirection(str, Enum):
    LOWER_IS_BETTER = "lower_is_better"
    HIGHER_IS_BETTER = "higher_is_better"


class CalibrationClassification(str, Enum):
    NEGLIGIBLE = "negligible"
    MATERIAL = "material"
    INCONCLUSIVE = "inconclusive"


class EnvelopeDisposition(str, Enum):
    CONTRACT_PASS = "contract_pass"
    CONTRACT_FAILURE = "contract_failure"
    OBSERVED_ENVELOPE = "observed_envelope"
    TRANSITION = "transition"
    SATURATION = "saturation"
    DEGRADATION = "degradation"
    RECOVERY = "recovery"
    INCONCLUSIVE = "inconclusive"


class PredicateOperator(str, Enum):
    AT_MOST = "at_most"
    AT_LEAST = "at_least"
    EQUAL = "equal"


_AXIS_UNITS: Final[Mapping[AxisKind, frozenset[str]]] = {
    AxisKind.RATE: frozenset({"messages_per_second"}),
    AxisKind.BURST: frozenset({"messages"}),
    AxisKind.JITTER: frozenset({"nanoseconds"}),
    AxisKind.SENDER_TIME_SKEW: frozenset({"nanoseconds"}),
    AxisKind.DUPLICATE_PERCENT: frozenset({"basis_points"}),
    AxisKind.REORDER_PERCENT: frozenset({"basis_points"}),
    AxisKind.SUSTAINED_DURATION: frozenset({"milliseconds"}),
    AxisKind.HOST_CONTENTION: frozenset({"workers"}),
    AxisKind.RECOVERY: frozenset({"milliseconds"}),
}
_METRIC_UNITS: Final[frozenset[str]] = frozenset(
    {"nanoseconds", "microseconds", "messages_per_second", "basis_points", "count"}
)


def _closed(value: object, fields: set[str], label: str) -> dict[str, Any]:
    if not isinstance(value, Mapping) or set(value) != fields:
        raise PerformanceContractError(f"{label} members differ from the closed contract")
    if any(not isinstance(key, str) for key in value):
        raise PerformanceContractError(f"{label} keys must be strings")
    return dict(value)


def _identifier(value: object, label: str) -> str:
    if not isinstance(value, str) or _IDENTIFIER.fullmatch(value) is None:
        raise PerformanceContractError(f"{label} is not a bounded identifier")
    return value


def _digest(value: object, label: str) -> str:
    if not isinstance(value, str) or _DIGEST.fullmatch(value) is None:
        raise PerformanceContractError(f"{label} is not a lowercase SHA-256 digest")
    return value


def _uint(value: object, label: str, *, positive: bool = False, maximum: int = MAX_INTEGER) -> int:
    minimum = 1 if positive else 0
    if isinstance(value, bool) or not isinstance(value, int) or not minimum <= value <= maximum:
        raise PerformanceContractError(f"{label} is outside its integer bound")
    return value


def _text(value: object, label: str, *, minimum: int = 1) -> str:
    if (
        not isinstance(value, str)
        or not minimum <= len(value) <= MAX_TEXT
        or value != value.strip()
        or any(ord(character) < 0x20 for character in value)
    ):
        raise PerformanceContractError(f"{label} is not bounded normalized text")
    return value


def _items(value: object, label: str, *, allow_empty: bool = False) -> tuple[Any, ...]:
    if isinstance(value, (str, bytes)) or not isinstance(value, Sequence):
        raise PerformanceContractError(f"{label} must be a sequence")
    result = tuple(value)
    minimum = 0 if allow_empty else 1
    if not minimum <= len(result) <= MAX_COLLECTION:
        raise PerformanceContractError(f"{label} is outside its collection bound")
    return result


def _enum(enum_type: type[Enum], value: object, label: str) -> Any:
    try:
        return enum_type(value)
    except (TypeError, ValueError) as exc:
        raise PerformanceContractError(f"{label} is unknown") from exc


def _source_location(value: object) -> str:
    text = _text(value, "source location")
    if (
        _SOURCE_PATH.fullmatch(text) is None
        or PurePosixPath(text).is_absolute()
        or ".." in PurePosixPath(text).parts
        or ":" in text
        or "//" in text
    ):
        raise PerformanceContractError("source location must be a repository-relative path")
    return text


def _pairs(pairs: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in pairs:
        if key in result:
            raise PerformanceContractError("duplicate JSON member")
        result[key] = value
    return result


def parse_performance_document(data: bytes) -> dict[str, Any]:
    """Decode one bounded strict JSON object without consulting paths or external state."""
    if not isinstance(data, bytes) or not 0 < len(data) <= MAX_DOCUMENT_BYTES:
        raise PerformanceContractError("document is outside the byte budget")
    try:
        value = json.loads(
            data.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=lambda _: _bad_number()
        )
    except (UnicodeDecodeError, json.JSONDecodeError, PerformanceContractError) as exc:
        raise PerformanceContractError("document is not strict UTF-8 JSON") from exc
    if not isinstance(value, dict):
        raise PerformanceContractError("document must be an object")
    canonical_bytes(value)
    return value


def _bad_number() -> None:
    raise PerformanceContractError("non-finite numbers are forbidden")


@dataclass(frozen=True, slots=True)
class SourceReference:
    source_commit: str
    location: str
    line_start: int
    line_end: int

    def __post_init__(self) -> None:
        if not isinstance(self.source_commit, str) or _COMMIT.fullmatch(self.source_commit) is None:
            raise PerformanceContractError("source_commit must be a pinned 40-hex commit")
        _source_location(self.location)
        _uint(self.line_start, "line_start", positive=True, maximum=10_000_000)
        _uint(self.line_end, "line_end", positive=True, maximum=10_000_000)
        if self.line_end < self.line_start:
            raise PerformanceContractError("source line range is reversed")

    def to_canonical(self) -> dict[str, object]:
        return {
            "source_commit": self.source_commit,
            "location": self.location,
            "line_start": self.line_start,
            "line_end": self.line_end,
        }

    @classmethod
    def from_mapping(cls, value: object) -> SourceReference:
        return cls(
            **_closed(
                value, {"source_commit", "location", "line_start", "line_end"}, "source reference"
            )
        )


@dataclass(frozen=True, slots=True)
class SourceInformedHypothesis:
    hypothesis_id: str
    references: tuple[SourceReference, ...]
    suspected_mechanism: str
    bounded_stimulus: str
    expected_observable: str
    counter_observation: str
    reduction_strategy: str

    def __post_init__(self) -> None:
        _identifier(self.hypothesis_id, "hypothesis_id")
        refs = _items(self.references, "references")
        if any(not isinstance(item, SourceReference) for item in refs):
            raise TypeError("references must contain SourceReference values")
        if len(
            {(item.source_commit, item.location, item.line_start, item.line_end) for item in refs}
        ) != len(refs):
            raise PerformanceContractError("references contain a duplicate")
        commits = {item.source_commit for item in refs}
        if len(commits) != 1:
            raise PerformanceContractError("hypothesis references must use one pinned commit")
        object.__setattr__(self, "references", refs)
        for name in (
            "suspected_mechanism",
            "bounded_stimulus",
            "expected_observable",
            "counter_observation",
            "reduction_strategy",
        ):
            _text(getattr(self, name), name, minimum=12)
        combined = " ".join(
            getattr(self, name).lower()
            for name in (
                "suspected_mechanism",
                "bounded_stimulus",
                "expected_observable",
                "counter_observation",
                "reduction_strategy",
            )
        )
        forbidden = (
            "accept finding",
            "apply patch",
            "execute command",
            "authorize integration",
            "oracle truth",
            "credential",
            "api key",
        )
        if any(token in combined for token in forbidden):
            raise PerformanceContractError(
                "hypothesis embeds prohibited authority or sensitive content"
            )
        if self.expected_observable.casefold() == self.counter_observation.casefold():
            raise PerformanceContractError("counter-observation must be independently falsifying")

    def to_canonical(self) -> dict[str, object]:
        return {
            "hypothesis_id": self.hypothesis_id,
            "references": [item.to_canonical() for item in self.references],
            "suspected_mechanism": self.suspected_mechanism,
            "bounded_stimulus": self.bounded_stimulus,
            "expected_observable": self.expected_observable,
            "counter_observation": self.counter_observation,
            "reduction_strategy": self.reduction_strategy,
        }

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    @classmethod
    def from_mapping(cls, value: object) -> SourceInformedHypothesis:
        fields = {
            "hypothesis_id",
            "references",
            "suspected_mechanism",
            "bounded_stimulus",
            "expected_observable",
            "counter_observation",
            "reduction_strategy",
        }
        data = _closed(value, fields, "source-informed hypothesis")
        data["references"] = tuple(
            SourceReference.from_mapping(item) for item in _items(data["references"], "references")
        )
        return cls(**data)


@dataclass(frozen=True, slots=True)
class PerformanceAxis:
    axis_id: str
    kind: AxisKind
    unit: str
    minimum: int
    maximum: int
    step: int

    def __post_init__(self) -> None:
        _identifier(self.axis_id, "axis_id")
        if not isinstance(self.kind, AxisKind):
            raise TypeError("kind must be AxisKind")
        if self.unit not in _AXIS_UNITS[self.kind]:
            raise PerformanceContractError("axis unit is incompatible with kind")
        _uint(self.minimum, "axis minimum")
        _uint(self.maximum, "axis maximum")
        _uint(self.step, "axis step", positive=True)
        if (
            self.minimum > self.maximum
            or (self.maximum - self.minimum) // self.step + 1 > MAX_CASES
        ):
            raise PerformanceContractError("axis is contradictory or unbounded")
        if (
            self.kind in {AxisKind.DUPLICATE_PERCENT, AxisKind.REORDER_PERCENT}
            and self.maximum > 10_000
        ):
            raise PerformanceContractError("percentage axis exceeds 100 percent")

    def values(self) -> tuple[int, ...]:
        return tuple(range(self.minimum, self.maximum + 1, self.step))

    def to_canonical(self) -> dict[str, object]:
        return {
            "axis_id": self.axis_id,
            "kind": self.kind.value,
            "unit": self.unit,
            "minimum": self.minimum,
            "maximum": self.maximum,
            "step": self.step,
        }

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    @classmethod
    def from_mapping(cls, value: object) -> PerformanceAxis:
        data = _closed(
            value, {"axis_id", "kind", "unit", "minimum", "maximum", "step"}, "performance axis"
        )
        data["kind"] = _enum(AxisKind, data["kind"], "axis kind")
        return cls(**data)


@dataclass(frozen=True, slots=True)
class ExperimentIdentity:
    source_commit: str
    build_digest: str
    executable_digest: str
    machine_digest: str
    configuration_digest: str
    resource_policy_digest: str
    workload_digest: str
    probe_digest: str
    seed: int

    def __post_init__(self) -> None:
        if not isinstance(self.source_commit, str) or _COMMIT.fullmatch(self.source_commit) is None:
            raise PerformanceContractError("source_commit must be a pinned 40-hex commit")
        for name in (
            "build_digest",
            "executable_digest",
            "machine_digest",
            "configuration_digest",
            "resource_policy_digest",
            "workload_digest",
            "probe_digest",
        ):
            _digest(getattr(self, name), name)
        _uint(self.seed, "seed")

    def to_canonical(self) -> dict[str, object]:
        return {
            name: getattr(self, name)
            for name in (
                "source_commit",
                "build_digest",
                "executable_digest",
                "machine_digest",
                "configuration_digest",
                "resource_policy_digest",
                "workload_digest",
                "probe_digest",
                "seed",
            )
        }

    @classmethod
    def from_mapping(cls, value: object) -> ExperimentIdentity:
        fields = {
            "source_commit",
            "build_digest",
            "executable_digest",
            "machine_digest",
            "configuration_digest",
            "resource_policy_digest",
            "workload_digest",
            "probe_digest",
            "seed",
        }
        return cls(**_closed(value, fields, "experiment identity"))

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())


@dataclass(frozen=True, slots=True)
class WarmupPolicy:
    iterations: int
    excluded_from_measurement: bool

    def __post_init__(self) -> None:
        _uint(self.iterations, "warmup iterations", maximum=1000)
        if self.excluded_from_measurement is not True:
            raise PerformanceContractError("warmup observations must be excluded")

    def to_canonical(self) -> dict[str, object]:
        return {
            "iterations": self.iterations,
            "excluded_from_measurement": self.excluded_from_measurement,
        }

    @classmethod
    def from_mapping(cls, value: object) -> WarmupPolicy:
        return cls(**_closed(value, {"iterations", "excluded_from_measurement"}, "warmup policy"))


@dataclass(frozen=True, slots=True)
class RepetitionPolicy:
    repetitions: int
    interleaving: str

    def __post_init__(self) -> None:
        _uint(self.repetitions, "repetitions", positive=True, maximum=MAX_REPETITIONS)
        if self.interleaving not in {"alternating_probe_off_first", "alternating_probe_on_first"}:
            raise PerformanceContractError("interleaving policy is unsupported")

    def expected_order(self) -> tuple[str, ...]:
        first, second = (
            ("probe_off", "probe_on")
            if self.interleaving.endswith("off_first")
            else ("probe_on", "probe_off")
        )
        return tuple(item for _ in range(self.repetitions) for item in (first, second))

    def to_canonical(self) -> dict[str, object]:
        return {"repetitions": self.repetitions, "interleaving": self.interleaving}

    @classmethod
    def from_mapping(cls, value: object) -> RepetitionPolicy:
        return cls(**_closed(value, {"repetitions", "interleaving"}, "repetition policy"))


@dataclass(frozen=True, slots=True)
class PerformanceBudget:
    max_cases: int
    max_messages_per_case: int
    max_elapsed_ms: int
    max_output_bytes: int
    max_workers: int

    def __post_init__(self) -> None:
        _uint(self.max_cases, "max_cases", positive=True, maximum=MAX_CASES)
        _uint(
            self.max_messages_per_case, "max_messages_per_case", positive=True, maximum=10_000_000
        )
        _uint(self.max_elapsed_ms, "max_elapsed_ms", positive=True, maximum=86_400_000)
        _uint(self.max_output_bytes, "max_output_bytes", positive=True, maximum=1_073_741_824)
        _uint(self.max_workers, "max_workers", positive=True, maximum=1024)

    def to_canonical(self) -> dict[str, int]:
        return {
            name: getattr(self, name)
            for name in (
                "max_cases",
                "max_messages_per_case",
                "max_elapsed_ms",
                "max_output_bytes",
                "max_workers",
            )
        }

    @classmethod
    def from_mapping(cls, value: object) -> PerformanceBudget:
        fields = {
            "max_cases",
            "max_messages_per_case",
            "max_elapsed_ms",
            "max_output_bytes",
            "max_workers",
        }
        return cls(**_closed(value, fields, "experiment budget"))


@dataclass(frozen=True, slots=True)
class MetricDefinition:
    metric_id: str
    unit: str
    direction: MetricDirection

    def __post_init__(self) -> None:
        _identifier(self.metric_id, "metric_id")
        if self.unit not in _METRIC_UNITS:
            raise PerformanceContractError("metric unit is unsupported")
        if not isinstance(self.direction, MetricDirection):
            raise TypeError("direction must be MetricDirection")

    def to_canonical(self) -> dict[str, str]:
        return {"metric_id": self.metric_id, "unit": self.unit, "direction": self.direction.value}

    @classmethod
    def from_mapping(cls, value: object) -> MetricDefinition:
        data = _closed(value, {"metric_id", "unit", "direction"}, "metric definition")
        data["direction"] = _enum(MetricDirection, data["direction"], "metric direction")
        return cls(**data)


@dataclass(frozen=True, slots=True)
class PerformancePlan:
    version: str
    plan_id: str
    identity: ExperimentIdentity
    warmup: WarmupPolicy
    repetitions: RepetitionPolicy
    budgets: PerformanceBudget
    axes: tuple[PerformanceAxis, ...]
    metrics: tuple[MetricDefinition, ...]
    hypotheses: tuple[SourceInformedHypothesis, ...]

    def __post_init__(self) -> None:
        if self.version != PERFORMANCE_CONTRACT_VERSION:
            raise PerformanceContractError("unsupported performance contract version")
        _identifier(self.plan_id, "plan_id")
        for value, expected, label in (
            (self.identity, ExperimentIdentity, "identity"),
            (self.warmup, WarmupPolicy, "warmup"),
            (self.repetitions, RepetitionPolicy, "repetitions"),
            (self.budgets, PerformanceBudget, "budgets"),
        ):
            if not isinstance(value, expected):
                raise TypeError(f"{label} has an invalid type")
        axes = _items(self.axes, "axes")
        metrics = _items(self.metrics, "metrics")
        hypotheses = _items(self.hypotheses, "hypotheses")
        if (
            any(not isinstance(item, PerformanceAxis) for item in axes)
            or any(not isinstance(item, MetricDefinition) for item in metrics)
            or any(not isinstance(item, SourceInformedHypothesis) for item in hypotheses)
        ):
            raise TypeError("plan collection contains an invalid item")
        for values, label in ((axes, "axis"), (metrics, "metric"), (hypotheses, "hypothesis")):
            ids = [getattr(item, f"{label}_id") for item in values]
            if len(ids) != len(set(ids)):
                raise PerformanceContractError(f"{label} identifiers contain duplicates")
        if any(
            ref.source_commit != self.identity.source_commit
            for hypothesis in hypotheses
            for ref in hypothesis.references
        ):
            raise PerformanceContractError("hypothesis source commit differs from plan identity")
        object.__setattr__(self, "axes", tuple(sorted(axes, key=lambda item: item.axis_id)))
        object.__setattr__(self, "metrics", tuple(sorted(metrics, key=lambda item: item.metric_id)))
        object.__setattr__(
            self, "hypotheses", tuple(sorted(hypotheses, key=lambda item: item.hypothesis_id))
        )
        count = math.prod(len(axis.values()) for axis in axes)
        if count > self.budgets.max_cases:
            raise PerformanceContractError("axis expansion exceeds the case budget")
        contention = next(
            (axis.maximum for axis in axes if axis.kind is AxisKind.HOST_CONTENTION), 0
        )
        duration = next(
            (axis.maximum for axis in axes if axis.kind is AxisKind.SUSTAINED_DURATION), 0
        )
        if contention > self.budgets.max_workers or duration > self.budgets.max_elapsed_ms:
            raise PerformanceContractError("axis exceeds its resource or elapsed-time budget")

    def to_canonical(self) -> dict[str, object]:
        return {
            "version": self.version,
            "plan_id": self.plan_id,
            "identity": self.identity.to_canonical(),
            "warmup": self.warmup.to_canonical(),
            "repetitions": self.repetitions.to_canonical(),
            "budgets": self.budgets.to_canonical(),
            "axes": [item.to_canonical() for item in self.axes],
            "metrics": [item.to_canonical() for item in self.metrics],
            "hypotheses": [item.to_canonical() for item in self.hypotheses],
        }

    @classmethod
    def from_mapping(cls, value: object) -> PerformancePlan:
        fields = {
            "version",
            "plan_id",
            "identity",
            "warmup",
            "repetitions",
            "budgets",
            "axes",
            "metrics",
            "hypotheses",
        }
        data = _closed(value, fields, "performance plan")
        data["identity"] = ExperimentIdentity.from_mapping(data["identity"])
        data["warmup"] = WarmupPolicy.from_mapping(data["warmup"])
        data["repetitions"] = RepetitionPolicy.from_mapping(data["repetitions"])
        data["budgets"] = PerformanceBudget.from_mapping(data["budgets"])
        data["axes"] = tuple(
            PerformanceAxis.from_mapping(item) for item in _items(data["axes"], "axes")
        )
        data["metrics"] = tuple(
            MetricDefinition.from_mapping(item) for item in _items(data["metrics"], "metrics")
        )
        data["hypotheses"] = tuple(
            SourceInformedHypothesis.from_mapping(item)
            for item in _items(data["hypotheses"], "hypotheses")
        )
        return cls(**data)

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())


def expand_performance_axes(plan: PerformancePlan) -> tuple[tuple[tuple[str, int], ...], ...]:
    """Expand an admitted plan in axis-id order without executing any case."""
    if not isinstance(plan, PerformancePlan):
        raise TypeError("plan must be PerformancePlan")
    return tuple(
        tuple((axis.axis_id, value) for axis, value in zip(plan.axes, values, strict=True))
        for values in product(*(axis.values() for axis in plan.axes))
    )


@dataclass(frozen=True, slots=True)
class ObservationSample:
    repetition: int
    probe_enabled: bool
    value: int

    def __post_init__(self) -> None:
        _uint(self.repetition, "sample repetition", positive=True, maximum=MAX_REPETITIONS)
        if type(self.probe_enabled) is not bool:
            raise PerformanceContractError("probe_enabled must be boolean")
        _uint(self.value, "sample value")

    def to_canonical(self) -> dict[str, object]:
        return {
            "repetition": self.repetition,
            "probe_enabled": self.probe_enabled,
            "value": self.value,
        }

    @classmethod
    def from_mapping(cls, value: object) -> ObservationSample:
        return cls(**_closed(value, {"repetition", "probe_enabled", "value"}, "observation sample"))


@dataclass(frozen=True, slots=True)
class CalibrationPair:
    plan_digest: str
    identity: ExperimentIdentity
    metric: MetricDefinition
    repetitions: RepetitionPolicy
    samples: tuple[ObservationSample, ...]
    tolerance_numerator: int
    tolerance_denominator: int
    max_order_effect: int

    def __post_init__(self) -> None:
        _digest(self.plan_digest, "plan_digest")
        if (
            not isinstance(self.identity, ExperimentIdentity)
            or not isinstance(self.metric, MetricDefinition)
            or not isinstance(self.repetitions, RepetitionPolicy)
        ):
            raise TypeError("calibration identity, metric, or repetition policy is invalid")
        samples = _items(self.samples, "samples", allow_empty=True)
        if any(not isinstance(item, ObservationSample) for item in samples):
            raise TypeError("samples contain an invalid member")
        keys = [(item.repetition, item.probe_enabled) for item in samples]
        if len(keys) != len(set(keys)):
            raise PerformanceContractError("samples contain a duplicate")
        if any(item.repetition > self.repetitions.repetitions for item in samples):
            raise PerformanceContractError("sample repetition exceeds the plan")
        expected = [
            (repetition, mode == "probe_on")
            for repetition in range(1, self.repetitions.repetitions + 1)
            for mode in self.repetitions.expected_order()[(repetition - 1) * 2 : repetition * 2]
        ]
        positions = [expected.index(key) for key in keys]
        if positions != sorted(positions):
            raise PerformanceContractError("samples violate the deterministic interleaving")
        object.__setattr__(self, "samples", samples)
        _uint(self.tolerance_numerator, "tolerance numerator")
        _uint(self.tolerance_denominator, "tolerance denominator", positive=True)
        _uint(self.max_order_effect, "max_order_effect")
        if self.tolerance_numerator > self.tolerance_denominator:
            raise PerformanceContractError("tolerance must not exceed one")

    def to_canonical(self) -> dict[str, object]:
        return {
            "plan_digest": self.plan_digest,
            "identity": self.identity.to_canonical(),
            "metric": self.metric.to_canonical(),
            "repetitions": self.repetitions.to_canonical(),
            "samples": [item.to_canonical() for item in self.samples],
            "tolerance_numerator": self.tolerance_numerator,
            "tolerance_denominator": self.tolerance_denominator,
            "max_order_effect": self.max_order_effect,
        }

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    @classmethod
    def from_mapping(cls, value: object) -> CalibrationPair:
        fields = {
            "plan_digest",
            "identity",
            "metric",
            "repetitions",
            "samples",
            "tolerance_numerator",
            "tolerance_denominator",
            "max_order_effect",
        }
        data = _closed(value, fields, "calibration pair")
        data["identity"] = ExperimentIdentity.from_mapping(data["identity"])
        data["metric"] = MetricDefinition.from_mapping(data["metric"])
        data["repetitions"] = RepetitionPolicy.from_mapping(data["repetitions"])
        data["samples"] = tuple(
            ObservationSample.from_mapping(item)
            for item in _items(data["samples"], "samples", allow_empty=True)
        )
        return cls(**data)


@dataclass(frozen=True, slots=True)
class CalibratedObservation:
    pair_digest: str
    classification: CalibrationClassification
    reason: str
    sample_pairs: int
    delta_numerator: int
    delta_denominator: int

    def __post_init__(self) -> None:
        _digest(self.pair_digest, "pair_digest")
        if not isinstance(self.classification, CalibrationClassification):
            raise TypeError("classification must be CalibrationClassification")
        allowed = {"", "missing_samples", "zero_probe_off_baseline", "order_effect_exceeded"}
        if self.reason not in allowed:
            raise PerformanceContractError("calibration reason is not closed")
        if (self.classification is CalibrationClassification.INCONCLUSIVE) != bool(self.reason):
            raise PerformanceContractError("calibration reason and classification disagree")
        _uint(self.sample_pairs, "sample_pairs", maximum=MAX_REPETITIONS)
        if (
            isinstance(self.delta_numerator, bool)
            or not isinstance(self.delta_numerator, int)
            or abs(self.delta_numerator) > MAX_INTEGER
        ):
            raise PerformanceContractError("delta numerator is outside its bound")
        _uint(self.delta_denominator, "delta_denominator", positive=True)

    def to_canonical(self) -> dict[str, object]:
        return {
            "pair_digest": self.pair_digest,
            "classification": self.classification.value,
            "reason": self.reason,
            "sample_pairs": self.sample_pairs,
            "delta_numerator": self.delta_numerator,
            "delta_denominator": self.delta_denominator,
        }

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    @classmethod
    def from_mapping(cls, value: object) -> CalibratedObservation:
        fields = {
            "pair_digest",
            "classification",
            "reason",
            "sample_pairs",
            "delta_numerator",
            "delta_denominator",
        }
        data = _closed(value, fields, "calibrated observation")
        data["classification"] = _enum(
            CalibrationClassification, data["classification"], "calibration classification"
        )
        return cls(**data)


def calibrate_probe(pair: CalibrationPair) -> CalibratedObservation:
    """Classify exact probe overhead; invalid pairing is inconclusive and never subtracted."""
    if not isinstance(pair, CalibrationPair):
        raise TypeError("pair must be CalibrationPair")
    by_key = {(sample.repetition, sample.probe_enabled): sample.value for sample in pair.samples}
    required = {
        (index, enabled)
        for index in range(1, pair.repetitions.repetitions + 1)
        for enabled in (False, True)
    }
    if set(by_key) != required:
        return _calibration(pair, CalibrationClassification.INCONCLUSIVE, "missing_samples", 0, 1)
    off = [by_key[index, False] for index in range(1, pair.repetitions.repetitions + 1)]
    on = [by_key[index, True] for index in range(1, pair.repetitions.repetitions + 1)]
    off_total = sum(off)
    delta_total = sum(on) - off_total
    if off_total == 0:
        return _calibration(
            pair,
            CalibrationClassification.INCONCLUSIVE,
            "zero_probe_off_baseline",
            delta_total,
            len(off),
        )
    paired_deltas = [right - left for left, right in zip(off, on, strict=True)]
    if max(paired_deltas) - min(paired_deltas) > pair.max_order_effect:
        return _calibration(
            pair,
            CalibrationClassification.INCONCLUSIVE,
            "order_effect_exceeded",
            delta_total,
            len(off),
        )
    classification = (
        CalibrationClassification.NEGLIGIBLE
        if abs(delta_total) * pair.tolerance_denominator <= off_total * pair.tolerance_numerator
        else CalibrationClassification.MATERIAL
    )
    return _calibration(pair, classification, "", delta_total, len(off))


def _calibration(
    pair: CalibrationPair,
    classification: CalibrationClassification,
    reason: str,
    numerator: int,
    denominator: int,
) -> CalibratedObservation:
    divisor = math.gcd(abs(numerator), denominator)
    return CalibratedObservation(
        canonical_digest(pair.to_canonical()),
        classification,
        reason,
        denominator if reason != "missing_samples" else 0,
        numerator // divisor,
        denominator // divisor,
    )


@dataclass(frozen=True, slots=True)
class RequirementBinding:
    requirement_id: str
    requirement_version: str
    requirement_digest: str
    metric_id: str
    operator: PredicateOperator
    threshold: int

    def __post_init__(self) -> None:
        _identifier(self.requirement_id, "requirement_id")
        _identifier(self.requirement_version, "requirement_version")
        _digest(self.requirement_digest, "requirement_digest")
        _identifier(self.metric_id, "metric_id")
        if not isinstance(self.operator, PredicateOperator):
            raise TypeError("operator must be PredicateOperator")
        _uint(self.threshold, "threshold")

    def to_canonical(self) -> dict[str, object]:
        return {
            "requirement_id": self.requirement_id,
            "requirement_version": self.requirement_version,
            "requirement_digest": self.requirement_digest,
            "metric_id": self.metric_id,
            "operator": self.operator.value,
            "threshold": self.threshold,
        }

    @classmethod
    def from_mapping(cls, value: object) -> RequirementBinding:
        fields = {
            "requirement_id",
            "requirement_version",
            "requirement_digest",
            "metric_id",
            "operator",
            "threshold",
        }
        data = _closed(value, fields, "requirement binding")
        data["operator"] = _enum(PredicateOperator, data["operator"], "predicate operator")
        return cls(**data)


@dataclass(frozen=True, slots=True)
class ObservedEnvelope:
    plan_digest: str
    identity_digest: str
    calibration_digest: str
    metric_id: str
    unit: str
    observed_minimum: int | None
    observed_maximum: int | None
    disposition: EnvelopeDisposition
    requirement: RequirementBinding | None
    note: str

    def __post_init__(self) -> None:
        for value, label in (
            (self.plan_digest, "plan_digest"),
            (self.identity_digest, "identity_digest"),
            (self.calibration_digest, "calibration_digest"),
        ):
            _digest(value, label)
        _identifier(self.metric_id, "metric_id")
        if self.unit not in _METRIC_UNITS:
            raise PerformanceContractError("observed unit is unsupported")
        if (self.observed_minimum is None) != (self.observed_maximum is None):
            raise PerformanceContractError("observed bounds must both be present or absent")
        if self.observed_minimum is not None:
            minimum = _uint(self.observed_minimum, "observed_minimum")
            maximum = _uint(self.observed_maximum, "observed_maximum")
            if minimum > maximum:
                raise PerformanceContractError("observed envelope is reversed")
        if not isinstance(self.disposition, EnvelopeDisposition):
            raise TypeError("disposition must be EnvelopeDisposition")
        if self.requirement is not None and not isinstance(self.requirement, RequirementBinding):
            raise TypeError("requirement must be RequirementBinding or None")
        if (
            self.disposition
            in {EnvelopeDisposition.CONTRACT_PASS, EnvelopeDisposition.CONTRACT_FAILURE}
            and self.requirement is None
        ):
            raise PerformanceContractError("contract disposition requires a versioned requirement")
        if self.requirement is not None and self.requirement.metric_id != self.metric_id:
            raise PerformanceContractError("requirement metric differs from observation")
        _text(self.note, "note")

    def to_canonical(self) -> dict[str, object]:
        return {
            "plan_digest": self.plan_digest,
            "identity_digest": self.identity_digest,
            "calibration_digest": self.calibration_digest,
            "metric_id": self.metric_id,
            "unit": self.unit,
            "observed_minimum": self.observed_minimum,
            "observed_maximum": self.observed_maximum,
            "disposition": self.disposition.value,
            "requirement": self.requirement.to_canonical() if self.requirement else None,
            "note": self.note,
        }

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    @classmethod
    def from_mapping(cls, value: object) -> ObservedEnvelope:
        fields = {
            "plan_digest",
            "identity_digest",
            "calibration_digest",
            "metric_id",
            "unit",
            "observed_minimum",
            "observed_maximum",
            "disposition",
            "requirement",
            "note",
        }
        data = _closed(value, fields, "observed envelope")
        data["disposition"] = _enum(
            EnvelopeDisposition, data["disposition"], "envelope disposition"
        )
        raw_requirement = data["requirement"]
        data["requirement"] = (
            None if raw_requirement is None else RequirementBinding.from_mapping(raw_requirement)
        )
        return cls(**data)


def interpret_envelope(
    *,
    plan_digest: str,
    identity: ExperimentIdentity,
    calibration: CalibratedObservation,
    metric: MetricDefinition,
    values: Sequence[int],
    requirement: RequirementBinding | None = None,
    observed_kind: EnvelopeDisposition = EnvelopeDisposition.OBSERVED_ENVELOPE,
    note: str = "Bounded observation; no unstated requirement is inferred.",
) -> ObservedEnvelope:
    """Interpret supplied values conservatively; only a bound predicate can fail a contract."""
    if (
        not isinstance(identity, ExperimentIdentity)
        or not isinstance(calibration, CalibratedObservation)
        or not isinstance(metric, MetricDefinition)
    ):
        raise TypeError("identity, calibration, and metric must be typed records")
    _digest(plan_digest, "plan_digest")
    values_tuple = _items(values, "observed values", allow_empty=True)
    if any(
        isinstance(value, bool) or not isinstance(value, int) or not 0 <= value <= MAX_INTEGER
        for value in values_tuple
    ):
        raise PerformanceContractError("observed values contain an invalid integer")
    if calibration.classification is not CalibrationClassification.NEGLIGIBLE or not values_tuple:
        disposition = EnvelopeDisposition.INCONCLUSIVE
        minimum = maximum = None if not values_tuple else min(values_tuple)
        if values_tuple:
            minimum, maximum = min(values_tuple), max(values_tuple)
        return ObservedEnvelope(
            plan_digest,
            identity.digest,
            canonical_digest(calibration.to_canonical()),
            metric.metric_id,
            metric.unit,
            minimum,
            maximum,
            disposition,
            None,
            note,
        )
    minimum, maximum = min(values_tuple), max(values_tuple)
    if requirement is None:
        if observed_kind in {
            EnvelopeDisposition.CONTRACT_PASS,
            EnvelopeDisposition.CONTRACT_FAILURE,
        }:
            raise PerformanceContractError("an unstated preference cannot become a contract claim")
        disposition = observed_kind
    else:
        if requirement.metric_id != metric.metric_id:
            raise PerformanceContractError("requirement metric differs from observation")
        observed = maximum if requirement.operator is PredicateOperator.AT_MOST else minimum
        passed = (
            (observed <= requirement.threshold)
            if requirement.operator is PredicateOperator.AT_MOST
            else (observed >= requirement.threshold)
            if requirement.operator is PredicateOperator.AT_LEAST
            else minimum == maximum == requirement.threshold
        )
        disposition = (
            EnvelopeDisposition.CONTRACT_PASS if passed else EnvelopeDisposition.CONTRACT_FAILURE
        )
    return ObservedEnvelope(
        plan_digest,
        identity.digest,
        canonical_digest(calibration.to_canonical()),
        metric.metric_id,
        metric.unit,
        minimum,
        maximum,
        disposition,
        requirement,
        note,
    )


@dataclass(frozen=True, slots=True)
class AdvisoryChangeOption:
    option_id: str
    measurement_digest: str
    policy_choice: str
    predicted_effect: str
    tradeoffs: str
    required_validation: str

    def __post_init__(self) -> None:
        _identifier(self.option_id, "option_id")
        _digest(self.measurement_digest, "measurement_digest")
        for name in ("policy_choice", "predicted_effect", "tradeoffs", "required_validation"):
            _text(getattr(self, name), name, minimum=12)
        combined = (
            f"{self.policy_choice} {self.predicted_effect} "
            f"{self.tradeoffs} {self.required_validation}"
        ).lower()
        if any(
            token in combined
            for token in (
                "apply patch",
                "accept finding",
                "authorize integration",
                "execute command",
            )
        ):
            raise PerformanceContractError("advisory option claims prohibited authority")

    def to_canonical(self) -> dict[str, str]:
        return {
            name: getattr(self, name)
            for name in (
                "option_id",
                "measurement_digest",
                "policy_choice",
                "predicted_effect",
                "tradeoffs",
                "required_validation",
            )
        }

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    @classmethod
    def from_mapping(cls, value: object) -> AdvisoryChangeOption:
        fields = {
            "option_id",
            "measurement_digest",
            "policy_choice",
            "predicted_effect",
            "tradeoffs",
            "required_validation",
        }
        return cls(**_closed(value, fields, "advisory change option"))


@dataclass(frozen=True, slots=True)
class PerformanceResult:
    version: str
    plan_digest: str
    identity: ExperimentIdentity
    calibrations: tuple[CalibratedObservation, ...]
    envelopes: tuple[ObservedEnvelope, ...]
    advisory_options: tuple[AdvisoryChangeOption, ...]

    def __post_init__(self) -> None:
        if self.version != PERFORMANCE_CONTRACT_VERSION:
            raise PerformanceContractError("unsupported performance result version")
        _digest(self.plan_digest, "plan_digest")
        if not isinstance(self.identity, ExperimentIdentity):
            raise TypeError("identity must be ExperimentIdentity")
        for name, expected in (
            ("calibrations", CalibratedObservation),
            ("envelopes", ObservedEnvelope),
            ("advisory_options", AdvisoryChangeOption),
        ):
            values = _items(getattr(self, name), name, allow_empty=True)
            if any(not isinstance(item, expected) for item in values):
                raise TypeError(f"{name} contains an invalid member")
            object.__setattr__(
                self,
                name,
                tuple(sorted(values, key=lambda item: canonical_bytes(item.to_canonical()))),
            )
        if any(
            item.plan_digest != self.plan_digest or item.identity_digest != self.identity.digest
            for item in self.envelopes
        ):
            raise PerformanceContractError("result contains an envelope with inconsistent identity")
        calibration_digests = {item.digest for item in self.calibrations}
        if any(item.calibration_digest not in calibration_digests for item in self.envelopes):
            raise PerformanceContractError("result envelope does not bind a retained calibration")
        measurement_digests = {item.digest for item in self.envelopes}
        if any(
            item.measurement_digest not in measurement_digests for item in self.advisory_options
        ):
            raise PerformanceContractError("advisory option does not bind an immutable measurement")

    def to_canonical(self) -> dict[str, object]:
        return {
            "version": self.version,
            "plan_digest": self.plan_digest,
            "identity": self.identity.to_canonical(),
            "calibrations": [item.to_canonical() for item in self.calibrations],
            "envelopes": [item.to_canonical() for item in self.envelopes],
            "advisory_options": [item.to_canonical() for item in self.advisory_options],
        }

    @property
    def digest(self) -> str:
        return canonical_digest(self.to_canonical())

    @classmethod
    def from_mapping(cls, value: object) -> PerformanceResult:
        fields = {
            "version",
            "plan_digest",
            "identity",
            "calibrations",
            "envelopes",
            "advisory_options",
        }
        data = _closed(value, fields, "performance result")
        data["identity"] = ExperimentIdentity.from_mapping(data["identity"])
        data["calibrations"] = tuple(
            CalibratedObservation.from_mapping(item)
            for item in _items(data["calibrations"], "calibrations", allow_empty=True)
        )
        data["envelopes"] = tuple(
            ObservedEnvelope.from_mapping(item)
            for item in _items(data["envelopes"], "envelopes", allow_empty=True)
        )
        data["advisory_options"] = tuple(
            AdvisoryChangeOption.from_mapping(item)
            for item in _items(data["advisory_options"], "advisory_options", allow_empty=True)
        )
        return cls(**data)


__all__ = [
    "PERFORMANCE_CONTRACT_VERSION",
    "AdvisoryChangeOption",
    "AxisKind",
    "CalibratedObservation",
    "CalibrationClassification",
    "CalibrationPair",
    "EnvelopeDisposition",
    "ExperimentIdentity",
    "MetricDefinition",
    "MetricDirection",
    "ObservationSample",
    "ObservedEnvelope",
    "PerformanceAxis",
    "PerformanceBudget",
    "PerformanceContractError",
    "PerformancePlan",
    "PerformanceResult",
    "PredicateOperator",
    "RepetitionPolicy",
    "RequirementBinding",
    "SourceInformedHypothesis",
    "SourceReference",
    "WarmupPolicy",
    "calibrate_probe",
    "expand_performance_axes",
    "interpret_envelope",
    "parse_performance_document",
]
