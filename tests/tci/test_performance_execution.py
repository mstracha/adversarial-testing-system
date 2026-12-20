"""Focused tests for deterministic real-thread probe calibration execution."""

from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path
from typing import Any

import pytest
from jsonschema import Draft202012Validator

from adversarial_testing.adapters.tci import real_time
from adversarial_testing.campaign.models import canonical_bytes
from adversarial_testing.tci.performance import (
    PERFORMANCE_CONTRACT_VERSION,
    AxisKind,
    ExperimentIdentity,
    MetricDefinition,
    MetricDirection,
    PerformanceAxis,
    PerformanceBudget,
    PerformancePlan,
    RepetitionPolicy,
    SourceInformedHypothesis,
    SourceReference,
    WarmupPolicy,
)
from adversarial_testing.tci.performance_execution import (
    AxisCase,
    CalibrationRunConfiguration,
    CaseRequestBinding,
    CaseRequestMatrix,
    PerformanceExecutionError,
    PerformanceExecutionRecord,
    ProbeMode,
    StepKind,
    build_execution_schedule,
    case_request_matrix_digest,
    run_probe_calibration,
)

ROOT = Path(__file__).resolve().parents[2]
SCHEMA = ROOT / "schemas" / "tci" / "performance-execution.schema.json"
_SPEC = importlib.util.spec_from_file_location(
    "_performance_execution_real_time_fixtures",
    ROOT / "tests" / "tci" / "test_real_time_contract.py",
)
assert _SPEC is not None and _SPEC.loader is not None
_FIXTURES = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_FIXTURES)

COMMIT = "f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1"
CASE_ONE = {"rate": 10}
CASE_TWO = {"rate": 11}
CASE_TWO_STIMULUS: dict[str, Any] = {"run_duration_ns": 200_000_000}


def identity() -> ExperimentIdentity:
    return ExperimentIdentity(
        COMMIT,
        "d" * 64,
        "a" * 64,
        "e" * 64,
        "f" * 64,
        "1" * 64,
        "b" * 64,
        "c" * 64,
        7,
    )


def metric() -> MetricDefinition:
    return MetricDefinition("control-latency", "nanoseconds", MetricDirection.LOWER_IS_BETTER)


def hypothesis() -> SourceInformedHypothesis:
    return SourceInformedHypothesis(
        "controller-latency",
        (SourceReference(COMMIT, "src/RealTimeHarness.cpp", 1, 2),),
        "A bounded controller update may have measurable probe overhead.",
        "Run only the registered rate case with a fixed request identity.",
        "The paired integer latency samples remain replay comparable.",
        "A missing or malformed observation makes calibration inconclusive.",
        "Reduce to one rate case and one metric.",
    )


def plan(max_cases: int = 1, interleaving: str = "alternating_probe_off_first") -> PerformancePlan:
    return PerformancePlan(
        PERFORMANCE_CONTRACT_VERSION,
        "tci-performance-execution-v1",
        identity(),
        WarmupPolicy(2, True),
        RepetitionPolicy(3, interleaving),
        PerformanceBudget(max_cases, 1000, 60_000, 5_000_000, 1),
        (PerformanceAxis("rate", AxisKind.RATE, "messages_per_second", 10, 10 + max_cases - 1, 1),),
        (metric(),),
        (hypothesis(),),
    )


def case_of(values: dict[str, int]) -> AxisCase:
    return AxisCase(tuple(sorted(values.items())))


def request(
    repetition: int, *, case: dict[str, int], label: str = "one", **overrides: Any
) -> real_time.RealTimeRequest:
    """One validated request for one repetition of one case, with optional stimulus variation.

    The request names its owning case through ``scenario_id``, which carries the case digest, so a
    request set cannot be silently re-bound to a differently labeled case.
    """
    document = _FIXTURES.request_document()
    document["request_id"] = f"rt-performance-{label}-{repetition}"
    document["scenario"]["scenario_id"] = case_of(case).case_digest
    document["measurement"]["repetition_index"] = repetition
    for key, value in overrides.items():
        if key in document["measurement"]:
            document["measurement"][key] = value
        elif key in document["scenario"]:
            document["scenario"][key] = value
        elif key in document["executable"]:
            document["executable"][key] = value
        else:
            raise KeyError(key)
    return real_time.validate_request_bytes(canonical_bytes(document))


def requests(
    case: dict[str, int],
    label: str = "one",
    repetitions: int = 3,
    repetition_count: int | None = None,
    **overrides: Any,
) -> tuple[Any, ...]:
    declared = repetitions if repetition_count is None else repetition_count
    items = []
    for index in range(1, repetitions + 1):
        items.append(request(index, case=case, label=label, repetition_count=declared, **overrides))
    return tuple(items)


def binding(label: str, case: dict[str, int], **overrides: Any) -> CaseRequestBinding:
    return CaseRequestBinding(
        case_of(case), requests(case, label, **overrides)
    )


def matrix(*bindings: CaseRequestBinding) -> CaseRequestMatrix:
    return CaseRequestMatrix(bindings)


def one_case_matrix() -> CaseRequestMatrix:
    return matrix(binding("one", CASE_ONE))


def two_case_matrix() -> CaseRequestMatrix:
    """Two cases whose scenario and request digests are visibly different."""
    return matrix(
        binding("one", CASE_ONE),
        binding("two", CASE_TWO, **CASE_TWO_STIMULUS),
    )


def configuration() -> CalibrationRunConfiguration:
    return CalibrationRunConfiguration(1, 100, 0)


def result_for(request: real_time.RealTimeRequest) -> real_time.RealTimeResult:
    """One request-bound result whose reported configuration matches that exact request."""
    document = json.loads(request.canonical)
    result = _FIXTURES.result_document(document)
    scenario = document["scenario"]
    run = result["run"]
    run["configured_run_duration_ns"] = scenario["run_duration_ns"]
    run["configured_controller_period_ns"] = scenario["controller_period_ns"]
    run["configured_logger_poll_period_ns"] = scenario["logger_poll_period_ns"]
    run["configured_startup_delay_ns"] = scenario["startup_delay_ns"]
    run["configured_wait_preference"] = scenario["wait_strategy"]
    run["requested_controller_logical_processor"] = scenario["controller_logical_processor"]
    return real_time.RealTimeResult(data=result, request=document)


def execute_record() -> PerformanceExecutionRecord:
    return run_probe_calibration(
        plan(),
        (CASE_ONE,),
        one_case_matrix(),
        configuration(),
        executor=lambda request, *, probe_mode: result_for(request),
        metric_extractor=lambda result: {
            "control-latency": int(result.data["run"]["maximum_control_call_duration_ns"])
        },
    )


def test_schedule_is_frozen_ordered_and_case_bound() -> None:
    admitted = one_case_matrix()
    schedule = build_execution_schedule(plan(), (CASE_ONE,), admitted, configuration())
    assert len(schedule.steps) == 8
    assert [step.kind for step in schedule.steps[:2]] == [StepKind.WARMUP] * 2
    assert [step.probe_mode for step in schedule.measured_steps] == [
        ProbeMode.OFF,
        ProbeMode.ON,
    ] * 3
    assert not hasattr(schedule.steps[0], "request_index")
    for step in schedule.steps:
        repetition = 1 if step.is_warmup else step.repetition
        assert step.request_digest == admitted.request_for(step.case_digest, repetition).digest
    assert build_execution_schedule(
        plan(), (CASE_ONE,), admitted, configuration()
    ).to_canonical() == schedule.to_canonical()


@pytest.mark.parametrize(
    "interleaving",
    ["alternating_probe_off_first", "alternating_probe_on_first"],
)
def test_both_interleavings_keep_every_case_on_its_own_stimulus(interleaving: str) -> None:
    admitted = two_case_matrix()
    seen: list[tuple[int, str, str, str]] = []

    def executor(
        request: real_time.RealTimeRequest, *, probe_mode: ProbeMode
    ) -> real_time.RealTimeResult:
        seen.append((id(request), request.data["request_id"], request.digest, probe_mode.value))
        return result_for(request)

    record = run_probe_calibration(
        plan(max_cases=2, interleaving=interleaving),
        (CASE_ONE, CASE_TWO),
        admitted,
        configuration(),
        executor=executor,
        metric_extractor=lambda _: {"control-latency": 50_000},
    )
    schedule = build_execution_schedule(
        plan(max_cases=2, interleaving=interleaving),
        (CASE_ONE, CASE_TWO),
        admitted,
        configuration(),
    )
    labels = {item.case_digest: label for item, label in zip(schedule.cases, ("one", "two"))}
    owned = {item.case_digest: list(item.request_digests) for item in admitted.bindings}
    scenario_of = {item.case_digest: item.scenario_digest for item in admitted.evidence}
    assert len(set(scenario_of.values())) == 2
    assert len({digest for values in owned.values() for digest in values}) == 6
    assert len(seen) == len(schedule.steps) == len(record.observations)
    for observation, (_, request_id, request_digest, _) in zip(record.observations, seen):
        step = observation.step
        repetition = 1 if step.is_warmup else step.repetition
        assert observation.request_digest == step.request_digest == request_digest
        assert request_digest in owned[step.case_digest]
        assert request_id == f"rt-performance-{labels[step.case_digest]}-{repetition}"
    for step in schedule.steps:
        repetition = 1 if step.is_warmup else step.repetition
        assert step.request_digest == admitted.request_for(step.case_digest, repetition).digest
    assert record.matrix_digest_value == case_request_matrix_digest(admitted.evidence)
    assert [item.case_digest for item in record.matrix_evidence] == [
        item.case_digest for item in admitted.evidence
    ]
    assert len(record.calibrations) == 2
    assert all(len(item.pair.samples) == 6 for item in record.calibrations)


def test_probe_mode_never_changes_the_pinned_request() -> None:
    seen: list[tuple[int, ProbeMode, str]] = []

    def executor(
        request: real_time.RealTimeRequest, *, probe_mode: ProbeMode
    ) -> real_time.RealTimeResult:
        seen.append((id(request), probe_mode, request.digest))
        return result_for(request)

    run_probe_calibration(
        plan(),
        (CASE_ONE,),
        one_case_matrix(),
        configuration(),
        executor=executor,
        metric_extractor=lambda _: {"control-latency": 50_000},
    )
    paired = seen[2:]
    for index in range(0, len(paired), 2):
        off, on = paired[index : index + 2]
        assert off[0] == on[0]
        assert off[2] == on[2]
        assert (off[1], on[1]) == (ProbeMode.OFF, ProbeMode.ON)


def test_warmups_use_the_case_repetition_one_request_and_stay_excluded() -> None:
    admitted = two_case_matrix()
    warmup_requests = {item.case_digest: item.request_for(1) for item in admitted.bindings}
    seen: list[tuple[str, int]] = []

    def executor(
        request: real_time.RealTimeRequest, *, probe_mode: ProbeMode
    ) -> real_time.RealTimeResult:
        seen.append((request.data["request_id"], request.data["measurement"]["repetition_index"]))
        return result_for(request)

    record = run_probe_calibration(
        plan(max_cases=2),
        (CASE_ONE, CASE_TWO),
        admitted,
        configuration(),
        executor=executor,
        metric_extractor=lambda _: {"control-latency": 50_000},
    )
    labels = {
        item.case_digest: label for item, label in zip(record.matrix_evidence, ("one", "two"))
    }
    assert record.warmup_step_count == 4
    assert record.excluded_warmup_count == 4
    assert record.measured_step_count == 12
    assert len(record.calibrations) == 2
    assert all(item.step.kind is StepKind.MEASURED for item in record.measured_observations)
    for observation in record.warmup_observations:
        step = observation.step
        assert observation.request_digest == warmup_requests[step.case_digest].digest
        request_id, repetition_index = seen[step.sequence - 1]
        assert request_id == f"rt-performance-{labels[step.case_digest]}-1"
        assert repetition_index == 1
    for calibration in record.calibrations:
        assert len(calibration.pair.samples) == 6


def test_executor_failures_never_become_zero_samples() -> None:
    calls = 0

    def executor(
        request: real_time.RealTimeRequest, *, probe_mode: ProbeMode
    ) -> real_time.RealTimeResult:
        nonlocal calls
        calls += 1
        if calls == 3:
            raise RuntimeError("bounded test failure")
        return result_for(request)

    record = run_probe_calibration(
        plan(),
        (CASE_ONE,),
        one_case_matrix(),
        configuration(),
        executor=executor,
        metric_extractor=lambda _: {"control-latency": 50_000},
    )
    assert record.observations[2].disposition == "failed"
    assert record.observations[2].metrics == ()
    assert record.calibrations[0].calibration.reason == "missing_samples"


def _drifted(**overrides: Any) -> CaseRequestMatrix:
    """A matrix whose every request shares one stimulus that drifted from the plan identity."""
    return matrix(CaseRequestBinding(case_of(CASE_ONE), requests(CASE_ONE, **overrides)))


def _partially_drifted(**overrides: Any) -> CaseRequestMatrix:
    """One request of a case drifted from its own case's other repetitions."""
    items = list(requests(CASE_ONE))
    items[0] = request(1, case=CASE_ONE, **overrides)
    return matrix(CaseRequestBinding(case_of(CASE_ONE), tuple(items)))


def _swapped_case_case() -> CaseRequestMatrix:
    """Every selected case is bound, but to the other case's request set."""
    return matrix(
        CaseRequestBinding(case_of(CASE_ONE), requests(CASE_TWO, "two", **CASE_TWO_STIMULUS)),
        CaseRequestBinding(case_of(CASE_TWO), requests(CASE_ONE, "one")),
    )


def _replaced(index: int, **overrides: Any) -> CaseRequestMatrix:
    """A case-one matrix whose repetition-``index`` request carries an override."""
    items = list(requests(CASE_ONE))
    items[index - 1] = request(index, case=CASE_ONE, **overrides)
    return matrix(CaseRequestBinding(case_of(CASE_ONE), tuple(items)))


def _binding_with_raw_request(document_overrides: dict[str, Any]) -> CaseRequestBinding:
    """One binding whose repetition-one request document carries a raw override."""
    document = _FIXTURES.request_document()
    document["request_id"] = "rt-performance-raw-1"
    document["scenario"]["scenario_id"] = case_of(CASE_ONE).case_digest
    path: Any = document
    keys = list(document_overrides)
    for key in keys[:-1]:
        path = path[key]
    path[keys[-1]] = document_overrides[keys[-1]]
    return CaseRequestBinding(
        case_of(CASE_ONE),
        (
            real_time.validate_request_bytes(canonical_bytes(document)),
            *requests(CASE_ONE)[1:],
        ),
    )


@pytest.mark.parametrize(
    ("cases", "admitted", "reason"),
    [
        (({"rate": 13},), one_case_matrix(), "case_axis_value_out_of_range"),
        (({"unknown": 10},), one_case_matrix(), "case_axis_members_invalid"),
        ((), one_case_matrix(), "case_values_required"),
        ((CASE_ONE,), None, "case_request_matrix_required"),
        ((CASE_ONE,), matrix(binding("one", {"rate": 99})), "request_binding_case_mismatch"),
        ((CASE_ONE,), matrix(binding("one", {"rate": 12})), "request_binding_case_mismatch"),
        ((CASE_ONE,), _drifted(workload_digest="9" * 64), "request_identity_conflict"),
        ((CASE_ONE,), _drifted(probe_digest="9" * 64), "request_identity_conflict"),
        ((CASE_ONE,), _drifted(seed=8), "request_identity_conflict"),
        ((CASE_ONE,), _drifted(executable_digest="9" * 64), "request_identity_conflict"),
        ((CASE_ONE,), _drifted(warmup_iterations=5), "request_warmup_conflict"),
        ((CASE_ONE,), _drifted(max_messages=2_000), "request_message_budget_conflict"),
        (
            (CASE_ONE,),
            matrix(CaseRequestBinding(case_of(CASE_ONE), requests(CASE_ONE, repetitions=2))),
            "request_repetition_conflict",
        ),
        (
            (CASE_ONE,),
            matrix(
                CaseRequestBinding(
                    case_of(CASE_ONE), requests(CASE_ONE, repetitions=4, repetition_count=4)
                )
            ),
            "request_repetition_conflict",
        ),
        ((CASE_ONE, CASE_TWO), matrix(binding("one", CASE_ONE)), "request_binding_incomplete"),
        (
            (CASE_ONE, CASE_TWO),
            matrix(
                binding("one", CASE_ONE),
                binding("two", CASE_TWO, **CASE_TWO_STIMULUS),
                binding("three", {"rate": 12}),
            ),
            "request_binding_case_mismatch",
        ),
        (
            (CASE_ONE,),
            matrix(binding("one", CASE_ONE), binding("two", CASE_TWO, **CASE_TWO_STIMULUS)),
            "request_binding_unknown_case",
        ),
    ],
)
def test_invalid_inputs_are_rejected_before_any_effect(
    cases: tuple[dict[str, int], ...],
    admitted: CaseRequestMatrix | None,
    reason: str,
) -> None:
    calls = 0

    def executor(
        request: real_time.RealTimeRequest, *, probe_mode: ProbeMode
    ) -> real_time.RealTimeResult:
        nonlocal calls
        calls += 1
        return result_for(request)

    with pytest.raises(PerformanceExecutionError, match=reason):
        run_probe_calibration(
            plan(max_cases=2),
            cases,
            admitted,
            configuration(),
            executor=executor,
            metric_extractor=lambda _: {"control-latency": 1},
        )
    assert calls == 0


def test_malformed_matrices_are_refused_at_construction() -> None:
    with pytest.raises(PerformanceExecutionError, match="matrix bindings"):
        CaseRequestMatrix(())
    with pytest.raises(PerformanceExecutionError, match="axis case digest differs"):
        AxisCase(tuple(sorted(CASE_ONE.items())), case_digest=case_of(CASE_TWO).case_digest)
    with pytest.raises(PerformanceExecutionError, match="axis case digest differs"):
        AxisCase.from_mapping(
            {
                "values": [{"axis_id": "rate", "value": 10}],
                "case_digest": case_of(CASE_TWO).case_digest,
            }
        )
    with pytest.raises(PerformanceExecutionError, match="request binding case must be"):
        CaseRequestBinding((("rate", 10),), requests(CASE_ONE))
    with pytest.raises(PerformanceExecutionError, match="matrix bindings contain an invalid member"):
        CaseRequestMatrix((binding("one", CASE_ONE).case,))
    with pytest.raises(PerformanceExecutionError, match="request_binding_incomplete"):
        CaseRequestBinding(
            case_of(CASE_ONE), (requests(CASE_ONE)[1], requests(CASE_ONE)[2])
        )
    with pytest.raises(PerformanceExecutionError, match="request_binding_duplicate"):
        CaseRequestBinding(
            case_of(CASE_ONE), (requests(CASE_ONE)[0], requests(CASE_ONE)[0])
        )
    with pytest.raises(PerformanceExecutionError, match="request_binding_duplicate"):
        CaseRequestBinding(
            case_of(CASE_ONE),
            (requests(CASE_ONE)[1], requests(CASE_ONE)[2], requests(CASE_ONE)[2]),
        )
    with pytest.raises(PerformanceExecutionError, match="request_binding_case_mismatch"):
        CaseRequestBinding(
            case_of(CASE_ONE),
            (requests(CASE_ONE)[0], requests(CASE_ONE)[1], requests(CASE_TWO, "two")[2]),
        )
    with pytest.raises(PerformanceExecutionError, match="request_scenario_conflict"):
        CaseRequestBinding(
            case_of(CASE_ONE),
            (
                requests(CASE_ONE)[0],
                requests(CASE_ONE)[1],
                request(3, case=CASE_ONE, **CASE_TWO_STIMULUS),
            ),
        )
    with pytest.raises(PerformanceExecutionError, match="request_binding_duplicate"):
        CaseRequestMatrix(
            (
                binding("one", CASE_ONE),
                CaseRequestBinding(case_of(CASE_ONE), requests(CASE_ONE, "two")),
            )
        )
    tampered = binding("two", CASE_TWO, **CASE_TWO_STIMULUS)
    object.__setattr__(tampered, "requests", requests(CASE_ONE))
    with pytest.raises(PerformanceExecutionError, match="request_shared_across_cases"):
        CaseRequestMatrix(
            (
                binding("one", CASE_ONE),
                tampered,
            )
        )
    with pytest.raises(PerformanceExecutionError, match="matrix digest"):
        CaseRequestMatrix((binding("one", CASE_ONE),), matrix_digest_value="9" * 64)
    with pytest.raises(PerformanceExecutionError, match="request_binding_case_mismatch"):
        _swapped_case_case()
    for overrides in (
        {"workload_digest": "9" * 64},
        {"probe_digest": "9" * 64},
        {"seed": 8},
        {"executable_digest": "9" * 64},
        {"logger_poll_period_ns": 6_000_000},
        {"warmup_iterations": 5},
    ):
        with pytest.raises(PerformanceExecutionError, match="request_scenario_conflict"):
            _partially_drifted(**overrides)
        with pytest.raises(PerformanceExecutionError, match="request_scenario_conflict"):
            _replaced(2, **overrides)


def test_reordered_requests_are_canonically_ordered_within_a_case() -> None:
    honest = requests(CASE_ONE)
    shuffled = (honest[2], honest[0], honest[1])
    bound = CaseRequestBinding(case_of(CASE_ONE), shuffled)
    assert [item.digest for item in bound.requests] == [item.digest for item in honest]
    assert bound.request_for(2) is honest[1]
    assert bound.request_digests == tuple(item.digest for item in honest)


def test_record_round_trips_and_matches_the_closed_schema() -> None:
    record = execute_record()
    canonical = record.to_canonical()
    assert PerformanceExecutionRecord.from_mapping(copy.deepcopy(canonical)) == record
    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    Draft202012Validator.check_schema(schema)
    assert list(Draft202012Validator(schema).iter_errors(canonical)) == []
    canonical["unknown"] = True
    assert list(Draft202012Validator(schema).iter_errors(canonical))


def test_record_refuses_reordering_and_inconsistent_counts() -> None:
    record = execute_record()
    value = record.to_canonical()
    value["observations"] = list(reversed(value["observations"]))
    with pytest.raises(PerformanceExecutionError, match="sequences"):
        PerformanceExecutionRecord.from_mapping(value)

    value = record.to_canonical()
    value["observed_step_count"] += 1
    with pytest.raises(PerformanceExecutionError, match="observed_step_count"):
        PerformanceExecutionRecord.from_mapping(value)


def test_record_refuses_matrix_tampering() -> None:
    record = execute_record()

    value = record.to_canonical()
    value["matrix"]["bindings"][0]["request_digests"] = value["matrix"]["bindings"][0][
        "request_digests"
    ][:2]
    with pytest.raises(PerformanceExecutionError, match="request binding digest"):
        PerformanceExecutionRecord.from_mapping(value)

    value = record.to_canonical()
    value["matrix"]["bindings"][0]["case"]["values"][0]["value"] = 11
    with pytest.raises(PerformanceExecutionError, match="axis case digest differs"):
        PerformanceExecutionRecord.from_mapping(value)

    value = record.to_canonical()
    value["matrix"]["bindings"].append(copy.deepcopy(value["matrix"]["bindings"][0]))
    with pytest.raises(PerformanceExecutionError, match="request_binding_duplicate"):
        PerformanceExecutionRecord.from_mapping(value)

    value = record.to_canonical()
    value["matrix"]["matrix_digest"] = "9" * 64
    with pytest.raises(PerformanceExecutionError, match="matrix digest"):
        PerformanceExecutionRecord.from_mapping(value)

    value = record.to_canonical()
    value["matrix"]["bindings"][0]["request_digests"][0] = "9" * 64
    with pytest.raises(PerformanceExecutionError, match="request binding digest"):
        PerformanceExecutionRecord.from_mapping(value)

    value = record.to_canonical()
    value["observations"][0]["request_digest"] = value["matrix"]["bindings"][0][
        "request_digests"
    ][1]
    with pytest.raises(PerformanceExecutionError, match="not bound to its scheduled request"):
        PerformanceExecutionRecord.from_mapping(value)
