# Operating the TCI Performance Execution Boundary

## Purpose

Use this layer after a performance plan and real-time requests have been validated and after a
coordinator has separately authorized an execution adapter. The layer freezes order, preserves
request identity across probe modes, excludes warmups from calibration, and returns deterministic
evidence. It does not start a process by itself.

## Preparation

1. Pin the source commit, build, executable, machine, configuration, resource policy, workload,
   probe, and seed in one `ExperimentIdentity`.
2. Validate a `PerformancePlan` whose axes fit its case, elapsed-time, message, output, and worker
   budgets.
3. Select explicit case mappings from `expand_performance_axes(plan)`.
4. For each selected case, produce one `RealTimeRequest` per repetition and bind those requests to
   an `AxisCase` in a `CaseRequestBinding`. Keep scenario and process members identical across the
   paired probe conditions. The request scenario identifier must name the owning case digest.
5. Close the selected bindings in one `CaseRequestMatrix`. Do not share request objects or digests
   between cases.
6. Declare `CalibrationRunConfiguration` with integer tolerance numerator/denominator and maximum
   order effect.
7. Provide a coordinator-owned callable that serves exactly the supplied request once under the
   supplied `ProbeMode`. The callable is responsible for any already-authorized process isolation.
8. Provide a metric extractor that returns only plan metric IDs and nonnegative bounded integers.

## Run

```python
from adversarial_testing.tci import (
    AxisCase,
    CalibrationRunConfiguration,
    CaseRequestBinding,
    CaseRequestMatrix,
    run_probe_calibration,
)

axis_case = AxisCase(tuple(sorted(selected_cases[0].items())))
matrix = CaseRequestMatrix(
    (CaseRequestBinding(axis_case, tuple(validated_requests)),)
)
record = run_probe_calibration(
    plan,
    selected_cases,
    matrix,
    CalibrationRunConfiguration(1, 100, 0),
    executor=authorized_executor,
    metric_extractor=closed_metric_projection,
)
canonical_record = record.to_canonical()
```

For multiple cases, construct one `CaseRequestBinding` per case with that case's own scenario and
repetition requests, then pass all bindings to one `CaseRequestMatrix`. This is a required semantic
distinction: changing a rate, duration, jitter, contention, or recovery label without changing the
owned request stimulus is refused rather than measured under a false label.

The runner first builds and validates the entire schedule. Budget or identity failure occurs before
the first executor call. During collection, each result is rebound to the exact scheduled request.

## Review

Validate `canonical_record` with `schemas/tci/performance-execution.schema.json`, then reconstruct it
with `PerformanceExecutionRecord.from_mapping`. Retain the canonical bytes and digest alongside the
plan, request, executable, and isolation receipts.

Review these conditions before interpreting any envelope:

- sequence numbers are contiguous and schedule/request digests match;
- warmup observations are present but absent from every calibration pair;
- each measured repetition has the configured probe ordering;
- paired steps cite the same request digest owned by their case;
- matrix bindings cover every selected case exactly once and do not share request digests;
- refused observations contain no metric sample;
- incomplete pairs are classified `inconclusive`, never converted to zero; and
- repeated execution with identical injected results produces identical canonical evidence.

## Failure Handling

Input, budget, or identity errors reject the run before effects. Executor exceptions and result
admission failures become bounded observation dispositions so the evidence remains reviewable.
Unknown fields, sequence gaps, duplicates, mixed identities, inconsistent counts, and digest drift
fail closed during reconstruction.

Do not retry silently, substitute a request, infer a metric, repair a result, or promote an
inconclusive calibration. Any retry policy, live host execution, envelope interpretation, finding
acceptance, or patch recommendation belongs to a separately authorized coordinator stage.

## Verification

```text
python -m pytest tests/tci/test_performance_execution.py -q -p no:cacheprovider
python -m pytest tests/regression/test_performance_execution_boundary.py -q -p no:cacheprovider
python -m pytest tests -q -p no:cacheprovider
ruff check .
mypy --strict src/adversarial_testing/tci/performance_execution.py
git diff --check
```

All tests use injected doubles. The verification commands do not launch TCI or contact a live host.
