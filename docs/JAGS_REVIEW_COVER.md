# Teleoperation Command Interpolator, Adversarial Testing System, and Semantic Cache Study

## Review Summary for Jags Ramnarayan

**Upstream cache:** [GatedSemanticCache](https://github.com/mariadb-JagsR/gated-semantic-cache)

This package documents a complete software-quality research program: a real-time
teleoperation command interpolator, an evidence-first intelligent testing system,
the adaptive campaign that used that system to characterize and refine the
interpolator, and a three-arm study of exact and gated semantic caching.

The master document is
[*Evidence-First Improvement of a Real-Time Teleoperation System*](whitepapers/EVIDENCE_FIRST_TELEOPERATION_CASE_STUDY.md).

## Benefit Added by the Cache

The final paid-provider study executed 792 measured trials across eight ATS
campaign families. Relative to no cache, gated semantic caching reduced live
advisory-model calls by **45.45%** and measured provider tokens by **45.50%**.
It preserved all 24/24 seeded-defect detections and produced zero matched-control
false findings, unsafe reuse, cross-scope reuse, or finding disagreement.

The result is valuable because the savings were measured on a varied analytical
workload while deterministic execution, mechanical oracles, evidence, safety
classification, finding acceptance, and human decisions remained outside the
cache boundary. For this workload, the measured token reduction corresponds to
approximately **1.83 times as much model-assisted analytical work per equal token
budget**. This is a bounded efficiency result rather than a universal
runtime-speed or provider-price claim.

Read more:

- [Cache result in the master synthesis](whitepapers/EVIDENCE_FIRST_TELEOPERATION_CASE_STUDY.md#cache-benefit)
- Cached ATS repository: `docs/whitepapers/ATS_SEMANTIC_CACHE_WHITEPAPER.md`
- Cached ATS repository: `studies/semantic-cache/results/M4G_TRACE_COMPATIBLE_RESULT_2026-12-15.md`
- Cached ATS repository: `studies/semantic-cache/README.md`

## What ATS Discovered

ATS first exposed errors in its own corpus and assumptions. It repaired those
experimental defects without rewriting the earlier evidence, then reduced a real
TCI contract/implementation disagreement to a one-nanosecond message-ingress
boundary. The corrected candidate passed the frozen 33-launch virtual-time
campaign. Later real-thread studies characterized message rates through 500
messages/s, delivery jitter, sender-time ordering, sustained ingress, recovery,
controller timing, and cleanup on the pinned Windows host.

Source-informed analysis then found a subnormal floating-point boundary where
quintic coefficient construction could erase a requested nonzero acceleration.
The represented loss was extraordinarily small, and bounded searches did not
establish consequential post-Running behavior. The corrected implementation
rejects the lost boundary and retains focused native regression coverage.

The effort to test whether that edge could become consequential exposed a
separate and more operationally relevant mechanism. Small deterministic
inconsistencies in estimated boundary derivatives could receive approximately
`10^5` reconstruction gain in the dominant boundary-velocity channel, causing
otherwise modest command streams to be refused by trajectory validation.

ATS and its operator, another LLM agent running Nous Research Hermes, developed
committed end-point projection (CEP) as a candidate correction. The proposal
underwent five design revisions, independent review, isolated implementation,
activation repair, timing characterization, hardened build checks, and a frozen
1,500-request differential replay. CEP then failed both decisive effectiveness
gates: it accepted 18/200 target cases (9.0%) against a target of at least 95%,
while a second track still refused 91/148 cases (61.5%) against a target below
5%. It was rejected and not adopted.

That negative result is an important part of the work. The campaign did not
promote an elegant correction merely because it was plausible or move its
thresholds after seeing the replay. The evidence instead suggests that the
reconstruction-gain and over-refusal mechanism is rooted in the present TCI
architecture. Future research can compare simpler interpolation, timestamp-aware
Kalman derivative estimation, explicit jerk-limited planning, constrained
splines, and an ATS-guided learned selector or meta-interpolator.

Read more:

- [Complete adaptive ATS-over-TCI campaign](whitepapers/ATS_TCI_WHITEPAPER.md)
- [TCI performance and reliability characterization](whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md)
- [Future architectural research direction](whitepapers/LEARNED_META_INTERPOLATOR_FUTURE_DIRECTION.md)

## Components

The package contains three software products prepared for publication and their
supporting evidence:

1. **Teleoperation Command Interpolator:** the numerical, stateful, real-time
   system under study.
2. **Adversarial Testing System:** deterministic execution and mechanical
   oracles with durable LangGraph orchestration, bounded DSPy/model assistance,
   adaptive investigation, replay, and retained evidence.
3. **Cached ATS:** a separately versioned distribution adding disabled, exact,
   and gated-semantic reuse around validated model-assisted work.

Read more:

- [Component overview in the master synthesis](whitepapers/EVIDENCE_FIRST_TELEOPERATION_CASE_STUDY.md#components)
- [ATS architecture](design/AdversarialTestingSystemDesign.md)
- [Publication set and recommended reading order](PUBLICATION_INDEX.md)

## Authorship and Synthetic Augmentation Disclosure

Mark Strachan is the author and project owner. Language models and synthetic
agents assisted with source review, scenario ideation, implementation, test
execution, analysis, and drafting. Their outputs were treated as proposals and
accepted only through source-control review, deterministic validation,
mechanical oracles, retained evidence, independent review where required, and
human decisions. Synthetic agents did not own executable admission, mechanical
verdicts, finding acceptance, or publication decisions.

This publication candidate is being shared before publication for factual and
technical review. It claims no robot or hardware validation, universal defect
coverage, hard-real-time guarantee, or safety certification. Questions and
corrections are welcome through <https://www.mark-strachan.com>.
