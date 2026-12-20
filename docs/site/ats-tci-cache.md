# Evidence-First Testing of a Real-Time Teleoperation System

**Proposed canonical page:** `https://www.mark-strachan.com/research/ats-tci/`

This project connects three independently versioned systems: a real-time Teleoperation Command
Interpolator (TCI), an Adversarial Testing System (ATS), and an optional semantic-cache extension.
Together they show how deterministic evidence, bounded machine intelligence, and human engineering
decisions can expose subtle software behavior, correct the test apparatus itself, and measure the
value of an optimization without transferring authority to a model.

## Results at a glance

- **45.50% fewer measured provider tokens.** In a pinned 792-trial study, gated semantic caching
  reduced advisory-model calls from 264 to 144 and measured provider tokens from 96,195 to 52,422.
- **Defect sensitivity preserved.** All three study arms retained all 24 seeded-defect detections.
  The gated arm produced zero matched-control false findings, unsafe reuse, cross-scope reuse, or
  finding disagreement in the frozen workload.
- **A one-nanosecond contract discrepancy.** ATS reduced an inclusive minimum-message-interval
  disagreement to below, equal, and one-nanosecond-above boundary cases, enabling a versioned TCI
  correction and focused regression tests.
- **A floating-point boundary defect.** Source-informed analysis found that polynomial
  representation could erase a requested nonzero subnormal acceleration. The corrected TCI rejects
  the lost boundary and retains native regression coverage.
- **An observed operating profile.** Corrected-build studies characterized admitted traffic through
  500 messages/s, Hold and recovery transitions, jitter, adjacent message swaps, short sustained
  ingress, controller lateness, skipped periods, and cleanup behavior on the tested Windows host.
- **An adaptive investigation that rejected its own correction.** Program D retained an unresolved
  hypothesis, exposed a separate estimator/reconstruction over-refusal mechanism, revised CEP under
  independent review, and then rejected CEP after it failed the decisive gates in a frozen
  1,500-request replay.

These are bounded software results. They are not claims of robot or hardware validation,
certification, universal defect coverage, or a hard-real-time guarantee.

## Start here

The short **Evidence-First Improvement of a Real-Time Teleoperation System** synthesis introduces
the complete project and points into the detailed evidence. The publication index then provides the
recommended reading order across the campaign, architecture, performance, and cache-study papers.

Publication links to bind after immutable locations exist:

- Master synthesis PDF
- Publication index PDF
- ATS-over-TCI campaign PDF
- TCI performance and reliability PDF
- TCI design PDF
- ATS design PDF
- Semantic-cache study PDF
- Cached ATS architecture PDF

The machine-readable placeholders and binding rules are retained in
`docs/PDF_LINK_BINDING_MANIFEST.json`. Release Engineering must replace them only with immutable
HTTPS release URLs and regenerate the four reader-facing PDFs before publication.

## The three repositories

### Teleoperation Command Interpolator

TCI accepts lower-rate teleoperation messages and produces bounded interpolated trajectories for a
higher-rate controller. Its repository owns the runtime architecture, state machine, quintic
trajectory construction, numerical contracts, build, and native regression suite.

### Adversarial Testing System

ATS combines deterministic target execution and mechanical oracles with durable LangGraph
orchestration and bounded DSPy/model assistance. Models may propose, reduce, criticize, and explain;
deterministic software and human review retain authority over evidence, verdicts, corrections, and
publication.

### Cached ATS

Cached ATS adds disabled, exact, and gated-semantic reuse around validated optional model
invocations. Caching is disabled by default. It cannot execute TCI, alter telemetry, replace a
mechanical oracle, classify safety, accept a finding, or make a human decision.

Publication links to bind after repository release:

- TCI repository and `v1.0.1` release
- ATS repository and `v1.0.0` release
- Cached ATS repository and `v1.0.0` release

## Why the cache result matters

The first diverse workload produced exact-cache savings but no semantic hits. Investigation showed
that semantically reusable candidates had been scoped more narrowly than the advisory task and that
source and target traces were not mutually compatible. M4g corrected those integration defects
without weakening admission criteria or changing the authority boundary.

The resulting positive study is therefore not a tuned demonstration that omits the failed result.
It is a versioned scientific sequence: failed semantic configuration, diagnosed integration cause,
corrected configuration, preregistered three-arm rerun, and retained evidence. Exact caching reduced
calls by 18.18%; gated semantic reuse reduced them by 45.45%, adding a further 27.27 percentage
points of call reduction while preserving the measured testing outcome.

## Why the ATS findings matter

The campaign did not simply ask a model to find bugs. ATS bound every candidate to a named target,
scenario, property, oracle, and evidence identity. It rejected invalid experiments, repaired its own
initial corpus, reduced discrepancies, separated observations from contractual failures, and retained
negative or inconclusive results.

That discipline made two very different corrections possible: a semantic boundary disagreement in
message admission and a numerical representation boundary in quintic construction. It also turned
successful runs into useful engineering evidence by characterizing timing, state transitions,
delivery behavior, and recovery rather than treating “no defect found” as an empty result.

Program D shows the same discipline operating adaptively. Bounded searches did not establish
consequential post-Running behavior from the tiny represented subnormal loss, and TASK-072 remains
unresolved. The investigation changed its question, identified a separate deterministic
estimator/reconstruction inconsistency, designed and repeatedly reviewed CEP, and rejected that
correction when its frozen replay failed the preregistered effectiveness targets. The negative
result is part of the publication record rather than being tuned away.

## Reproduction and evidence

Each repository retains its own source identities, evidence manifests, digests, reproduction
instructions, limitations, and authorship disclosure. The public packages exclude credentials,
private host routing, internal operational transcripts, and local machine paths. Optional model and
cache layers can be removed without changing deterministic ATS execution.

## Author and contact

Mark Strachan is the author and project owner. Language models and synthetic agents assisted with source
review, scenario ideation, implementation, test execution, analysis, and drafting. Their output was
treated as untrusted until reviewed against source control, deterministic validation, mechanical
oracles, retained evidence, and human decisions.

For professional or commercial interest, contact Mark through
[mark-strachan.com](https://www.mark-strachan.com). Contact information is intentionally maintained on
the site rather than duplicated in machine-readable project files.
