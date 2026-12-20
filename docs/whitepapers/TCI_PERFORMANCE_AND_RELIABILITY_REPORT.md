# TCI Performance and Reliability Characterization

**Author:** Mark Strachan

**Historical evidence:** Interim measured report through TASK-038 r1

**Target source:** `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`

**Executable SHA-256:** `00dbfd4d1668f9bde787d178f6212fa6a4226caef6a1c3b24bbfb5e7b3eed547`

**Environment:** One recorded Windows production-isolation host, software only

Language models and synthetic agents assisted with experiment design, implementation,
analysis, and drafting. Reported measurements remain bound to retained execution
records and deterministic analysis; model output is not treated as measurement.

The original sections retain the historical target and executable above. Their timings and affinity observations apply to that environment and workload. The [corrected follow-up](#corrected-tci-follow-up) has a separate target, executable, and denominator.

## Purpose

The ATS campaigns do more than search for defects. They also measure how a pinned TCI build behaves
under named workloads. This report accumulates those successful and unsuccessful observations into
a performance and reliability characterization that can support engineering decisions, regression
comparison, release review, and later statistical study.

This is a synthetically authored report assembled under Mark Strachan's direction from retained ATS
evidence. The local synthetic-agent workflow used Strata, a local model-serving runtime, with Qwen
3.8 Flash Next (`qwen3.8-flash-next-unsloth-ud-iq4_xs-v31`). In TASK-034 through TASK-038, that same
local Strata service also supplied the controlled concurrent model workload used to characterize TCI
scheduling behavior. The reported measurements came from native TCI executions and deterministic
evidence records, not from model estimates.

This is an observed operating envelope, not a hard real-time guarantee, certification, safety case,
or estimate of universal failure probability. Every statement is bounded by the named source,
executable, host, configuration, stimulus, repetitions, and evidence digest.

## Current evidence base

| Campaign | Variable | Levels | Production launches | Delivered / accepted inputs | Target faults | Isolation residue |
|---|---|---:|---:|---:|---:|---:|
| TASK-028 ascending and descending rate sweeps | Input rate | 100-1,000 messages/s | 132 | 7,700 / 7,700 | 0 | 0 |
| TASK-029 burst, idle, and recovery | Receive-silence gap | 40, 60, 120 ms | 21 | 336 / 336 | 0 | 0 |
| TASK-030 ordered delivery jitter | Alternating jitter amplitude | 0, 5, 15 ms | 21 | 315 / 315 | 0 | 0 |
| TASK-031 sender-time skew | Sender interval at fixed 20 ms delivery | 5, 15, 20, 25, 35 ms | 35 | 525 / 525 | 0 | 0 |
| TASK-031 r2 skew-boundary reduction | Sender interval at fixed 20 ms delivery | 16-20 ms | 35 | 525 / 525 | 0 | 0 |
| TASK-032 duplicate messages | Duplicate share | 0, 12.5, 25 percent | 21 | 336 / 294 | 0 | 0 |
| TASK-033 reordered messages | Adjacent reordered pairs | 0, 2, 4 per 16 messages | 21 | 336 / 294 | 0 | 0 |
| TASK-034 r1 affinity/load calibration | Unpinned or LP31; Strata idle or generating | 4 cells | 28 | 448 / 448 | 0 | 0 |
| TASK-034 r2 corrected affinity/load | Unpinned or LP31; Strata quiescent or generating | 4 cells | 28 | 448 / 448 | 0 | 0 |
| TASK-034 r3 topology confirmation | Unpinned, P-core 2, or E-core 31; idle or generating | 6 cells | 66 | 1,056 / 1,056 | 0 | 0 |
| TASK-035 processor-attribution sweep | Unpinned or five P-core placements; Strata idle or generating | 12 cells | 84 | 1,344 / 1,344 | 0 | 0 |
| TASK-036 partial reservation control | Unpinned, shared P-core 6, or Python-listener exclusion | 4 cells | 44 | 704 / 704 | 0 | 0 |
| TASK-037 launch-time inherited exclusion | Unpinned or P-core 6; listener excludes P-core 6 before worker launch | 2 cells | 22 | 352 / 352 | 0 | 0 |
| TASK-038 worker-level enforced exclusion | Unpinned or P-core 6; monitor enforces worker exclusion | 2 cells | 22 | 352 / 352 | 0 | 0 |
| **Total observed** | | | **580** | **14,777 / 14,693** | **0** | **0** |

All launches used the corrected pinned target, constant-position command geometry, the production
Windows isolation host, bounded resources, retained child results, and verified profile and sandbox
cleanup. Warmups and probe-on observations are included in launch and input totals. Performance
summaries below use probe-off measurements unless stated otherwise.

The current real-thread requests use a `1 ms` controller period, or a requested `1,000 Hz` cadence,
with the automatic wait strategy. Most campaigns leave processor placement to Windows. TASK-034
and TASK-035 additionally test declared logical-processor affinities and bind Strata activity to the
experiment identity. No campaign reserves a core exclusively for the TCI.

Zero observed faults across these structured launches is useful reliability evidence for the tested
conditions. It is not an independent random sample and therefore is not reported as a population
failure rate or confidence bound.

## Rate envelope

TASK-028 ran the same six rates in ascending and descending order to separate rate effects from host
order and scheduling effects. The corrected TCI accepted every command through the inclusive
1,000-message/s boundary.

| Rate (messages/s) | Samples | Median maximum lateness | Observed maximum-lateness range | Maximum control-call duration | Runs with skipped periods |
|---:|---:|---:|---:|---:|---:|
| 100 | 10 | 1.1402 ms | 0.8182-1.9087 ms | 55.1 us | 6 |
| 300 | 10 | 0.8811 ms | 0.7319-1.7043 ms | 69.8 us | 3 |
| 500 | 10 | 0.93425 ms | 0.7745-2.7702 ms | 88.6 us | 3 |
| 700 | 10 | 0.9217 ms | 0.7703-1.2366 ms | 72.9 us | 2 |
| 900 | 10 | 0.9160 ms | 0.6915-1.6776 ms | 92.8 us | 3 |
| 1,000 | 10 | 1.02095 ms | 0.8061-1.6108 ms | 107.1 us | 5 |

No monotonic rate-linked saturation appeared. The largest control-call duration, `107.1 us`, was
about 10.7 percent of the `1 ms` controller period. Lateness and skipped periods varied with run
order and host scheduling more strongly than with the tested rate. The experiment therefore
establishes an accepted-input envelope through 1,000 messages/s on this host, not a saturation
point or deadline guarantee.

Evidence manifests:

- ascending: `f5bd53c8a6ea13d94bf0b3c49f94f7d16784ba01018119e0bbe27e7da05d2d43`
- descending: `43a0064510c0a2671914579ed4a8ac2de65cf1ba3c1e037472961abab7ec53e5`

## Hold and recovery behavior

TASK-029 characterized state and recovery behavior around a configured `50 ms` hold threshold and
`200 ms` fault threshold.

| Receive-silence gap | Holding ticks | Median observed recovery latency | Recovery-latency samples | Skipped-period samples |
|---:|---|---:|---|---|
| 40 ms | 0, 0, 0 | 13.3 us | 10.8 us, 1.2029 ms, 13.3 us | 0, 0, 0 |
| 60 ms | 11, 10, 11 | 0.4915 ms | 0.9881 ms, 29.3 us, 0.4915 ms | 0, 0, 0 |
| 120 ms | 72, 72, 72 | 2.7809 ms | 2.7809, 3.0645, 2.5779 ms | 4, 1, 1 |

The 40 ms gap remained below the hold transition. The 60 and 120 ms gaps entered Holding and
returned to Running after accepted post-idle input. Longer silence increased observed recovery
latency and coincided with skipped controller periods, but produced no rejection or target fault.

Evidence manifest: `1d338078e6d49fd899757f4435b63f7d2109128d2924d6ff3ebaa744fbf20807`

## Ordered delivery-jitter behavior

TASK-030 held sender timestamps at `20 ms` spacing while applying deterministic alternating delivery
jitter. All fifteen commands in every launch remained ordered and accepted.

| Jitter amplitude | Median maximum lateness | Median p99 lateness | Median skipped periods | Maximum observed skipped periods |
|---:|---:|---:|---:|---:|
| 0 ms | 0.9949 ms | 0.8120 ms | 0 | 2 |
| 5 ms | 0.9962 ms | 0.8845 ms | 0 | 1 |
| 15 ms | 0.9748 ms | 0.7475 ms | 0 | 1 |

No monotonic scheduler degradation, state transition, rejection, or fault appeared as jitter rose
from 0 to 15 ms. The largest skip count occurred in the zero-jitter baseline, which supports the
interpretation that the small differences are host scheduling variation rather than a jitter-linked
TCI transition.

Evidence manifest: `d4c9697e42b57663dcbb91c631fe8cd5d45395be51642d54a3308b1dbdfd0ba5`

## Sender-time skew behavior

TASK-031 held delivery at `20 ms` while changing the interval between sender timestamps. All sender
intervals remained inside the configured inclusive `1-41 ms` admission range, so all messages were
accepted. The experiment nevertheless exposed a repeatable state transition.

| Sender interval | Final cumulative sender skew | Probe-off final states | Median first Holding time | Median Holding ticks |
|---:|---:|---|---:|---:|
| 5 ms | -210 ms | Holding, Holding, Holding | 66.0721 ms | 217 |
| 15 ms | -70 ms | Holding, Holding, Holding | 75.8619 ms | 193 |
| 20 ms | 0 ms | Running, Running, Running | not observed | 0 |
| 25 ms | +70 ms | Running, Running, Running | not observed | 0 |
| 35 ms | +210 ms | Running, Running, Running | not observed | 0 |

TCI interpolates on elapsed sender time while the producer supplies commands on elapsed receive
time. When sender intervals are shorter than delivery intervals, interpolation consumes the
available command window faster than delivery replenishes it. The observed transition is therefore
consistent with a command-window underrun into the normal Holding state, not a receive timeout,
ingress rejection, or target fault.

This is an important operating characteristic. Whether it is desirable behavior depends on the
product contract for sender-clock drift, buffering, and underrun policy. The current experiment
locates the transition between the tested `15 ms` and `20 ms` intervals but does not yet establish a
general sustainable clock ratio for every stream length or initial buffer depth.

Evidence manifest: `426442e832f01fcea167077add1c72714125a7b9097ee265786345bf72aeaa4c`

### Reduced sender-skew boundary

TASK-031 r2 reduced the broad transition to adjacent one-millisecond sender intervals.

| Sender interval | Probe-off final states | Holding ticks | Median first Holding time |
|---:|---|---|---:|
| 16 ms | Holding, Holding, Holding | 184, 179, 177 | 77.1491 ms |
| 17 ms | Holding, Holding, Holding | 165, 164, 171 | 77.0709 ms |
| 18 ms | Holding, Holding, Holding | 127, 129, 130 | 78.9096 ms |
| 19 ms | Running, Running, Running | 74, 55, 59 | 99.0342 ms |
| 20 ms | Running, Running, Running | 0, 0, 3 | 140.2225 ms when observed |

The repeatable **persistent-Holding** boundary lies between `18 ms` and `19 ms` for this
fifteen-command stream. The `19 ms` case underruns temporarily but recovers after later delivery.
The aligned `20 ms` case had one brief three-tick hold, showing that onset of any underrun remains
sensitive to ordinary host scheduling and is not a perfectly sharp clock-ratio threshold.

Evidence manifest: `42e2f330fa1bde147aa1169a9c379f5cfde386b5abf4968d6c52ac97c2e052bb`

### Observed controller cadence

Across all 35 TASK-031 r2 launches, the retained control telemetry contained 9,869 inter-tick gaps:

| Statistic | Inter-tick gap |
|---|---:|
| Median | 1.0283 ms |
| p95 | 1.2874 ms |
| p99 | 1.5810 ms |
| p99.9 | 2.4124 ms |
| Maximum | 3.2296 ms |
| At or below 2 ms | 9,835 / 9,869 (99.655%) |
| Above 2 ms | 34 / 9,869 (0.345%) |

The loop operated near the requested `1,000 Hz` cadence and almost all samples also fit inside a
`2 ms` interval, but neither a strict `1,000 Hz` nor a strict `500 Hz` deadline held for every tick.
This is valid observed soft-real-time performance on the recorded Windows host, not hard-real-time
conformance. Because concurrent Strata activity was not retained as an experiment identity member,
these observations must not yet be labeled as a controlled "under Strata load" result.

## Duplicate-message behavior

TASK-032 injected isolated duplicate sender timestamps while preserving nominal delivery cadence and
the following valid timestamp. The oracle required an exact ordered result vector, not merely a
successful process exit.

| Duplicate share | Injected per stream | Duplicate decisions | Final states | Holding ticks |
|---:|---:|---|---|---|
| 0 percent | 0 | 0 rejected in every run | Running, Running, Running | 0, 0, 0 |
| 12.5 percent | 2 | 2 rejected in every run | Running, Running, Running | 75, 75, 77 |
| 25 percent | 4 | 4 rejected in every run | Running, Running, Running | 0, 0, 3 |

All 42 injected duplicates were rejected as `rejected_duplicate_or_out_of_order`. All 294 valid
messages, including every message immediately following a duplicate, were accepted. Every launch
completed in Running without a fault or cleanup residue. The non-monotonic Holding behavior shows
that the placement and timing geometry of rejected messages matter more than duplicate percentage
alone; a percentage is not a complete workload description.

Evidence manifest: `ac58e002f9127ca9adb6429d20e32f2ee65c4dc12e043e625ceb9806b9fecd79`

## Reordered-message behavior

TASK-033 delivered streams containing isolated adjacent swaps. In each swap, the newer sender
timestamp arrived first and was accepted; the now-stale timestamp arrived second and had to be
rejected. The oracle retained and compared the complete ordered result vector.

| Reordered share | Adjacent swaps | Stale decisions | Final states | Holding ticks |
|---:|---:|---|---|---|
| 0 percent | 0 | 0 rejected in every run | Running, Running, Running | 0, 0, 0 |
| 12.5 percent | 2 | 2 rejected in every run | Running, Running, Running | 40, 36, 43 |
| 25 percent | 4 | 4 rejected in every run | Running, Running, Running | 0, 0, 0 |

All 42 stale messages were rejected as `rejected_duplicate_or_out_of_order`. All 294 non-stale
messages, including valid messages following each rejection, were accepted. Every launch completed
in Running without a target fault or cleanup residue. As with the duplicate campaign, the state
response was non-monotonic: two widely separated swaps produced repeatable transient Holding, while
four more regularly spaced swaps produced none. Reorder count is therefore not a sufficient
description of the workload; placement and command-window geometry are material.

Evidence manifest file: `97bc90024f27e461b4bd02971c9765c464f504b6451b93d73e18fe6f2b1ce21e`

## Controller affinity under local model load

TASK-034 compared unpinned controller execution with pinning to logical processor 31 while the
local Strata model service was either idle or observably generating. Revision 1 proved the active
load boundary but admitted residual GPU activity into three nominally idle observations, so its
four-cell comparison is retained as an inconclusive calibration run.

Revision 2 required zero in-flight requests and three consecutive GPU-utilization samples at or
below 10 percent before admitting an idle launch. It also reversed the complete block order. Every
active launch had an in-flight Strata request before and after the TCI run, every idle receipt stayed
at or below 6 percent GPU utilization, and every target launch completed in Running.

| Affinity / load | Maximum lateness samples | Median maximum lateness | p99 lateness samples | Skipped periods |
|---|---|---:|---|---|
| Unpinned / idle | 1.0539, 1.7470, 1.1810 ms | 1.1810 ms | 0.7382, 0.7884, 0.8080 ms | 1, 1, 1 |
| Unpinned / generating | 0.7691, 1.1758, 1.1997 ms | 1.1758 ms | 0.6225, 0.6497, 0.6092 ms | 0, 1, 1 |
| LP31 / idle | 1.6940, 0.9912, 1.7697 ms | 1.6940 ms | 0.9840, 0.8939, 0.9329 ms | 3, 0, 2 |
| LP31 / generating | 2.0982, 4.4580, 18.3996 ms | 4.4580 ms | 1.8628, 1.7150, 4.4635 ms | 9, 9, 51 |

Windows `GetSystemCpuSetInformation` identifies logical processors 0-15 as performance class and
16-31 as efficiency class on this Intel Core i9-14900HX host. Processor 31 is therefore an
efficiency-class core. R2 supported a candidate E-core affinity/load interaction: unpinned
execution remained near its idle envelope under generation, while LP31 showed a wider and worse
tail. The larger topology-aware r3 campaign below did not reproduce that E-core tail, so r2 remains
useful order-variation evidence but is superseded for host-configuration guidance.

Evidence manifest file: `c7d0967953e3842d5d5a230128584d16aedcd80ec21d0d228e7e62b0e97ce9b6`

TASK-034 r3 added a structurally identified performance core, increased each cell to five measured
repetitions, reversed probe order relative to r2, and retained all six topology/load cells. The
result separated one selected P-core from both the unpinned scheduler and the selected E-core.

| Affinity / load | All-launch maximum-lateness range | All-launch median | All-launch skipped periods |
|---|---:|---:|---:|
| Unpinned / idle | 0.9548-1.3783 ms | 1.0842 ms | 15 |
| Unpinned / generating | 0.6495-1.1873 ms | 0.8976 ms | 3 |
| E-core 31 / idle | 1.0454-1.8493 ms | 1.4627 ms | 40 |
| E-core 31 / generating | 0.7491-2.7503 ms | 1.3861 ms | 13 |
| P-core 2 / idle | 0.9234-6.7490 ms | 1.1926 ms | 35 |
| P-core 2 / generating | 12.7271-35.8508 ms | 31.2913 ms | 675 |

Every one of the eleven P-core-generating launches, including warmup and both probe orders, fell
outside the active unpinned and E-core ranges. All target runs still accepted every input, completed
without a fault, and cleaned up. One separately retained earlier attempt entered `Holding` at
31.6423 ms maximum lateness and 69 skipped periods, showing that the timing regime can affect the
TCI state machine without becoming a target fault.

This confirms a topology-specific host scheduling interaction, not a TCI interpolation defect and
not a general rule that performance cores are slower. Processor 2 was pinned but not exclusively
reserved; the most plausible current explanation is collision with Strata or related host work on
that logical processor. Windows' unpinned scheduler avoided the observed contention and is the
preferred configuration on this tested host until processor placement is characterized directly.

Evidence manifest file: `b7d9d8b76f8cf2f1d75fd2fc30f81652a9b6c5136e52936536ed7d54ab17ef3d`

TASK-035 sampled five performance-class logical processors and an unpinned control. It retained
per-logical-processor busy-time deltas and cycle deltas for the Strata listener process tree around
every launch. Each cell contains three probe-off measurements; the utilization attribution also
includes warmup and probe-on observations, for seven observations per cell.

| Affinity / load | Probe-off maximum-lateness samples | Median maximum lateness | Probe-off skipped periods | Selected-processor median busy |
|---|---|---:|---:|---:|
| Unpinned / idle | 0.9434, 1.4850, 1.0197 ms | 1.0197 ms | 0, 2, 1 | Not applicable |
| Unpinned / generating | 0.7552, 0.7299, 1.0019 ms | 0.7552 ms | 0, 0, 1 | Not applicable |
| P-core 0 / generating | 24.8410, 1.0222, 1.1878 ms | 1.1878 ms | 25, 1, 2 | 98.31 percent |
| P-core 2 / generating | 2.9743, 23.9993, 27.7172 ms | 23.9993 ms | 4, 25, 39 | 96.23 percent |
| P-core 6 / generating | 7.2706, 32.1007, 31.5382 ms | 31.5382 ms | 11, 85, 69 | 94.74 percent |
| P-core 10 / generating | 10.3806, 19.4990, 23.3406 ms | 19.4990 ms | 10, 36, 63 | 100.00 percent |
| P-core 14 / generating | 19.4871, 31.8739, 30.8352 ms | 30.8352 ms | 20, 67, 52 | 94.00 percent |

Under Strata generation, every selected P-core had a median observed busy share of 94-100 percent.
Four of five pinned placements had a median maximum lateness of 19.4990-31.5382 ms. P-core 0 was
usually near the unpinned envelope but still produced one 24.8410 ms excursion, so it is not a
reliably safe exception. The unpinned control remained between 0.7299 and 1.0019 ms while the
processor observer showed heavy activity across many logical processors. This directly supports
the scheduling-collision explanation: Windows can migrate the unpinned controller away from busy
logical processors, while single-processor affinity removes that option.

All 84 target launches completed, all 1,344 inputs were accepted, and every launch shut down
cleanly without a fault or isolation residue. Eighty-three launches ended in `Running`; one
P-core-14 generating launch ended in `Holding` after the timing disturbance. These are host
scheduling observations, not interpolation defects. The operational recommendation for this host
is now explicit: leave TCI execution unpinned while Strata is active unless a processor is reserved
and separately qualified for the controller.

Evidence manifest file: `11542192290e57d38c2321df83697ca08859df5926f3ddee39412f08717611b6`

TASK-036 attempted to distinguish shared-core contention from processor affinity itself. It placed
an unpinned control first, bracketed an exclusion block between two ordinary P-core-6 blocks, and
used five probe-off repetitions per block. Windows allowed the campaign to remove processor 6 from
the Strata Python listener and restore its original mask exactly. The access-protected `strata.exe`
worker remained outside the managed scope, however, so the middle block was only a partial
reservation and did not create an exclusive controller core.

| Condition | Probe-off maximum-lateness range | Median maximum lateness | Skipped periods |
|---|---:|---:|---:|
| Unpinned control | 0.6526-1.1165 ms | 1.0334 ms | 0, 1, 1, 1, 1 |
| P-core 6 shared A | 21.1239-32.9536 ms | 31.9085 ms | 28, 32, 39, 59, 116 |
| P-core 6 partial reservation | 24.6274-33.6971 ms | 30.6279 ms | 33, 43, 51, 54, 191 |
| P-core 6 shared B | 21.7543-32.9613 ms | 32.1467 ms | 23, 52, 84, 92, 102 |

The partial-reservation result remained inside the two shared-block envelopes and far outside the
unpinned envelope. This establishes that moving the Python listener alone is insufficient. It does
not establish that full worker exclusion is ineffective, because the worker responsible for model
execution was not excluded. All 44 launches completed without a fault or residue; 42 ended in
`Running` and two shared-block launches ended in transient `Holding`.

Evidence manifest file: `c3f1372d045aa590f4cb4b891753033e0a58691ea281a5fa11e28a20399a8a22`

TASK-037 moved the affinity exclusion to Strata startup. Before executing the server, a separate
launcher removed processor 6 from the Python listener's process mask. The retained launch receipt
and a live affinity read both recorded mask `4294967231`, with processor 6 absent. The server then
created its worker through the ordinary startup path. This tests launch-time inheritance more
strongly than TASK-036, but the access-protected worker's effective mask was still not directly
observable.

| Condition | Probe-off maximum-lateness samples | Median maximum lateness | Skipped periods | Processor-6 median busy |
|---|---|---:|---|---:|
| Unpinned with launch-time exclusion | 0.9061, 0.6861, 0.7072, 0.8998, 2.3226 ms | 0.8998 ms | 0, 0, 0, 0, 2 | Not applicable |
| P-core 6 with launch-time exclusion | 29.6679, 25.8989, 56.9638, 31.8140, 32.1878 ms | 31.8140 ms | 52, 27, 75, 67, 67 | 82.35 percent |

The pinned condition remained inside the prior shared-core timing regime rather than approaching
the unpinned envelope. All ten probe-off measurements ended in `Running`; across warmup and both
probe modes, 21 of 22 launches ended in `Running` and one calibration launch ended in `Holding`.
All 352 inputs were accepted, with no target fault or isolation residue.

This is a negative result for launch-time **listener** affinity as a sufficient reservation
mechanism. It is not proof that a verified exclusive core would be ineffective. Processor 6 still
showed an 82.35 percent median busy share during the pinned condition, and the campaign could not
directly prove the access-protected worker's effective affinity. The next reservation experiment
must observe or enforce the worker boundary itself before claiming that a core is reserved.

Evidence manifest file: `5d4dd5c73020be942b371e64fe18e63524de3999aa02ebbd58f1bc0879a91db9`

TASK-038 enforced the exclusion at the actual Strata worker boundary. The monitor recorded the
worker's initial and current process masks as `4294967231`, excluding processor 6, and observed one
intermediate restoration of the full `4294967295` mask. It corrected that restoration and retained
an affinity receipt with `affinity_correction_count` equal to one. This directly tests the boundary
that TASK-036 and TASK-037 could not observe or control.

| Condition | Probe-off maximum-lateness samples | Median maximum lateness | Skipped periods | Processor-6 median busy |
|---|---|---:|---|---:|
| Unpinned with worker exclusion active | 0.7774, 0.9302, 0.7765, 0.9730, 0.9172 ms | 0.9172 ms | 0, 0, 0, 0, 0 | Not applicable |
| P-core 6 with worker exclusion active | 0.7233, 0.9382, 1.4116, 2.1795, 0.8351 ms | 0.9382 ms | 0, 0, 2, 10, 0 | 1.79 percent |

Worker-level enforcement reduced the pinned median from TASK-037's 31.8140 ms to 0.9382 ms,
essentially matching the 0.9172 ms unpinned control. Processor 6 median busy share fell from 82.35
percent to 1.79 percent. All 22 launches ended in `Running`, all 352 inputs were accepted, and no
target fault or isolation residue was observed.

This is a positive result for verified worker-level resource partitioning on this host. It supports
Strata worker contention as the cause of the earlier pinned timing tail and establishes active
worker exclusion as an effective mitigation for the measured configuration. It does not establish
a hard real-time guarantee, effectiveness on another host, or correctness if the monitor is absent
or unable to restore a changed worker mask.

Evidence manifest file: `aa4772e5de6bfc3f1d33ad525aa8a6a109c42457644af0f53a01896060d191ba`

## Reliability interpretation

The current evidence supports these bounded statements:

1. The corrected TCI processed 14,777 delivered constant-position messages across 580 isolated
   launches without an observed target fault. It accepted 14,693 valid inputs and correctly rejected
   84 intentionally invalid inputs: 42 duplicate timestamps and 42 stale timestamps created by
   adjacent reordering.
2. The process boundary completed cleanup after every launch, with no retained AppContainer profile
   or sandbox residue.
3. The tested rate range did not reveal rate-linked saturation through 1,000 messages/s.
4. The tested hold transitions were coherent with the configured threshold and recovered without a
   fault before the configured fault timeout.
5. Ordered delivery jitter through 15 ms did not reveal a jitter-linked degradation.
6. Sender intervals below the fixed delivery interval produced a repeatable Holding transition
   without rejection or fault, while aligned and longer sender intervals remained Running.
7. Isolated duplicate sender timestamps were rejected exactly, and subsequent valid messages
   recovered immediately without poisoning ingress state.
8. Isolated adjacent reordering was also rejected exactly at the stale member, and every stream
   recovered to Running without a fault.
9. Local Strata generation did not degrade the tested unpinned TCI timing cell. R2's candidate
   E-core tail was not reproduced by the larger topology-aware r3 campaign and is not used for the
   final host-configuration recommendation.
10. Topology-aware confirmation found the large repeatable active-load tail on pinned P-core 2,
    while both unpinned and E-core 31 execution remained near their prior envelopes. The current
    safe host default is therefore unpinned execution, not a blanket preference for either core class.
11. Direct processor attribution extended the active-load tail across four of five sampled P-core
    placements and observed a large excursion on the fifth. Selected-core busy share was 94-100
    percent during generation, while unpinned execution stayed within 0.7299-1.0019 ms. This supports
    contention with model-service work as the mechanism and strengthens the unpinned recommendation.
12. Excluding only the Strata Python listener from P-core 6 did not reduce the pinned-controller tail.
    Because the access-protected `strata.exe` worker remained outside the affinity scope, TASK-036 is
    a negative control for listener placement and not a completed exclusive-core reservation test.
13. Excluding P-core 6 from the listener before it launched the worker also did not reduce the
    pinned-controller tail: the median remained 31.8140 ms while unpinned execution remained at
    0.8998 ms. Processor 6 still showed an 82.35 percent median busy share, so TASK-037 rejects
    listener-level inherited affinity as a sufficient reservation mechanism but still does not
    establish a verified worker-level exclusive reservation.
14. Enforcing exclusion at the actual Strata worker boundary reduced the pinned median maximum
    lateness from 31.8140 ms to 0.9382 ms, close to the 0.9172 ms unpinned control, while processor 6
    median busy share fell from 82.35 percent to 1.79 percent. The monitor observed and corrected one
    worker affinity reset. This establishes active worker-level exclusion as an effective mitigation
    for the measured host and workload, while leaving broader and hard real-time claims unmade.

These statements do not establish behavior under moving trajectories, arbitrary message grammars,
consecutive or mixed reorder bursts, long-duration load, host contention, network transport, ROS2, robot or
hardware execution, another machine, or another executable identity.

## Report production rule

Each accepted performance campaign now produces three linked outputs:

1. immutable machine-readable evidence and a complete digest manifest;
2. a campaign disposition recording a defect, transition, observed envelope, or inconclusive result;
3. an update to this cumulative characterization, including successful behavior and limitations.

Probe-calibration classifications compare instrumentation-on and instrumentation-off observations.
They must not be presented as classifications of differences between workload levels. Cross-level
claims come from the retained probe-off measurements and the declared campaign design.

## Planned extensions

The next report revisions should add:

- consecutive duplicate/reorder bursts and mixed structural disturbances;
- sustained-duration sweeps and recovery after sustained load;
- longer-duration and multi-processor validation of the active worker-affinity guard;
- production documentation for the host resource-partition policy and investigation of a native
  Windows worker-affinity option that would avoid corrective monitoring;
- larger order-balanced contention repetitions sufficient to estimate timing tails;
- moving but mechanically feasible trajectories;
- larger repetition counts for tail distributions and confidence intervals;
- before/after comparisons for accepted TCI changes; and
- a clean-host reproduction bundle that regenerates tables from retained evidence.

The public release should export the currently local campaign runners and scrubbed evidence into a
reviewed repository-owned bundle. Until then, the hashes above identify the retained local evidence
but do not by themselves make the study independently reproducible.

## Corrected TCI follow-up

The bounded TASK-050 through TASK-059 study used TCI `4f3b869c86f6a2b1edea70243027f849c0e5d6d8` on `ats/minimum-interval-inclusive-v1.0.1`, with closed request and result schemas and profile `tci-real-thread-v1.0.1-corrected`. The bridge was built with MSVC 19.50.35720.0 x64, NMake Release, and `/MT`. Its byte SHA-256 is `e3fb4b7774264b48d3ed101ddd78fa62797e3bc7a7fa67deb1624180f3c96266`. A separate `/MD` native build passed all 11 registered suites. See the [version and schema map](../operator/REPOSITORY_AND_VERSION_MAP.md) and [reproduction guide](../operations/REPRODUCTION_GUIDE.md).

### Launch and command accounting

Of 158 planned slots, 150 were attempted and 149 started the bridge. The study admitted 148 launches, recorded one warmup failure after launch, and refused one slot before launch. The failed warmup has no verified delivery count. Admitted runs account for 3,514 deliveries, comprising 3,454 accepts and 60 expected stale rejections. Excluding 24 admitted warmups leaves 124 measured launches and 2,980 deliveries, with 2,932 accepts and 48 expected stale rejections. Admitted receipts record zero process, profile, and sandbox residuals. The failed warmup checked for processes before job closure, and its retained record lacks independent post-close process confirmation. The subsequent isolation path closes the job and waits for the owned child before checking residuals.

### Software behavior and timing

| Workload | Corrected-build observation |
| --- | --- |
| 100, 300, and 500 messages/s | All scheduled deliveries in the admitted rate runs were accepted and the runs ended Running. The original off-first 300 messages/s timing signal did not meet the preregistered same-sign rule in both probe orders. |
| 40, 60, and 120 ms idle | Holding occurred in 0/7, 7/7, and 7/7 runs, respectively. The 60 and 120 ms cases recovered to Running. All 18 runs in the counterbalanced 120 ms follow-up reproduced Holding and recovery. Timing direction by probe mode was mixed. |
| 0, 5, and 15 ms ordered jitter | All 450 deliveries were accepted. All runs ended Running without fault. Transient Holding occurred in 2/10, 10/10, and 10/10 runs. Maximum observed receive-gap ranges were 20.1483–20.5370, 25.1737–25.6568, and 35.1055–35.7188 ms. Endpoint Holding is consistent with an exhausted interpolation window below the 100 ms receive-Hold threshold. |
| 0, 2, and 4 adjacent swaps | All per-index verdicts matched. Of 480 deliveries, 420 were accepted and 60 were expected stale rejections. All 36 Holding episodes recovered to Running, all 60 fresh inputs after stale inputs were accepted, and all 30 runs ended Running without fault. |
| Short sustained ingress | One excluded 1 s qualification and four measured 1/2/2/1 s runs at 100 messages/s with a 500 Hz controller admitted all 740 deliveries. Runs recovered after idle and finished in endpoint Holding without faults. Across the measured probe-off runs, p99 controller lateness ranged from 0.5946 to 0.7367 ms, with 0, 2, 0, and 0 skipped periods in order. |
| Quiet versus loaded | The per-processor counter guard refused before either the bridge or the load worker started. Corrected-build contention and affinity effects remain unsupported on this host. |

The 100 messages/s, 100 ms calibration classified the native wall-time probe effect as negligible under its frozen criteria. Other probe effects varied with case, metric, or order. The timing rows describe short software-only captures on one host. Holding denotes a software state. These results establish neither physical response nor a hard-real-time guarantee.

### Subnormal boundary regression

Ancestor commit `cb152de2550786512c793c4862d9eec70783784d` changed configuration to check the represented accelerations at both polynomial boundaries before committing a segment. It returns `NonFiniteCoefficients` when the representation loses a requested nonzero subnormal. The exact-current native tests cover rejection where the smallest nonrepresentable start or end subnormal would be lost and exact preservation of a representable subnormal at both boundaries. The earlier finite-duration grid and sender-ingress probes ran on separately pinned ancestors. The corrected real-thread workload supplies no subnormal-specific before/after comparison.

Evidence ledger SHA-256 `bdb3e588962f1a827627c306891256760016639005aa8037d8373ef0d5f6bba9`. The [release plan](../PUBLIC_RELEASE_AND_REPRODUCTION.md) specifies the reviewed export and clean-clone gates.

<!-- PDF_RELEASE_LINKS:START -->
## Immutable Release Links

- [Evidence-First Improvement PDF](https://github.com/mstracha/adversarial-testing-system/releases/download/v1.0.0/evidence-first-teleoperation-case-study.pdf)
- [Publication Index PDF](https://github.com/mstracha/adversarial-testing-system/releases/download/v1.0.0/publication-index.pdf)
- [ATS over TCI Campaign PDF](https://github.com/mstracha/adversarial-testing-system/releases/download/v1.0.0/ats-tci-whitepaper.pdf)
- [TCI Performance and Reliability PDF](https://github.com/mstracha/adversarial-testing-system/releases/download/v1.0.0/tci-performance-and-reliability.pdf)
- [TCI v1.0.0 Release](https://github.com/mstracha/teleoperation-command-interpolator/releases/tag/v1.0.0)
- [TCI v1.0.1 Release](https://github.com/mstracha/teleoperation-command-interpolator/releases/tag/v1.0.1)
- [ATS v1.0.0 Release](https://github.com/mstracha/adversarial-testing-system/releases/tag/v1.0.0)
- [Cached ATS v1.0.0 Release](https://github.com/mstracha/cached-adversarial-testing-system/releases/tag/v1.0.0)

<!-- PDF_RELEASE_LINKS:END -->
