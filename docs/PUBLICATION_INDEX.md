# Teleoperation Command Interpolator, Adversarial Testing System, and Semantic Cache Publication Set

**Author:** Mark Strachan \
**Publication candidate:** December 2026

This index contains the document set describing the Teleoperation Command Interpolator (TCI),
Adversarial Testing System (ATS), ATS-over-TCI campaign, TCI performance characterization, and
Cached ATS semantic-cache study.

## Recommended Reading Order

1. **Evidence-First Improvement of a Real-Time Teleoperation System** \
   The short synthesis and map through the complete body of work. \
   ATS Source: `docs/whitepapers/EVIDENCE_FIRST_TELEOPERATION_CASE_STUDY.md` \
   Rendered PDF: `output/pdf/evidence-first-teleoperation-case-study.pdf`.
2. **Evidence-First Adversarial Testing of a Teleoperation Command Interpolator** \
   The complete adaptive ATS campaign over TCI, from contract discovery and corpus repair through
   frozen test replay, rejection of tested modifications, and suggestions for refactoring. \
   ATS Source: `docs/whitepapers/ATS_TCI_WHITEPAPER.md` \
   Rendered PDF: `output/pdf/ats-tci-whitepaper.pdf`.
3. **TCI Performance and Reliability Characterization** \
   Measured rates, timing, recovery, delivery behavior, cleanup, and numerical regressions. \
   ATS Source: `docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md` \
   Rendered PDF: `output/pdf/tci-performance-and-reliability.pdf`.
4. **Teleoperation Command Interpolator Design** \
   Runtime architecture, quintic construction, state, telemetry, verification, and limitations. \
   TCI Source: `docs/design/TeleoperationCommandInterpolatorDesign.md` \
   Rendered PDF: `docs/design/exports/TeleoperationCommandInterpolatorDesign.pdf`.
5. **Adversarial Testing System Design** \
   ATS architecture, authority boundaries, orchestration, evidence, and scenario programs. \
   ATS Source: `docs/design/AdversarialTestingSystemDesign.md` \
   Rendered PDF: `docs/design/exports/AdversarialTestingSystemDesign.pdf`.
6. **Evidence-Bounded Semantic Caching for an Adversarial Testing System** \
   The no-cache, exact, and gated-semantic studies, including the successful final-phase result. \
   Cached ATS Source: `docs/whitepapers/ATS_SEMANTIC_CACHE_WHITEPAPER.md` \
   Rendered PDF: `output/pdf/ats-semantic-cache-whitepaper.pdf`.
7. **Cached ATS Architecture** \
   Identity, admission, backends, fallback, evidence, and versioning for optional caching. \
   Cached ATS Source: `docs/design/CachedATSArchitecture.md` \
   Rendered PDF: `docs/design/exports/CachedATSArchitecture.pdf`.

## Headline Results

### ATS and TCI

- ATS reduced an inclusive-minimum contract discrepancy to a one-nanosecond boundary, supported a
  versioned correction, repaired its corpus, and requalified the corrected candidate.
- Source-informed analysis found a subnormal floating-point boundary where polynomial representation
  erased a requested nonzero acceleration. Corrected TCI rejects that boundary and retains focused
  native regressions.
- Corrected-build real-thread studies characterized rates through 500 messages/s, Hold and recovery,
  jitter, stale rejection, sustained ingress, controller lateness, skipped periods, and cleanup.
- The final investigation adapted to evidence, found a mechanism that rejected otherwise usable
  commands, and tested a correction that preserved commanded positions while adjusting ending
  velocity and acceleration. A frozen 1,500-request replay showed that the correction missed its
  targets, so it was rejected.

### Semantic Cache

- In the successful final 792-trial comparison, gated semantic caching avoided 120 of 264 model
  calls (45.45%) and 43,773 of 96,195 provider tokens (45.50%) relative to no cache.
- It retained all 24 seeded-defect detections with zero matched-control false findings, unsafe reuse,
  cross-scope reuse, or finding disagreement in the frozen workload.

## Evidence and Claim Discipline

The publications separate observed software behavior from contractual guarantees, source-and-test
evidence from before/after execution, and advisory-model efficiency from deterministic target
execution. They claim no robot or hardware validation, universal defect coverage, certification, or
a hard-real-time guarantee.

Evidence bindings and limitations are retained in `docs/EVIDENCE_TO_CLAIM_CROSSWALK.md` and the
repository-specific reproduction guides.

Mark Strachan is the author and project owner. Synthetic augmentation was reviewed against source
control, deterministic validation, mechanical oracles, retained evidence, and human decisions.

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
