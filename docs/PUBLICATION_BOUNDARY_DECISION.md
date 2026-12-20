# Publication Boundary Decision

## Decision

**Recorded:** 2026-12-15, America/Los_Angeles
**Disposition:** B-R, reviewed full ATS technical release

Subject to the remaining technical, privacy, licensing, evidence, editorial,
and independent-security review gates, the intended publication set includes:

- the Teleoperation Command Interpolator;
- vanilla ATS, including its bounded model programs, DSPy optimization, and
  non-authoritative LangGraph orchestration;
- Cached ATS, its verified GatedSemanticCache integration, and the sanitized
  semantic-cache study package it owns;
- fixed target adapters, schemas, tests, evidence contracts, and reproduction
  tooling required to verify the published studies.

Agent Workbench is outside the publication set. The following remain private:

- Workbench worker routing, executor selection, and multi-agent coordination;
- cloud and local executor configuration;
- operational queues, dispatch state, and machine-specific campaign scripts;
- generalized source-review and task-delegation infrastructure;
- credentials, private repository bindings, host access configuration, raw
  agent transcripts, and private campaign-control prompts.

## Basis

The reviewed ATS implementation does not connect adaptive reasoning directly
to generalized target execution. Model output is untrusted advisory data;
tool calls and authority claims are rejected; the deterministic campaign
kernel has no model, cache, network, subprocess, clock, filesystem, or target
dependency; and TCI execution requires a retained admission identity for a
registered target-specific case.

Generalized offensive operation would require substantial additional design
and engineering outside the reviewed ATS release, including new target
descriptions, adapters, oracles, execution authority, objectives, and
operational infrastructure.

## Jags/GatedSemanticCache treatment

GatedSemanticCache is presented as a pinned cache dependency and the subject
of a reproducible cache-performance and reuse study. Neither Jags nor its
software is described as part of an offensive platform. Cached ATS must retain
the verified upstream identity, MIT attribution, artifact hashes, dependency
closure, and provenance checks in the release-control manifest.

The cache publication may discuss its measured effect on provider calls,
tokens, cost, latency, and acceptable reuse only to the extent supported by
the frozen study evidence. It must not imply that the cache grants execution
authority or creates generalized target capability.

## Interpretation

"Full technical release" means the complete reviewed product source and the
sanitized study source, evidence, and reproduction package within Cached ATS.
It does not include private operational state, credentials, unrelated
Workbench infrastructure, raw conversations, or third-party material without
redistribution approval. These exclusions are release hygiene and an explicit
product boundary, not an assertion that the reviewed ATS source is an
offensive weapon.

This decision does not authorize publication. Final owner authorization is
still required for the exact release commits, artifacts, licenses, evidence
bundle, repository histories, and release notes.
