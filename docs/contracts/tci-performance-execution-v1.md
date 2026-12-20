# TCI Performance Execution Contract v1

## Status

This contract defines the deterministic scheduling and evidence-collection boundary between the
source-informed performance plan and an externally authorized real-thread executor. It does not
launch TCI, discover an executable, inspect a host, open a network connection, retain campaign
evidence, interpret an envelope, accept a finding, or authorize a source change.

The canonical implementation is `adversarial_testing.tci.performance_execution`. The canonical
record schema is `schemas/tci/performance-execution.schema.json`.

## Inputs

The boundary accepts only:

1. a validated `PerformancePlan`;
2. an explicit subset of cases from that plan's deterministic axis expansion;
3. a closed `CaseRequestMatrix` with one binding for every selected case and one validated
   `RealTimeRequest` for every measured repetition of that case;
4. a `CalibrationRunConfiguration` containing exact integer tolerance and order-effect limits;
5. an injected `ProbeStepExecutor`; and
6. an injected metric extractor returning only registered metric identifiers and nonnegative
   bounded integers.

The plan and every binding must agree on workload digest, probe digest, seed, repetitions, warmup
count, message budget, elapsed-time budget, and output budget. Each request names its canonical
owning case through the scenario identifier. Missing, extra, duplicate, unknown, swapped, or
incomplete bindings and any shared request digest are rejected before the executor is called.

## Deterministic Schedule

Cases are admitted in caller order after exact membership validation. The matrix is then closed
over exactly that selected set. Each case contains the declared excluded warmups followed by one
probe-off/probe-on pair per repetition, or the inverse when the plan explicitly selects probe-on
first. Sequences are contiguous and one-indexed.

Both probe modes in a repetition receive the same immutable `RealTimeRequest` object owned by that
case. Warmups receive only the owning case's repetition-one request. Two differently labeled cases
cannot share a request digest. Probe mode distinguishes schedule positions; it cannot change
target, source, build, executable, machine, configuration, resource policy, workload, seed,
scenario, process policy, or repetition identity.

## Observation Admission

The executor is the only effect boundary. Its returned value must be a validated `RealTimeResult`
bound to the exact request digest and identity. Nonzero exits, launch refusals, malformed results,
binding mismatches, executor exceptions, and invalid metric projections are retained as closed
refusal observations. They never become zero samples or successful measurements.

Warmup observations remain in the evidence record with their dispositions and digests but never
enter a `CalibrationPair`. Measured observations contribute only allowlisted integer samples.
Calibration delegates unchanged to `calibrate_probe`; this layer performs no subtraction,
threshold adjustment, envelope interpretation, defect classification, or recommendation.

## Canonical Evidence

`PerformanceExecutionRecord.to_canonical()` emits the only execution-evidence shape. It contains:

- contract version, plan digest, experiment identity, schedule digest, and matrix digest;
- the closed case/request projection, including canonical case values, ordered request digests,
  scenario digests, and binding digests;
- contiguous closed observations with semantic digests and bounded diagnostics;
- exact metric/case calibration pairs and their pure calibration results;
- derived warmup, measured, observed, and excluded-warmup counts; and
- a record digest over the semantic identity of those members.

Every owned JSON object is closed. Collections and integers are bounded. Parsing rejects unknown
members, duplicate or reordered steps, sequence gaps, mixed plans or identities, unknown cases,
inconsistent metric sets, inconsistent counts, and digest disagreement. Replaying identical inputs
and injected results produces byte-identical canonical evidence.

## Authority Boundary

This contract grants no executable lookup, process creation, host inspection, environment access,
network access, provider or model call, cache use, oracle truth, evidence publication, finding
acceptance, patch, integration, ROS2, robot, or hardware authority. A coordinator must authorize and
construct the injected executor separately under the real-time process and isolation contracts.

The record is measurement evidence, not a performance verdict or a claim that TCI is safe.

