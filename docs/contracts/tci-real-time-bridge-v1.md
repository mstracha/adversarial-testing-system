# TCI Real-Thread Bridge Contract v1

## Status and authority

This contract freezes the data boundary and the native bridge source for a later ATS adapter to the
public Teleoperation Command Interpolator (TCI) `RealTimeHarness`. TASK-024 supplies contract,
schemas, Python records, bridge source, and build instructions only. It authorizes no adapter
launch, subprocess, compilation, network operation, model call, provider contact, live host
inspection, campaign execution, retained evidence write, patch, or integration.

Nothing in this task compiles or executes TCI, launches a process, inspects live host state, or
grants model authority. Host compilation, production isolation, probe calibration, and live campaign
execution are later acceptance activities performed by a separately authorized task with its own
approval, and supplying a record here is never authorization to run it.

The self-contained Draft 2020-12 schemas are the structural authority:

- `schemas/tci/real-time-request.schema.json`
- `schemas/tci/real-time-result.schema.json`

JSON Schema cannot compare sibling numbers, prove sequence continuity, or reconcile a child document
with process facts. The exact semantic predicates in `adversarial_testing.adapters.tci.real_time`
are therefore equally normative. A future adapter runs them after schema validation and before
launch or classification, and may not replace them with an approximation.

## Pinned identity

| Item | Exact value |
| --- | --- |
| Repository | `https://github.com/mstracha/teleoperation-command-interpolator` |
| Release | `1.0.1-candidate` (local corrected checkout, never a published release) |
| Commit | `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1` |
| Build id | `tci-1.0.1-candidate-msvc19.50-x64-release-bridge` |
| Profile id | `tci-real-thread-v1.0.1-candidate` |
| Profile digest | `4584508aad543f0370c61a5f1592fb88c788052b1d59760df3bc3b8862dac279` |
| License | MIT |

The commit, build fields, profile id, and profile digest are schema constants, not syntax patterns.
The published virtual-time profiles in `docs/contracts/tci-process-v1.md` are a separate lineage and
are never consulted, merged, or defaulted here. A request that names a virtual-time identity is a
rejection. Only the executable digest remains a per-build content identity.

## Pinned public interface

The bridge calls exactly one TCI class. Every field below is the pinned spelling at commit
`f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`.

| Pinned declaration | Bridge use |
| --- | --- |
| `RealTimeHarness(const JointLimits&, const InterpolatorConfiguration&)` | sole constructor call |
| `RealTimeRunResult run(const RealTimeScenario&) const` | sole entry point |
| `RealTimeScenario::{run_duration, controller_period, logger_poll_period, startup_delay, maximum_controller_ticks, controller_wait_preference, controller_logical_processor, commands}` | request fields, in order |
| `RealTimeScheduledCommand::{delivery_offset, command}` | one scheduled command |
| `TargetCommand::{sender_time, positions}` | sender instant and six joint positions |
| `JointLimits` = `std::array<JointLimit, JointCount>` (6) | six ordered limit ranges |
| `JointLimit(minimum_position, maximum_position, minimum_velocity, maximum_velocity, minimum_acceleration, maximum_acceleration, minimum_jerk, maximum_jerk)` | eight doubles, min/max pairs |
| `InterpolatorConfiguration::{minimum_message_interval, maximum_sender_interval, hold_timeout, fault_timeout}` + `isValid()` | derived ceilings, then pinned validity |
| `ControllerWaitPreference::{Automatic, PortableConditionVariable, WindowsHighResolutionWaitableTimer}` | request wait strategy |
| `ControllerWaitStrategy::{PortableConditionVariable, WindowsHighResolutionWaitableTimer}` | achieved strategy observation |
| `ControllerAffinityResult::{NotRequested, Applied, Unsupported, InvalidLogicalProcessor, ApplicationFailed}` | affinity observation |
| `RealTimeRunOutcome::{Completed, Faulted, InvalidRunDuration, InvalidControllerPeriod, InvalidLoggerPeriod, InvalidStartupDelay, DeliveryOffsetsOutOfOrder, ControllerTickLimitExceeded}` | run outcome |
| `InterpolatorState`, `FaultReason`, `ShutdownPhase`, `CommandResult`, `ControlResult` | closed vocabularies |
| `InputTelemetrySample`, `ControlTelemetrySample`, `ControllerTimingSample` | evidence streams |

No other TCI declaration is reachable from the bridge. The harness is constructed once and run once;
there is no retry, no second target, and no fallback.

## Request model

One request is one canonical JSON object on stdin. It carries the pinned target, build, and profile
identity; the externally verified executable digest; fixed no-authority process facts; the TASK-023
measurement binding (workload digest, probe digest, seed, warmups, repetition index and count,
message budget, unit system); and one bounded real-thread scenario.

Closed ceilings: durations at most `1,000,000,000,000` ns, controller and logger periods at most
`1,000,000,000,000` ns, at most `10,000,000` controller ticks, at most `4,096` commands, at most
`1,000` repetitions, and affinity logical processors in `[0, 63]` because the pinned Windows
implementation is a pointer-width `SetThreadAffinityMask`. `null` means no affinity request.

Delivery offsets are absolute nanoseconds from the run start, nonnegative, non-decreasing, and at
most `1,000,000,000,000` ns. The interpolator configuration represents strict ordering structurally:

```text
maximum_sender_interval = minimum_message_interval + sender_interval_margin
fault_timeout           = hold_timeout + fault_timeout_margin
```

Both margins are positive and each derived value is capped at `2,000,000,000,000` ns, so an invalid
ordering cannot be represented. Joint limits are six objects with ordered `minimum`/`maximum` finite
doubles in radians and its per-second derivatives.

The request rejects: unknown members, bool-as-integer, non-finite numbers, malformed digests,
arbitrary paths, non-monotonic schedules, invalid affinity, unsupported wait strategies, oversized
values, and any identity that is not the compiled-in profile.

## Child document and field mapping

The bridge writes exactly one JSON object to stdout and nothing else. The trusted host wraps it into
the result envelope; the child never carries a path, command, environment value, credential, or
network fact.

| Child member | Pinned source |
| --- | --- |
| `contract_version` | constant `tci-rt-child/1` |
| `run.outcome` | `RealTimeRunResult::outcome` |
| `run.final_state` | `RealTimeRunResult::final_state` |
| `run.fault_reason` | `RealTimeRunResult::fault_reason` |
| `run.shutdown_phase` | `RealTimeRunResult::shutdown_phase` |
| `run.configured_run_duration_ns` | `configured_run_duration` |
| `run.configured_controller_period_ns` | `configured_controller_period` |
| `run.configured_logger_poll_period_ns` | `configured_logger_poll_period` |
| `run.configured_startup_delay_ns` | `configured_startup_delay` |
| `run.configured_wait_preference` | `configured_controller_wait_preference` |
| `run.controller_wait_strategy` | `controller_wait_strategy` (achieved, not requested) |
| `run.requested_controller_logical_processor` | `requested_controller_logical_processor` or `null` |
| `run.controller_affinity_result` | `controller_affinity_result` |
| `run.scheduled_command_count` | `scheduled_command_count` |
| `run.delivered_command_count` | `delivered_command_count` |
| `run.controller_tick_count` | `controller_tick_count` |
| `run.skipped_controller_period_count` | `skipped_controller_period_count` |
| `run.p50_controller_lateness_ns` | `p50_controller_lateness` |
| `run.p95_controller_lateness_ns` | `p95_controller_lateness` |
| `run.p99_controller_lateness_ns` | `p99_controller_lateness` |
| `run.maximum_controller_lateness_ns` | `maximum_controller_lateness` |
| `run.maximum_control_call_duration_ns` | `maximum_control_call_duration` |
| `run.wall_time_ns` | `wall_time` |
| `run.dropped_input_telemetry_count` | `dropped_input_telemetry_count` |
| `run.dropped_control_telemetry_count` | `dropped_control_telemetry_count` |
| `evidence.capture.input_complete` | `dropped_input_telemetry_count == 0` |
| `evidence.capture.control_complete` | `dropped_control_telemetry_count == 0` |
| `evidence.input_telemetry[]` | `input_telemetry` in drain order |
| `evidence.input_telemetry[].sequence` | bridge drain index (the pinned sample has no sequence) |
| `evidence.input_telemetry[].received_time` | `received_time` in the controller clock domain |
| `evidence.input_telemetry[].sender_time` | `sender_time` in the sender clock domain |
| `evidence.input_telemetry[].commanded_positions` | `commanded_positions` (six values) |
| `evidence.input_telemetry[].result` | `CommandResult` |
| `evidence.control_telemetry[]` | `control_telemetry` in drain order |
| `evidence.control_telemetry[].controller_time` | `controller_time` (controller domain) |
| `evidence.control_telemetry[].target_positions` | `target_positions` (six values) |
| `evidence.control_telemetry[].segment_elapsed_ns` | `segment_elapsed_nanoseconds` |
| `evidence.control_telemetry[].segment_duration_ns` | `segment_duration_nanoseconds` |
| `evidence.control_telemetry[].result` | `ControlResult` |
| `evidence.control_telemetry[].state` | `InterpolatorState` |
| `evidence.control_telemetry[].fault_reason` | `FaultReason` |
| `evidence.control_telemetry[].failed_command` | `failed_command`, or `4` for `NoFailedCommand` |
| `evidence.control_telemetry[].failed_joint` | `failed_joint`, or `6` for `NoFailedJoint` |
| `evidence.control_telemetry[].has_target` | `has_target` |
| `evidence.control_telemetry[].trajectory_failure_time_seconds` | pinned value, else `null` |
| `evidence.control_telemetry[].trajectory_failure_value` | pinned value, else `null` |
| `evidence.controller_timing[]` | `controller_timing` in drain order |
| `evidence.controller_timing[].scheduled_offset_ns` | `scheduled_offset` |
| `evidence.controller_timing[].actual_start_offset_ns` | `actual_start_offset` |
| `evidence.controller_timing[].lateness_ns` | `lateness` |
| `evidence.controller_timing[].update_duration_ns` | `update_duration` |

The two trajectory members are emitted only for a trajectory fault reason; every other reason emits
`null`. The pinned sample always carries both numbers, so the reason decides whether they are
evidence. Sender and controller clock domains stay distinct and are never merged or offset.

## Result envelope and reconciliation

The result envelope records the process disposition, the identity status, the closed identity, the
process facts, the evidence completeness, the run measurements, the evidence, and bounded
diagnostics. It interprets no performance envelope, declares no defect, and claims no hard real-time
behaviour: every timing member is a portable scheduler observation in integer nanoseconds.

`request_bound` identity reproduces the request digest, profile digest, target commit, build id,
executable digest, workload digest, probe digest, seed, and repetition index. The run must report
back exactly the configuration the request handed the harness. Percentiles are order statistics of
one lateness sample set and must be non-decreasing. Complete evidence requires gap-free drain
sequences, counts that reconcile with the run, a terminal control sample consistent with the final
state and fault reason, and no telemetry for an early-return outcome. Incomplete evidence requires
an actual drop. A run paired with a nonzero exit, an abnormal termination, or unparsed stdout is a
contradiction and is rejected.

## Native bridge boundary

`native/tci_real_time_bridge/main.cpp` reads one bounded UTF-8 JSON request from standard input,
calls only the pinned `RealTimeHarness` interface, and emits one bounded JSON child document to
standard output. It follows the established virtual-time bridge's strict parsing and deterministic
emission patterns: bounded depth, string length, collection size, and byte ceilings; rejection of
duplicate members, non-finite constants, malformed UTF-8, and trailing data; and fixed field order.

The bridge never writes a file, never opens a socket, never spawns or shells out, never reads the
environment or command line, never loads a library or path, never retries, and never falls back to
another target. It performs no live host inspection: affinity is requested only when the request
supplies a logical processor, and the applied outcome is whatever the pinned harness reports.
Deterministic emission uses fixed field order, no insignificant whitespace, shortest-round-trip
decimal doubles, and integer nanoseconds.

Closed exit codes: `0` success, `2` invalid request, `3` harness failure, `4` output limit, `5`
internal error. No exit path emits a partial child document.

## Verification and later acceptance

Run the focused contract and static suites, then the full suite, Ruff, strict mypy, lock
verification, and diff hygiene. The static suite proves the bridge source contains no forbidden API
and references no TCI declaration other than `RealTimeHarness` and its pinned supporting types.

Host compilation of the bridge against the pinned checkout, production isolation attestation, probe
calibration, and live campaign execution are later acceptance activities. This contract only states
the shape they must consume.
