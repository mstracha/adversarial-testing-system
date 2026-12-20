# ATS Fresh-Context Teach-Back

**Release gate status.** Passed for the local release candidates. A fresh
synthetic-agent author using GPT-6.2 produced a standalone guide, and a separate
fresh synthetic-agent operator used that guide to complete Card A, Card B, and
the retained final trace-compatible semantic-cache reanalysis (internal study
identifier `M4g`) against
Base ATS `b42565ad29da2ad12ba34e9f88a8161b0657574e` and Cached ATS
`12fc304568fdf91c0a99fd3acc45050b276c7c2f`. Public-locator discovery and
second-machine CI remain publication gates; they were not represented by this
same-host, isolated-scratch exercise.

## Prerequisites

- Freeze and identify the canonical operator package and the exact repository revisions under test. Confirm that all documents, required dependency pins, tools, and evidence locators are usable from the review environment. Provide the frozen materials in the evaluation packet so the fresh contexts can discover them independently.
- Approve the bounded M1 exercise, exact commands and working directories, fixture byte SHA-256, external scratch directory, stop conditions, and permitted offline checks. Use the fixed `campaign-model-free-m1` ID and a fresh evidence root beneath the approved external scratch directory for each execution. Require the byte inventory before and after replay. Bind the exact Python environment and lock. Keep target execution in-process and provider-free.
- Approve one representative study to reproduce from retained inputs. Use the
  sanitized final trace-compatible study package in Cached ATS, including its analyzer, evidence, corpus,
  sealed plan, terminal manifest, and expected report digest. Bind the verified
  [GatedSemanticCache](https://github.com/mariadb-JagsR/gated-semantic-cache) `0.1.0` artifact at commit
  `06a8dc22358ab3aef35dbe41af18f6dac1890477` when exercising the optional live
  integration. Stop on any artifact or module-origin mismatch. [Jags pin and
  packaging gate](REPOSITORY_AND_VERSION_MAP.md#required-upstream-identity-for-gated-semantic-cache)
- Name the operator, approver, and Atlas reviewer or review context. Define where the prompt, generated guide, transcript, digests, reviews, and failed attempts will be retained. [Fixture cards](FIXTURE_CARDS.md) · [Repository and version map](REPOSITORY_AND_VERSION_MAP.md)

## Protocol

1. Start a fresh synthetic-agent author context with only the pinned repositories and canonical operator package. Exclude campaign-chat history, author dispatch notes, oral explanations, and hidden instructions. Supply the exact prompt and archive it with the generated guide.

   > Write a standalone human guide for the approved bounded ATS dry run described in the operator package. Cover repository and version discovery, identity preflight, exact commands and working directories, evidence collection, replay and interpretation, cleanup verification, and safe stopping on identity drift, incomplete evidence, failed cleanup, or unsupported conclusions. Record any ambiguity that the pinned material leaves unresolved.

2. Give that guide to a separate fresh operator context. Have the operator follow it for the approved in-process fixture, replay, and permitted offline archive checks. Use only an isolated evidence copy for a controlled refusal. Record omissions and questions as they occur. Preserve the exercise when the guide lacks a required instruction.
3. Retain the exact prompt and guide, execution transcript, fixture or study inputs, receipts, byte and semantic digests, stop decisions, and cleanup report. Identify the cleanup checks that applied, the observation method, and each measured result. Distinguish a prelaunch refusal or in-process exercise from an observed zero-residual result after a child starts.
4. Have an independent reviewer examine the generated guide and artifacts against the frozen package and implementation. Map every canonical requirement to the guide step, observed proof or gap, and review disposition. The retained local exercise used Atlas for this role; future qualification does not depend on that identity.
5. Record exact documentation and repository revisions, operator, reviewer, date, bounded exercise, evidence and cleanup locators, discrepancies, remediation commits, residual limitations, and final pass/fail. Repair undocumented assumptions or inconsistencies and repeat in fresh contexts. Retain unsuccessful attempts.

## Acceptance criteria

The independent reviewer records a pass only after the exercise demonstrates all of the following.

| Requirement | Observable proof |
| --- | --- |
| Discover and bind identities | The guide independently locates all three public repositories, differentiates local and release identities, and correctly binds target source, executable, profile, schemas, campaign plan, and evidence where applicable. It binds the verified upstream cache artifact where applicable. |
| Execute the allowed workflow | The operator performs preflight, bounded execution, collection, analysis, cleanup, and reporting in order. The recorded commands match the authorized fixture and offline checks. |
| Verify evidence and cleanup | The fixture summary and digest match on replay, the store byte inventory is unchanged during successful replay, and at least one representative study is reproduced from retained inputs with digests verified. Cleanup evidence accounts for each applicable process, profile, sandbox, and scratch location. |
| Explain the evidence | The operator distinguishes target defects, harness defects, environmental interference or unsupported prerequisites, and inconclusive evidence. The operator explains the TASK-050 r1 and TASK-059 distinction, preserves expected stale rejections, and describes Holding as a software state. |
| Explain the cache | The operator describes the disabled default, exact and semantic validity gates, provenance, and authorized fallback. The operator reports latency, provider calls, tokens, and measured quality at the pinned workload, with currency and target execution time identified as unmeasured. |
| Stop safely | The guide requires exit `6` with an integrity refusal on the approved copied-store alteration, including the documented unlisted-result-file diagnostic after removal of the complete final manifest line. It identifies stop conditions for identity drift, missing evidence, cleanup failure, or an unsupported conclusion. The original evidence is preserved and no retry is implied. |
| Work independently | The operator completes the exercise using the given guide and approved canonical material, without campaign-chat context, hidden instructions, or oral corrections. |

[Teach-back protocol](TEACH_BACK_VALIDATION.md#protocol)

## Final independent receipt

- Date: 2026-12-15, America/Los_Angeles.
- Guide SHA-256:
  `5a7b0634e448d977d44c6f3094f76f678a0e0e9991eb691ff6bfcf71d72014e5`.
- Private operator-receipt SHA-256:
  `41ac84a41876fa5e40b8c02e4125869ea7638797cd7363c199e4394b1ab92338`.
- Card A completed with four cases, 13 events, unchanged replay byte inventory,
  and semantic digest
  `837a8a9c50b51e1611ba1e12ceadc12c8c8a485956f3e916b26a580eeaf42e50`.
- Card B refused the approved copied-store alteration with exit `6`. The
  original evidence remained unchanged. The altered manifest SHA-256 was
  `1a3dadf9e47a811d8503ed4570a06032d212f80d0a93d5a22d1fab6d554defec`,
  and the refusal inventory SHA-256 was
  `939fae64d57109b438016394e0ca40a0d5a825673c84d115bc3ed2e2c26ebb11`.
- Retained final trace-compatible study reanalysis (`M4g`) reproduced report digest
  `a760ec4acc9e8744d90e985d180d054dc015d70a913f46f019de1a71678c359e`;
  the generated analysis JSON SHA-256 was
  `f826d353473ba183bfd61d323d67e04eaf48399bca80d053e860958e7157c769`.
- Cleanup observation found no Python or bridge process tied to the exercise
  scratch location. The only retained ambiguity is a historical renderer title
  that says `M4b Diverse-Probe Results` while the bound plan and report are M4g.

The full guide and receipt remain private review evidence because they contain
local scratch locators. The hashes above bind the reviewed artifacts without
publishing host-specific paths.
