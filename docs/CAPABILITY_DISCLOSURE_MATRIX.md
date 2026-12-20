# Capability Disclosure Matrix

## Decision purpose

This matrix identifies which ATS capabilities can support a bounded public
release and which capabilities remain private after dual-use review. It records
the owner decision and is not by itself publication authorization.

## Key finding

The dangerous capability is not distributed uniformly through ATS. The
repository already separates a deterministic kernel, typed admission records,
non-authoritative model proposals, target-specific execution, and DSPy
optimization.

The semantic-cache study is still more separate. Its independent authority
regression requires the study kernel to avoid ATS, TCI, GatedSemanticCache,
DSPy, LangGraph, model SDKs, network sockets, subprocesses, target execution,
oracles, findings, and evidence-store authority. Runtime provider and cache
capabilities are injected outside that kernel.

This supports publication of the cache study and the reviewed ATS product while
keeping generalized Workbench dispatch and private operational state outside
the release.

## Reviewed classification

| Capability | Current implementation area | Proposed disclosure | Reason |
| --- | --- | --- | --- |
| Campaign state, budgets, event ordering, and result semantics | `adversarial_testing/campaign/` | Public source | Pure deterministic kernel. Tests prohibit model, cache, network, subprocess, filesystem, clock, and target dependencies. |
| Canonical records and closed-schema validation | `adversarial_testing/schema/` | Public source | Integrity and interoperability mechanism; no experiment-generation authority. |
| Evidence retention and deterministic replay | `adversarial_testing/evidence/` | Public source | Supports scientific reproducibility and detects missing, altered, or conflicting evidence. |
| Fake target and mechanical oracle | `adversarial_testing/adapters/fake_target.py`, `mechanical_oracle.py`, and `protocols.py` | Public source | In-process fixtures with explicit inputs and no external authority. |
| Fixed TCI corpus, mechanical evaluation, comparison, and performance analysis | `adversarial_testing/tci/corpus.py`, `evaluation.py`, `oracles.py`, `comparison.py`, and `performance.py` | Public source | Reproduces the bounded case study without generalized target discovery. |
| TCI admission gateway | `adversarial_testing/tci/planning.py` | Public source after focused review | Converts an untrusted selection into one retained, registered scenario/property identity. It cannot invent an executable operation. |
| Fixed TCI execution adapters | `adversarial_testing/adapters/tci/` and `tci/performance_execution.py` | Public only for the pinned local TCI target | Target-specific and useful for reproduction, but should remain bound to exact executable, profile, schema, budget, and no-shell policies. |
| Admitted-campaign bridge | `adversarial_testing/orchestration/tci_nodes.py` | Public after focused review | Reaches an injected campaign capability only through an immutable retained admission record. |
| Cache contracts, provenance, and Jags adapter | Cached ATS `model/cache_provider.py`, `model/jags_cache.py`, and `jags_provenance.py` | Public source | The qualified Cached ATS candidate uses a structural provider protocol and retains no target authority. |
| Semantic-cache study kernel and analysis | Cached ATS `studies/semantic-cache/` canonical, contracts, corpus, exact-cache, gated-adapter, metrics, analysis, and publication modules | Public source within Cached ATS | Designed as an authority-free measurement package with synthetic/fixed targets. The standalone research checkout remains internal. |
| Semantic-cache study runtime adapters | Study provider, embedding, host, and execution adapters | Public after completed credential, path, and network-boundary scrub | Exercise provider/cache calls only and remain unable to operate ATS, TCI, findings, or target execution. |
| Model contracts and provider transport | `adversarial_testing/model/contracts.py` and `local_provider.py` | Public source | Model output is typed advisory data and tool calls are rejected. Provider transport has network authority but no target authority. |
| Scenario-design and critique programs | `adversarial_testing/model/programs.py` and `selection_program.py` | Public source after final release review | These contain non-authoritative hypothesis and candidate-selection behavior; deterministic admission and human authorization remain separate. |
| DSPy objectives, programs, and compiler | `adversarial_testing/optimization/` | Public source after final release review | Optimization scores advisory behavior against bounded examples and cannot authorize target execution or findings. |
| Model-facing LangGraph workflow | `adversarial_testing/orchestration/graph.py`, `model_nodes.py`, and `state.py` | Public source after final release review | The graph assembles advisory proposal and review state; retained admission and human authority remain external gates. |
| Workbench dispatch, generalized source review, and adaptive campaign operations | Operational state outside the release package | Controlled | These compose models, source access, retained findings, and execution resources. They are unnecessary for fixed TCI or cache-study reproduction. |

## Implemented cache boundary

The public cache path should depend on neutral types rather than concrete model
programs:

```text
reviewed request -> advisory-provider protocol -> cache wrapper -> reviewed result
```

The structural protocol describes a request and response but exposes no source
inspection, experiment construction, shell commands, target adapters, finding
acceptance, or execution authority. Cached ATS can publish its cache and
provenance implementation while preserving the same authority boundary as
vanilla ATS.

## Mechanical publication checks

A bounded public package should fail CI when it:

- connects model or cache output directly to unregistered execution authority;
- introduces shell, unrestricted subprocess, or arbitrary target operations;
- permits model or cache output to claim authority;
- accepts a scenario or property outside a signed or hash-bound registry;
- executes without a retained admission identity;
- includes private prompts, credentials, host paths, or operational transcripts;
- changes the allowed target, operation vocabulary, or budget without review.

## Owner decision

The owner selected **B-R, reviewed full ATS technical release**, on 2026-12-15.
Publish the bounded scenario-design programs, DSPy optimization, and
non-authoritative LangGraph implementation after the remaining review gates
pass. Keep Agent Workbench, generalized operational dispatch infrastructure,
private campaign state, credentials, and raw transcripts outside the release.

See the [publication boundary decision](PUBLICATION_BOUNDARY_DECISION.md) for
the controlling interpretation. This decision does not authorize publication
of any particular commit or artifact.
