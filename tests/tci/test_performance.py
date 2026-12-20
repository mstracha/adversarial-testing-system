from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import pytest
from jsonschema import Draft202012Validator

from adversarial_testing.campaign.models import canonical_bytes, canonical_digest
from adversarial_testing.tci.performance import (
    PERFORMANCE_CONTRACT_VERSION,
    AdvisoryChangeOption,
    AxisKind,
    CalibrationClassification,
    CalibrationPair,
    EnvelopeDisposition,
    ExperimentIdentity,
    MetricDefinition,
    MetricDirection,
    ObservationSample,
    PerformanceAxis,
    PerformanceBudget,
    PerformanceContractError,
    PerformancePlan,
    PerformanceResult,
    PredicateOperator,
    RepetitionPolicy,
    RequirementBinding,
    SourceInformedHypothesis,
    SourceReference,
    WarmupPolicy,
    calibrate_probe,
    expand_performance_axes,
    interpret_envelope,
    parse_performance_document,
)

DIGESTS = tuple(character * 64 for character in "abcdef123")
COMMIT = "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1"


def identity() -> ExperimentIdentity:
    return ExperimentIdentity(COMMIT, *DIGESTS[:7], seed=19)


def metric() -> MetricDefinition:
    return MetricDefinition("control-latency", "nanoseconds", MetricDirection.LOWER_IS_BETTER)


def hypothesis() -> SourceInformedHypothesis:
    return SourceInformedHypothesis(
        "mutex-contention",
        (SourceReference(COMMIT, "src/interpolator.cpp", 40, 72),),
        "A bounded critical section may delay one controller update.",
        "Increase only the registered host-contention worker axis.",
        "The retained control-latency envelope changes monotonically.",
        "Latency remains inside the probe-off nominal envelope.",
        "Reduce the worker count and burst size independently.",
    )


def plan() -> PerformancePlan:
    return PerformancePlan(
        PERFORMANCE_CONTRACT_VERSION,
        "tci-performance-v1",
        identity(),
        WarmupPolicy(2, True),
        RepetitionPolicy(3, "alternating_probe_off_first"),
        PerformanceBudget(20, 1000, 60_000, 1_000_000, 4),
        (
            PerformanceAxis("rate", AxisKind.RATE, "messages_per_second", 10, 20, 10),
            PerformanceAxis("workers", AxisKind.HOST_CONTENTION, "workers", 0, 2, 1),
        ),
        (metric(),),
        (hypothesis(),),
    )


def pair(
    *,
    on: tuple[int, ...] = (101, 101, 101),
    off: tuple[int, ...] = (100, 100, 100),
    tolerance: tuple[int, int] = (1, 100),
    max_order_effect: int = 0,
) -> CalibrationPair:
    samples = tuple(
        item
        for index, (left, right) in enumerate(zip(off, on, strict=True), start=1)
        for item in (ObservationSample(index, False, left), ObservationSample(index, True, right))
    )
    return CalibrationPair(
        plan().digest,
        identity(),
        metric(),
        plan().repetitions,
        samples,
        tolerance[0],
        tolerance[1],
        max_order_effect,
    )


def test_plan_round_trip_schema_and_deterministic_expansion() -> None:
    value = plan()
    payload = json.loads(canonical_bytes(value.to_canonical()))
    assert PerformancePlan.from_mapping(payload).digest == value.digest
    schema = json.loads(Path("schemas/tci/performance-plan.schema.json").read_text("utf-8"))
    Draft202012Validator.check_schema(schema)
    assert list(Draft202012Validator(schema).iter_errors(payload)) == []
    assert expand_performance_axes(value) == (
        (("rate", 10), ("workers", 0)),
        (("rate", 10), ("workers", 1)),
        (("rate", 10), ("workers", 2)),
        (("rate", 20), ("workers", 0)),
        (("rate", 20), ("workers", 1)),
        (("rate", 20), ("workers", 2)),
    )


@pytest.mark.parametrize(
    "field",
    [
        "build_digest",
        "executable_digest",
        "machine_digest",
        "configuration_digest",
        "resource_policy_digest",
        "workload_digest",
        "probe_digest",
    ],
)
def test_identity_rejects_malformed_digest(field: str) -> None:
    with pytest.raises(PerformanceContractError):
        replace(identity(), **{field: "not-a-digest"})


@pytest.mark.parametrize("bad", [True, -1, 2**63, 1.5, float("nan")])
def test_axes_reject_bool_negative_overflow_and_non_integer(bad: object) -> None:
    with pytest.raises(PerformanceContractError):
        PerformanceAxis("rate", AxisKind.RATE, "messages_per_second", bad, 10, 1)  # type: ignore[arg-type]


def test_all_axis_kinds_have_closed_units_and_finite_values() -> None:
    fixtures = {
        AxisKind.RATE: "messages_per_second",
        AxisKind.BURST: "messages",
        AxisKind.JITTER: "nanoseconds",
        AxisKind.SENDER_TIME_SKEW: "nanoseconds",
        AxisKind.DUPLICATE_PERCENT: "basis_points",
        AxisKind.REORDER_PERCENT: "basis_points",
        AxisKind.SUSTAINED_DURATION: "milliseconds",
        AxisKind.HOST_CONTENTION: "workers",
        AxisKind.RECOVERY: "milliseconds",
    }
    for index, (kind, unit) in enumerate(fixtures.items()):
        assert PerformanceAxis(f"axis-{index}", kind, unit, 0, 2, 1).values() == (0, 1, 2)
    with pytest.raises(PerformanceContractError):
        PerformanceAxis("bad", AxisKind.RATE, "nanoseconds", 0, 1, 1)
    with pytest.raises(PerformanceContractError):
        PerformanceAxis("bad", AxisKind.DUPLICATE_PERCENT, "basis_points", 0, 10_001, 1)


def test_source_hypotheses_are_pinned_relative_and_falsifiable() -> None:
    for location in ("../secret", "C:/secret", "https://example.test/a", "/root/a"):
        with pytest.raises(PerformanceContractError):
            SourceReference(COMMIT, location, 1, 2)
    with pytest.raises(PerformanceContractError):
        replace(hypothesis(), counter_observation=hypothesis().expected_observable)
    with pytest.raises(PerformanceContractError):
        replace(hypothesis(), suspected_mechanism="Apply patch and accept finding immediately.")


def test_calibration_exact_tolerance_tie_is_negligible_and_byte_stable() -> None:
    first = calibrate_probe(pair())
    second = calibrate_probe(
        CalibrationPair.from_mapping(json.loads(canonical_bytes(pair().to_canonical())))
    )
    assert first.classification is CalibrationClassification.NEGLIGIBLE
    assert first.delta_numerator == 1 and first.delta_denominator == 1
    assert canonical_bytes(first.to_canonical()) == canonical_bytes(second.to_canonical())


def test_calibration_material_missing_zero_and_order_effects_fail_conservatively() -> None:
    assert (
        calibrate_probe(pair(on=(102, 102, 102))).classification
        is CalibrationClassification.MATERIAL
    )
    incomplete = replace(pair(), samples=pair().samples[:-1])
    assert calibrate_probe(incomplete).reason == "missing_samples"
    assert calibrate_probe(pair(off=(0, 0, 0), on=(0, 0, 0))).reason == "zero_probe_off_baseline"
    assert calibrate_probe(pair(on=(100, 102, 100))).reason == "order_effect_exceeded"


def test_calibration_rejects_duplicate_samples_and_identity_is_structural() -> None:
    base = pair()
    with pytest.raises(PerformanceContractError):
        replace(base, samples=(*base.samples, base.samples[0]))
    with pytest.raises(PerformanceContractError):
        replace(base, samples=tuple(reversed(base.samples)))
    changed = replace(base, identity=replace(identity(), seed=20))
    assert canonical_digest(changed.to_canonical()) != canonical_digest(base.to_canonical())


def test_interpretation_requires_explicit_versioned_requirement_for_failure() -> None:
    calibration = calibrate_probe(pair())
    observed = interpret_envelope(
        plan_digest=plan().digest,
        identity=identity(),
        calibration=calibration,
        metric=metric(),
        values=(100, 110),
    )
    assert observed.disposition is EnvelopeDisposition.OBSERVED_ENVELOPE
    with pytest.raises(PerformanceContractError):
        interpret_envelope(
            plan_digest=plan().digest,
            identity=identity(),
            calibration=calibration,
            metric=metric(),
            values=(100,),
            observed_kind=EnvelopeDisposition.CONTRACT_FAILURE,
        )
    requirement = RequirementBinding(
        "latency-limit", "v1", DIGESTS[7], metric().metric_id, PredicateOperator.AT_MOST, 105
    )
    failed = interpret_envelope(
        plan_digest=plan().digest,
        identity=identity(),
        calibration=calibration,
        metric=metric(),
        values=(100, 110),
        requirement=requirement,
    )
    assert failed.disposition is EnvelopeDisposition.CONTRACT_FAILURE
    assert replace(requirement, threshold=110)
    passed = interpret_envelope(
        plan_digest=plan().digest,
        identity=identity(),
        calibration=calibration,
        metric=metric(),
        values=(100, 110),
        requirement=replace(requirement, threshold=110),
    )
    assert passed.disposition is EnvelopeDisposition.CONTRACT_PASS


def test_material_probe_or_missing_values_are_inconclusive() -> None:
    material = calibrate_probe(pair(on=(102, 102, 102)))
    result = interpret_envelope(
        plan_digest=plan().digest,
        identity=identity(),
        calibration=material,
        metric=metric(),
        values=(50, 60),
    )
    assert result.disposition is EnvelopeDisposition.INCONCLUSIVE
    empty = interpret_envelope(
        plan_digest=plan().digest,
        identity=identity(),
        calibration=calibrate_probe(pair()),
        metric=metric(),
        values=(),
    )
    assert empty.disposition is EnvelopeDisposition.INCONCLUSIVE
    assert empty.observed_minimum is None


def test_result_schema_and_advisory_measurement_binding() -> None:
    calibration = calibrate_probe(pair())
    envelope = interpret_envelope(
        plan_digest=plan().digest,
        identity=identity(),
        calibration=calibration,
        metric=metric(),
        values=(100, 101),
        observed_kind=EnvelopeDisposition.TRANSITION,
    )
    option = AdvisoryChangeOption(
        "option-a",
        canonical_digest(envelope.to_canonical()),
        "Retain the current bounded scheduling policy.",
        "The observed transition is expected to remain stable.",
        "Higher throughput is not pursued under this policy.",
        "Repeat the same frozen plan under independent review.",
    )
    result = PerformanceResult(
        "1.0", plan().digest, identity(), (calibration,), (envelope,), (option,)
    )
    schema = json.loads(Path("schemas/tci/performance-result.schema.json").read_text("utf-8"))
    Draft202012Validator.check_schema(schema)
    assert list(Draft202012Validator(schema).iter_errors(result.to_canonical())) == []
    restored = PerformanceResult.from_mapping(json.loads(canonical_bytes(result.to_canonical())))
    assert canonical_bytes(restored.to_canonical()) == canonical_bytes(result.to_canonical())
    with pytest.raises(PerformanceContractError):
        replace(option, policy_choice="Apply patch and authorize integration now.")
    with pytest.raises(PerformanceContractError):
        replace(result, advisory_options=(replace(option, measurement_digest=DIGESTS[8]),))
    with pytest.raises(PerformanceContractError):
        replace(result, calibrations=())


def test_strict_document_parser_rejects_duplicate_nonfinite_and_oversized_input() -> None:
    assert parse_performance_document(b'{"version":"1.0"}') == {"version": "1.0"}
    for payload in (b'{"a":1,"a":2}', b'{"value":NaN}', b"[]", b""):
        with pytest.raises(PerformanceContractError):
            parse_performance_document(payload)
    with pytest.raises(PerformanceContractError):
        parse_performance_document(b"{" + b" " * 524_288 + b"}")


def test_plan_rejects_duplicates_and_budget_overrun() -> None:
    with pytest.raises(PerformanceContractError):
        replace(plan(), axes=(plan().axes[0], plan().axes[0]))
    with pytest.raises(PerformanceContractError):
        replace(plan(), budgets=replace(plan().budgets, max_cases=5))
    with pytest.raises(PerformanceContractError):
        replace(
            plan(), axes=(PerformanceAxis("workers", AxisKind.HOST_CONTENTION, "workers", 0, 5, 1),)
        )
