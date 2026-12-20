# TCI Performance-Envelope Operations Boundary

## Purpose

The TASK-023 surface is an offline planning and interpretation library. It does not execute TCI,
launch processes, inspect machine state, create traffic, use an adapter, write retained evidence,
or contact a model or network. Supplying a record is not authorization to run it.

## Preparing a plan

1. Pin the reviewed TCI source commit, build, executable, machine, configuration, resource policy,
   workload, probe, and seed identities.
2. Cite repository-relative source locations only. Record a falsifying counter-observation for every
   source-informed hypothesis.
3. Select finite software-only axes and ceilings. Confirm Cartesian expansion fits the case budget,
   host contention fits the worker ceiling, and sustained duration fits the elapsed-time ceiling.
4. Declare excluded warmups, repetitions, deterministic probe-off/probe-on interleaving, exact
   units, rational tolerance, and an order-effect ceiling before observation.
5. Validate the canonical plan against `schemas/tci/performance-plan.schema.json` and retain its
   digest as immutable campaign input under a separately authorized evidence process.

## Evaluating supplied observations

Calibration pairs must have identical target, build, executable, machine, configuration, resource,
workload, probe, seed, metric, repetition, and ordering identities. Missing samples, a zero baseline,
or excess order effect yields `inconclusive`. Material probe overhead is never mechanically
subtracted.

Only a negligible calibration and an explicit versioned mechanical requirement can produce a
contract pass or failure. In every other case report the observed envelope, transition, saturation,
degradation, recovery, or uncertainty. Keep raw observations and interpreted records immutable;
corrections produce new records and digests.

Every accepted execution campaign contributes both a campaign disposition and a cumulative
performance-and-reliability characterization. Record successful behavior, sample counts, observed
ranges and tails, state transitions, cleanup results, evidence hashes, and claim limitations even
when no defect is found. Probe-calibration labels describe instrumentation effects only; derive
cross-workload conclusions from the retained probe-off observations.

## Advisory and human gates

Advisory options are bounded policy alternatives. Each binds the immutable measurement digest and
states predicted effects, tradeoffs, and required validation. A model may draft or summarize an
option but cannot alter measurements, classify oracle truth, choose an option, accept a finding,
apply a patch, or authorize integration. A human reviewer owns those later decisions under their
separate task and safety boundaries.

## Verification

Run the two offline focused suites, then the full suite, Ruff, strict mypy, lock verification, and
diff hygiene. Confirm no network, process, provider, adapter, campaign, evidence-sink, patch, or
integration capability entered the module. Schema validation complements, but does not replace,
the Python semantic predicates for identity equality, axis products, paired arithmetic, and
requirement interpretation.
