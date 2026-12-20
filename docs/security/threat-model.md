# ATS v1.0 Threat Model

## Scope

This threat model covers the reviewed ATS v1.0 repository: deterministic
campaign and evidence kernels, typed advisory model programs, bounded DSPy
evaluation, non-authoritative LangGraph orchestration, and the registered local
TCI integration. Agent Workbench, generalized dispatch, private campaign state,
credentials, and machine-specific operations are outside the product boundary.

ATS is a software quality-assurance system. It is not a general execution
sandbox, network scanner, penetration-testing service, robot controller, or
hardware safety system.

## Protected properties

- deterministic campaign meaning and resource budgets;
- closed target, scenario, property, schema, and executable identities;
- evidence completeness, ordering, integrity, and replayability;
- separation between advisory model output and mechanical oracle truth;
- human authority over material findings, patches, and publication;
- credential, host, repository, and security-scope confidentiality;
- cleanup of owned processes, sandboxes, and isolation profiles.

## Trust boundaries

- Campaigns, scenarios, fixtures, model output, cache candidates, adapter
  output, and retained artifacts are untrusted input.
- The ATS kernel, target adapter, and mechanical oracle are trusted only for a
  pinned reviewed revision and remain subject to independent tests.
- Provider transport may reach only its explicitly configured model endpoint;
  it has no target or finding authority.
- TCI execution requires a retained admission for a registered target-specific
  case and the documented constrained local host policy.
- Generated code and patch suggestions remain untrusted until ordinary review,
  regression testing, and explicit human acceptance.

## Principal threats and controls

| Threat | Required control |
| --- | --- |
| Schema confusion or unknown fields | Closed versioned schemas and rejection before admission or execution |
| Unregistered target or scenario substitution | Hash-bound registries, immutable admission records, and exact identity comparison |
| Path traversal or symlink escape | Normalized relative paths, root containment, and no symlink following |
| Shell or arbitrary subprocess expansion | Target-specific adapters, no-shell process creation, fixed executable identity, and closed operation vocabulary |
| Resource exhaustion | Case, step, time, artifact-byte, model-call, token, cost, and concurrency ceilings |
| Missing evidence reported as success | Explicit insufficient-evidence and oracle-error outcomes |
| Evidence replacement or tampering | Canonical records, SHA-256 manifests, no overwrite, and replay verification |
| Secret or host-data leakage | Redaction, sanitized public exports, no credentials or absolute private paths in public evidence |
| Model influence over verdicts | Typed advisory output; mechanical oracles own pass/fail and humans own finding and patch acceptance |
| Cache-induced evidence or authority drift | Identity- and scope-bound lookup, post-retrieval validation, fail-closed vetoes, and no caching of execution or decisions |
| Ambiguous provider outcome causing duplicate work | Durable intent, explicit reconciliation, bounded retry policy, and no silent fallback |
| Cleanup failure | Owned-process termination, isolation-profile and sandbox checks, and retained cleanup receipts |

## Dual-use and misuse limits

The public repository includes bounded hypothesis generation, critique,
counterexample reduction, and patch suggestion because these are useful QA
capabilities. None grants generalized target discovery, arbitrary command
execution, network access, or finding acceptance. Adding a new target requires
new reviewed schemas, adapters, oracles, identities, budgets, and operator
authorization.

Do not use ATS to test systems without authorization, to bypass access controls,
or to connect untrusted model output to unrestricted execution. Do not treat a
software-only result as proof of physical safety or as permission to operate a
robot or other consequential device.

## Stop conditions

Stop execution and preserve evidence on identity drift, validation or
verification failure, unexpected paths or operations, missing or conflicting
evidence, budget exhaustion, cleanup uncertainty, dependency mismatch,
ambiguous provider state, or any need to broaden the registered target or
operation boundary. Resume only through a reviewed revision or explicit
operator decision consistent with the authority model.
