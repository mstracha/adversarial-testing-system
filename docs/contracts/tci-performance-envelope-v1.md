# TCI Performance-Envelope Contract v1

## Status and authority

This contract freezes deterministic records and pure interpretation rules for a later, separately
authorized TCI performance campaign. It does not execute TCI, launch a process, inspect a host,
contact a provider, write campaign evidence, accept a finding, select or apply a patch, or
authorize integration. The Python records and the two Draft 2020-12 schemas are structural
authorities. Cross-record identity and arithmetic rules in this document and
`adversarial_testing.tci.performance` are equally normative.

Source inspection creates hypotheses only. It is never an observation, oracle result, finding, or
proof of a runtime weakness. Model output may summarize already supplied observations and draft
advisory alternatives; it has no measurement, classification, patch, acceptance, or integration
authority.

## Frozen identity

Every plan binds a 40-hex TCI source commit and SHA-256 identities for the build, executable,
machine, configuration, resource policy, workload, and probe, plus one uint64 seed. Results repeat
the complete identity and bind the plan digest. Calibration never compares records with different
identities. Repository source citations use relative POSIX locations under the same pinned commit;
absolute paths, traversal, URLs, source payloads, and credentials are outside the contract.

## Plans and finite stress axes

A plan supplies an excluded warmup count, a finite repetition count, and exactly one deterministic
alternating order: probe-off first or probe-on first. It declares finite ceilings for cases,
messages per case, elapsed milliseconds, output bytes, and contention workers.

The closed axis vocabulary is rate, burst, jitter, sender-time skew, duplicate percentage,
reordering percentage, sustained duration, host contention, and recovery. Each axis is an inclusive
integer progression with a positive step and compatible unit. Percentage values use basis points.
Axes are sorted by identifier and their Cartesian product is expanded lexicographically. Admission
fails before expansion if the product exceeds the case ceiling or if duration or contention exceed
their resource ceilings. Expansion only returns data; it performs no work.

## Source-informed hypotheses

Each hypothesis contains one or more pinned source locations, a suspected mechanism, bounded
stimulus, expected observable, counter-observation, and reduction strategy. The counter-observation
must differ from the expectation so that the hypothesis can be falsified. A hypothesis cannot carry
execution, oracle, finding, patch, credential, or integration authority.

## Probe calibration

One calibration pair carries the complete experiment identity, plan digest, metric and unit,
repetition/interleaving policy, probe-off and probe-on samples, a nonnegative rational tolerance,
and an integer order-effect ceiling. A repetition may contain at most one sample in each mode.

Calibration is valid only when every configured repetition has both modes. Missing or unequal
samples are `inconclusive`; no subtraction is performed. A zero aggregate probe-off baseline is
also `inconclusive`. For complete pairs, arithmetic is exact:

```text
delta = sum(probe-on) - sum(probe-off)
negligible iff abs(delta) * tolerance_denominator
                   <= sum(probe-off) * tolerance_numerator
```

The reduced signed rational delta is reported. If the range of paired deltas exceeds the declared
order-effect ceiling, calibration is `inconclusive`. Otherwise a tolerance tie is `negligible` and
a strict excess is `material`. Only `negligible` calibration permits contract interpretation;
material calibration remains an observation but cannot be mechanically subtracted.

## Interpretation

An explicit contract pass or explicit contract failure requires a versioned requirement identifier,
requirement digest, metric identity, closed predicate (`at_most`, `at_least`, or `equal`), and
integer threshold. The predicate is evaluated mechanically against the conservative edge of the
observed envelope. Without that binding, the only permitted labels are observed envelope,
transition, saturation, degradation, recovery, or inconclusive. An unstated preference, ambiguous
threshold, source comment, model opinion, or policy choice cannot become a defect claim.

Missing metrics and non-negligible probe effects are inconclusive. Measurements remain immutable:
advisory change options bind an envelope digest and state a policy choice, predicted effect,
tradeoffs, and required validation. They cannot alter measurements or select, apply, accept, or
integrate a change.

## Claim boundary

These records can establish that a bounded offline interpretation is deterministic and correctly
qualified. They cannot establish real-time guarantees, universal performance, production behavior,
ROS2 behavior, robot or hardware safety, certification, or a TCI defect without the separate
execution, evidence, mechanical requirement, replay, and human-review gates.
