# TCI Real-Thread Bridge Operations Boundary

## Purpose

The TASK-024 surface is a contract, two schemas, closed Python records, and native bridge source. It
does not compile or execute TCI, launch a process, inspect machine state, open a network socket, use
an adapter, write retained evidence, contact a provider or model, run a campaign, or authorize
integration. Supplying a validated request is not authorization to run it.

## Building the bridge (a later acceptance activity)

Host compilation is performed later, by a separately authorized task, on the reviewed Windows host.
The reviewed source is the local corrected candidate checkout at commit
`f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`; the published `1.0.0` pin declares no real-thread
harness and cannot be selected.

```powershell
cmake -S native/tci_real_time_bridge -B build/tci_real_time_bridge `
  -DTARGET_PROFILE=tci-real-thread-v1.0.1-candidate `
  -DTCI_SOURCE_DIR=<absolute pinned checkout> `
  -DTCI_SOURCE_COMMIT=f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1 `
  -DCMAKE_BUILD_TYPE=Release
cmake --build build/tci_real_time_bridge --config Release
```

`TARGET_PROFILE` has no default and `TCI_SOURCE_COMMIT` must equal the reviewed commit, so an
ambient source directory cannot weaken the pin. The bridge links only the pinned static
`teleoperation_command_interpolator` target against one static runtime.

## Preparing a request

1. Pin the reviewed TCI source commit, build, executable, workload, probe, and seed identities. The
   profile digest and every identity constant come from the compiled-in profile, never from caller
   text.
2. Supply finite budgets: run duration, controller period, logger poll period, startup delay,
   maximum controller ticks, warmup iterations, repetition index and count, and a message budget at
   least as large as the command schedule.
3. Declare the wait strategy, the optional logical-processor affinity (`null` for none), the closed
   `ns_rad_v1` unit system, and a non-decreasing command schedule in absolute nanoseconds.
4. Keep the interpolator configuration ordered: both margins positive, each derived ceiling at most
   `2,000,000,000,000` ns, and all six joint limits ordered per degree of freedom.
5. Validate the canonical request with `validate_request_bytes`. A rejected request never reaches
   executable lookup, and nothing about it may be retried or resent to another target.

## Running and wrapping

`adversarial_testing.adapters.tci.real_time_process` is the production host adapter. It does not
compile TCI, and supplying it a validated request is still not authorization to run that request: the
caller that owns the Windows host supplies the executable path and the host operations, and the
adapter inherits the machine's state from neither.

The adapter accepts exactly three things: one validated `RealTimeRequest`, one explicit absolute
executable path whose bytes the injected host proves match the request's `executable_digest`, and one
injected `WindowsOperations` implementation. It launches through the same
`WindowsIsolationBoundary` the integrated adapter already uses, so the policy is the one that is
already production-integrated and is never forked or weakened here: no shell, no inherited
environment or credentials, no network at all, an empty sandbox working directory, a zero-capability
AppContainer with no loopback exemption, a kill-on-close Job Object with an active-process limit of
one and breakaway denied, the child assigned to that Job Object before it is resumed, bounded
stdin/stdout/stderr, a request-supplied timeout, and `ats-host-secrets-v1` stderr scrubbing. It writes
exactly one canonical request to stdin and reads at most the bounded child document from stdout.

1. Close the process disposition first: exited, request rejected, launch failed, timed out,
   cancelled, output limit exceeded, or adapter failure.
2. On a normal zero exit with parseable stdout, apply `child_document_semantic_errors`, then wrap the
   child into the result envelope with the closed identity built from the request.
3. On any other disposition, keep the identity status and evidence completeness honest and record
   only bounded diagnostic codes. Never synthesize a run, never promote malformed native output, and
   never retry. There is no second attempt, no alternate executable, no ambient path lookup, and no
   fallback target: one call resolves to exactly one closed disposition.
4. Validate the envelope with `validate_result` before any consumer reads it.
5. Perform process, Job Object, AppContainer profile, and empty-sandbox cleanup on every path that
   acquired anything, including every failure path. A cleanup the host cannot complete stays visible
   as `cleanup_failure` and degrades the run to `adapter_failure` even after a zero child exit,
   because a surviving profile, handle, or sandbox is a fact about the host.

Diagnostics are drawn only from a closed vocabulary of fixed codes. No host error text, path,
credential, or stream byte is ever placed in a diagnostic, an outcome, or an envelope.

## Interpretation limits

Scheduler and controller measurements are preserved exactly as the pinned harness reported them. The
adapter normalizes nothing: it does not rank, average, compare, or threshold a measurement, and it
does not decide whether evidence is sufficient. No member of this contract is a performance verdict,
an oracle classification, a defect, or a hard
real-time claim. Probe calibration, envelope interpretation, and live campaign execution are later
acceptance activities with their own boundaries. A model may draft or summarize an already supplied
observation but cannot alter measurements, classify truth, accept a finding, apply a patch, or
authorize integration.

## Verification

Run the two focused suites, then the full suite, Ruff, strict mypy, lock verification, and diff
hygiene. Confirm no process, network, file-write, provider, campaign, evidence-sink, patch, or
integration capability entered the module, and that the bridge references no TCI declaration other
than `RealTimeHarness` and its pinned supporting types. Adapter tests use injected deterministic host
doubles only: implementation verification launches no process, opens no socket, writes no file, and
compiles nothing. Schema validation complements, but does not
replace, the Python semantic predicates for identity equality, budget reconciliation, evidence
completeness, and terminal reconciliation.
