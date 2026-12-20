# Evidence-First Improvement of a Real-Time Teleoperation System

**Author:** Mark Strachan  
**Technical synthesis:** December 2026

## Reader Summary

This document describes four system elements and their interactions: the
Teleoperation Command Interpolator (TCI), the Adversarial Testing System (ATS),
the cache-enabled ATS extension, and the ATS campaign over TCI.

TCI is the system under test. ATS is the testing system. Cached ATS adds semantic
caching to improve the cost efficiency of model-assisted work. The ATS
campaign over TCI is the test campaign itself.

## Components

### Teleoperation Command Interpolator

The Teleoperation Command Interpolator is designed for a human-controlled
teleoperation pipeline operating a six-axis robot arm. It accepts lower-rate
target commands and produces bounded interpolated trajectories for a higher-rate
controller. Its repository owns the runtime architecture, state machine,
numerical contracts, build, and regression suite.

### Adversarial Testing System

The Adversarial Testing System is a test platform for systems that expect
streaming messages as input. ATS uses agentic software and large language models
to examine the system under test, design testing strategies, execute tests,
analyze results, suggest corrections, improve the testing strategy, and repeat
the process in pursuit of continuing quality improvement. It operates
semi-autonomously, checking in with operators for guidance at major milestones
and supporting discussion of system design and testing strategy as a campaign
progresses.

ATS combines deterministic execution and mechanical oracles with durable
LangGraph orchestration and bounded DSPy and model assistance. Models may
propose, reduce, criticize, and explain testing strategies; deterministic
software and human review retain authority over execution and accepted findings.

### Cached ATS

Cached ATS adds a semantic cache around the model-assisted layer to reduce the
cost of campaign execution. It provides disabled, exact, and gated-semantic
policies around validated optional model invocations. It is distributed
separately so the vanilla ATS baseline remains cache-free for controlled
comparison.

### ATS Campaign Over TCI

The ATS campaign over TCI allowed ATS to conduct multiple iterations of test
design, execution, analysis, and follow-up over a working TCI instance.

The campaign applied versioned scenarios and reproducible evidence to contract
discovery, performance-envelope characterization, defect reduction, corrective
suggestion, and before-and-after validation. It also recorded the complete
lifecycle of a rejected intervention: hypothesis formation, independent design
critique, isolated implementation, identity-bound qualification, frozen replay,
and non-adoption when preregistered effectiveness gates failed.

## What ATS Discovered

ATS located pass/fail boundaries and characterized timing, delivery, recovery,
contention, and reliability behavior. It exposed errors in its own initial
corpus and assumptions and generated evidence-bounded correction options. The
campaign also identified a numerical boundary where floating-point
representation could erase a requested nonzero subnormal acceleration. The
corrected TCI rejects that lost boundary condition and retains focused
regressions.

The adaptive investigation then asked whether that exotic floating-point error
could be made consequential through ordinary message-driven operation. Bounded
searches did not establish a consequential post-Running pathway. Instead, the
search exposed a separate
estimator/reconstruction over-refusal mechanism: deterministic
derivative-estimation inconsistency could receive approximately `10^5`
reconstruction gain in the dominant boundary-velocity channel.

In plain terms, small endpoint-estimation inconsistencies over short intervals
could become very large reconstructed derivative values. The validator could
then detect an apparent acceleration or jerk limit violation and refuse the
candidate segment. The retained evidence shows an operational acceptance
problem.

ATS and its operator, another LLM agent running Nous Research Hermes, developed
a committed end-point projection (CEP) solution for the reconstruction gain
problem. CEP kept commanded positions fixed, preserved the committed starting
derivatives, and adjusted only the ending velocity and acceleration estimates.
The design was
revised through independent review, qualified under a separate build and
evidence identity, and evaluated in a frozen 1,500-request replay.

CEP was rejected. Test-family acceptance was 18/200 (9.0%) against a target of
at least 95%, while a second test track still refused 91/148 cases (61.5%)
against a target below 5%. CEP did not meet its preregistered effectiveness
targets and is not adopted. The replay found no attributable safety regression,
but the delivered-derivative audit could not be certified against its
preregistered criteria and the replay did not perform the required literal
continuity measurement. Safety qualification therefore remains incomplete.

These findings are surprising because they arise from interactions among
message timing, state, numerical representation, derivative estimation, and
trajectory validation rather than from a simple malformed input. ATS first
found an unusual floating-point boundary and investigated whether it could have
broader consequences. That search did not establish the feared escalation, but
it exposed a separate operational problem. ATS then proposed a modification,
subjected it to independent review and replay, and rejected it when the evidence
showed that it was inadequate.

The result motivates several alternative directions for future work, including
simpler interpolation, timestamp-aware Kalman derivative estimation, explicit
jerk-limited planning, constrained splines, and an ATS-guided learned
meta-interpolator. These are research proposals, not adopted TCI designs. The
concept is retained in
`docs/whitepapers/LEARNED_META_INTERPOLATOR_FUTURE_DIRECTION.md`.

## Cache Benefit

In the final pinned 792-trial diverse-probe study, labeled M4g in the retained
evidence, gated semantic caching avoided 120 of 264 live advisory-model calls
(45.45%) and 43,773 of 96,195 measured provider tokens (45.50%) relative to the
no-cache ATS. It preserved all 24 seeded-defect detections with zero
matched-control false findings, unsafe reuse, cross-scope reuse, or finding
disagreement.

For this measured workload, the reduction corresponds to approximately 1.83
times as much advisory-model work per equal token budget. It is a bounded token
efficiency result, not a universal runtime-speed or provider-price claim.

The result applies to advisory-model work. The cache did not execute
TCI, replace a mechanical oracle, alter evidence, classify safety, accept a
finding, or make a human decision. See the cached ATS architecture and
semantic-cache study for the complete measurement and claim boundary.

## Reproduction Map

- TCI architecture and build: TCI `docs/design/` and repository `README.md`.
- ATS architecture: `docs/design/AdversarialTestingSystemDesign.md`.
- ATS-over-TCI campaign: `docs/whitepapers/ATS_TCI_WHITEPAPER.md`.
- TCI performance characterization:
  `docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md`.
- Public release procedure: `docs/PUBLIC_RELEASE_AND_REPRODUCTION.md`.
- Cached ATS architecture: cached ATS `docs/design/CachedATSArchitecture.md`.
- Cache study: cached ATS `studies/semantic-cache/`.

## Authorship and Synthetic Augmentation Disclosure

Mark Strachan is the author and project owner. Language models and synthetic
agents were used to assist source review, scenario ideation, implementation,
test execution, analysis, and drafting. Their outputs were treated as untrusted
proposals and accepted only through source control review, deterministic tools,
mechanical oracles, retained evidence, and human decisions. Provider and model
identities are recorded where they are material to a measured study. Language
models and synthetic agents did not own target execution, mechanical verdicts,
evidence identity, safety classification, finding acceptance, or publication
decisions. Published claims are tied to named source revisions, scenarios,
oracles, and retained results. The ATS-over-TCI campaign paper and TCI
performance and reliability report provide the detailed findings.

## Limits

This work is experimental software-quality research. It does not certify a
physical robot, prove universal correctness, or replace system-specific hazard
analysis and qualified engineering review.

The frozen replay was functional differential evidence, not hardware or hard
real-time qualification. Its delivered-derivative audit and literal continuity
measurement remain incomplete, so the rejected correction is not described as
fully safety-qualified.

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
