# Adversarial Testing System

Adversarial Testing System (ATS) is an evidence-first framework for discovering, reproducing, reducing, and reporting software failures. It combines deterministic test execution and mechanical oracles with durable orchestration and bounded language-model assistance.

The first system under test is the Teleoperation Command Interpolator. Its public `v1.0.1` locator will be added when the reviewed release is published. The project provides a compact numerical, concurrent, and timing-sensitive reference domain for establishing the ATS architecture. A second, materially different system under test remains an explicit generality check before the framework is treated as reusable infrastructure.

## Current status

Version 1.0.0 is the reviewed public-release candidate. It retains the model-free foundation and adds typed advisory model contracts, durable LangGraph orchestration, bounded DSPy optimization, registered TCI scenario corpora, deterministic admission, pinned virtual-time and corrected real-thread TCI adapters, and constrained Windows production hosting. Earlier `0.1.0` through `0.3.0` labels identify development milestones, not the current release.

The initial production canary passed one candidate-profile request through
immutable admission, durable campaign orchestration, the isolated Windows host,
deterministic replay, and complete cleanup. Native characterization exposed an
inclusive minimum-message-interval contract discrepancy in TCI v1.0.0; the
corrected candidate and repaired corpus then passed 33 isolated launches across
11 scenarios. Later real-thread characterization and adaptive investigation
expanded the evidence base. The campaign found a separate
derivative-estimation/reconstruction-gain mechanism, developed and repeatedly
reviewed an experimental committed end-point projection (CEP), and rejected CEP
after it failed the preregistered effectiveness gates in a frozen 1,500-request
replay. CEP was not integrated or adopted.

The deterministic path remains usable without an API key, model, LangGraph,
DSPy, or network connection. Model assistance is typed, schema-validated,
budgeted, and non-authoritative. Base ATS makes no semantic-cache,
universal-coverage, ROS2, robot, hardware, publication-complete, or certification
claim. The separately versioned Cached ATS candidate owns the cache integration
and semantic-cache qualification study.

## Research and reproduction

- [Publication index](docs/PUBLICATION_INDEX.md) gives the recommended reading order across the TCI,
  ATS, campaign, performance, Cached ATS, and semantic-cache documents.
- [Master reader-facing case study](docs/whitepapers/EVIDENCE_FIRST_TELEOPERATION_CASE_STUDY.md)
  connects the complete body of work; its rendered edition is
  [available as PDF](output/pdf/evidence-first-teleoperation-case-study.pdf).
- [ATS and TCI whitepaper](docs/whitepapers/ATS_TCI_WHITEPAPER.md) explains the complete adaptive campaign, including contract discovery, corpus repair, real-thread characterization, numerical-boundary investigation, the reconstruction-gain mechanism, frozen differential replay, rejection of CEP, and future architectural directions.
- [TCI performance and reliability report](docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md)
  retains the advanced real-thread characterization and numerical-boundary regression; its rendered
  edition is [available as PDF](output/pdf/tci-performance-and-reliability.pdf).
- [Evidence-to-claim crosswalk](docs/EVIDENCE_TO_CLAIM_CROSSWALK.md) binds headline release claims to exact evidence identities and limitations.
- [Sanitized public export](docs/PUBLIC_EXPORT.md) defines and mechanically verifies the public source package without publishing private operational history.
- [Redistribution register](docs/REDISTRIBUTION_REGISTER.md) records the public disposition of source, evidence, generated reports, dependencies, and excluded transcripts.
- [Public release and reproduction plan](docs/PUBLIC_RELEASE_AND_REPRODUCTION.md) defines the clean-clone checks, evidence bundle, campaign reconstruction, and GitHub rollout gates.
- [TCI virtual-time evidence replay](studies/tci/virtual-time-r5/README.md) verifies and replays the retained 33-launch archive offline with one command.
- [TCI performance evidence](studies/tci/performance/README.md) publishes the compact immutable inputs selected for the performance and reliability report.
- [Rendered whitepaper](output/pdf/ats-tci-whitepaper.pdf) is the publication-oriented PDF generated from the maintained Markdown source.

LangGraph, DSPy, typed probabilistic decision models, semantic caching,
development-agent platforms, and dedicated inference hardware are bounded
components, separately versioned extensions, or deployment choices. Each must
demonstrate measurable value against a simpler baseline before it becomes part
of the ordinary workflow. None may determine a mechanical oracle result or
safety classification.

## Architectural principles

- Deterministic software owns execution results, numerical predicates, state transitions, and safety classifications.
- Language models may propose scenarios, criticize assumptions, cluster evidence, and draft explanations; they do not decide whether a property passed.
- Every campaign records its software versions, schemas, seeds, configuration, executable identity, and immutable evidence.
- Missing evidence is never interpreted as success.
- Findings must be reproducible and mechanically confirmed before they are presented as defects.
- Human attention is explicitly budgeted and reserved for decisions with material impact.
- Cache state and model availability must not change the meaning of a deterministic campaign.
- The framework remains an ordinary Git project; agent-development systems may contribute through reviewed branches but are not runtime dependencies.

## Repository layout

| Path | Purpose |
|---|---|
| `schemas/` | Versioned JSON Schemas for scenarios, campaigns, properties, and findings |
| `catalogs/` | Machine-readable property catalogs |
| `examples/` | Valid scenario and campaign examples |
| `src/adversarial_testing/` | ATS Core, bounded model assistance, orchestration, TCI adapters, evidence, schemas, and CLI |
| `tests/` | Unit, end-to-end, and independent regression coverage |
| `studies/tci/` | Sanitized retained TCI evidence and offline verification tools |
| `docs/design/` | Canonical design specification, diagrams, exports, and documentation tools |
| `docs/operations/` | Acceptance boundary, release evidence, and operating guidance |
| `docs/ATS_FIELD_GUIDE.md` | Short orientation to the implemented system and roadmap |

## Design documentation

- [Comprehensive ATS v1.0 design specification](docs/design/AdversarialTestingSystemDesign.md)
- [Comprehensive v1.0 PDF edition](docs/design/exports/AdversarialTestingSystemDesign.pdf)
- [Documentation build instructions](docs/design/README.md)
- [Documentation release scope](docs/DOCUMENTATION_RELEASE_SCOPE.md)
- [ATS field guide](docs/ATS_FIELD_GUIDE.md)
- [M1 acceptance boundary](docs/operations/MODEL_FREE_ACCEPTANCE.md)
- [Release evidence](docs/operations/M1_RELEASE_EVIDENCE.md)
- [M2 acceptance boundary](docs/operations/M2_ACCEPTANCE.md)
- [M3a acceptance boundary](docs/operations/M3A_ACCEPTANCE.md)
- [M3a release evidence](docs/operations/M3A_RELEASE_EVIDENCE.md)
- [Changelog](CHANGELOG.md)

## Model-free quickstart

Use [Operator Fixture Card A](docs/operator/FIXTURE_CARDS.md#a-model-free-m1-run-and-replay) as the sole canonical executable quickstart. It binds the Python 3.12 environment, fixture bytes, fixed run identity, external scratch location, exact evidence inventory, exit gates, replay comparison, and stop conditions. The shorter [fixture overview](examples/model-free/README.md) intentionally does not duplicate those commands.

Run the release checks with the executables from the same locked environment:

```powershell
.\.venv\Scripts\python.exe -m pytest tests -q -p no:cacheprovider
.\.venv\Scripts\ruff.exe check .
.\.venv\Scripts\mypy.exe --strict src/adversarial_testing
git diff --check
```

The schemas and deterministic contracts were established first. LangGraph and
DSPy now operate behind the typed advisory boundary, and TCI execution remains
controlled by deterministic admission, process isolation, mechanical validation,
and retained evidence. The final trace-compatible semantic-cache qualification
study compared no-cache, exact-cache, and gated-semantic-cache policies without
changing deterministic meaning. That work belongs to the separately versioned
Cached ATS candidate; base ATS remains cache-free.

## Assurance boundary

ATS is an experimental software quality-assurance system. It can expose defects, accumulate evidence, and support bounded formal analyses. It cannot prove that arbitrary software is universally correct, certify a physical robot, or replace system-specific hazard analysis and qualified engineering review.

## Contributing and security

See [CONTRIBUTING.md](CONTRIBUTING.md) for the incremental review process,
[SECURITY.md](SECURITY.md) for reporting security-sensitive findings, and the
[ATS v1.0 threat model](docs/security/threat-model.md) for trust boundaries,
misuse limits, and stop conditions.

## License

Licensed under the [GNU General Public License version 3](LICENSE). Alternative
commercial licensing is available; see
[`COMMERCIAL-LICENSE.md`](COMMERCIAL-LICENSE.md).
