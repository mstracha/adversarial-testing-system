# ATS Operator Handbook

## Architecture and delegated authority

| Layer | Responsibility and implementation locator |
| --- | --- |
| Campaign owner and reviewer | The owner authorizes scope and execution. The reviewer accepts, rejects, or defers material findings. The same person may fill both roles and records the decisions separately. |
| Operator | The operator checks the approved plan and environment, runs the bounded procedure, retains evidence, and stops when an admission or cleanup gate fails. |
| Advisory model | `src/adversarial_testing/model/` provides typed proposals and critiques. `optimization/` supports bounded DSPy compilation and evaluation. Deterministic validation governs admission. |
| Orchestration | `orchestration/graph.py` checkpoints proposal, human-review, campaign, and interruption state. It saves a started receipt before invoking an injected capability. Recovery across an ambiguous call records interruption for reconciliation without automatically repeating the call. |
| Campaign kernel and adapters | `schemas/`, `schema/`, and `campaign/kernel.py` validate and bind inputs, enforce the registered selection and budgets, and drive the admitted target and oracle adapters. The model-free CLI composes its own in-process fake target and oracle. |
| TCI process boundary | `adapters/tci/` contains the TCI contracts and Windows isolation code. The corrected real-thread run has its own process, schema, profile, executable, and host obligations. |
| Evidence and oracle | `evidence/store.py` retains the event stream and bound result. `evidence/replay.py` checks their relationship and reconstructs the result. Mechanical judgments apply to the declared property and evidence. Material candidate findings go to the human reviewer. |

A drafting or review delegate may inspect approved inputs, propose a plan, or check a report. Give an execution delegate the exact approved inputs, commands, ceilings, evidence root, stop rules, and required return artifacts. Keep their questions and interruptions with the record. Loss of an operator context is a reason to reconcile the previous attempt before considering another launch. [ATS Field Guide](../ATS_FIELD_GUIDE.md) · [Orchestration graph](../../src/adversarial_testing/orchestration/graph.py)

## Campaign lifecycle

1. **Plan and authorize.** Record the objective, operator and reviewer, property and oracle, expected outcomes and refusals, cases and order, seed, exclusions, output location, and permitted commands. Bind the applicable launch, case, command, byte, time, and failure limits.
2. **Preflight identity and isolation.** Check full Git object IDs, checkout status against the approved revision, dependency lock and runtime, input and schema bytes, and a fresh evidence root. For real-thread work, also bind the target source, executable, profile, build and runtime policy, probe configuration, schedule, request/result linkage, and host requirements. Stop before executing on identity drift, a missing prerequisite, or a failed isolation check.
3. **Execute the sealed plan.** Use the designated entry point and frozen bounds. In the Windows bridge path the host verifies the image and runtime policy, creates a fresh zero-capability AppContainer and dedicated sandbox, and verifies the constrained job before resume. The job scope and the request control execution and stream limits. Stop on refusal, a breached bound, or loss of required telemetry. [Windows boundary](../../src/adversarial_testing/adapters/tci/windows.py) · [Real-thread process adapter](../../src/adversarial_testing/adapters/tci/real_time_process.py)
4. **Retain and verify.** Retain approved inputs, launch receipts, bounded stream records, raw results, oracle evidence, and teardown records. Verify the schedule-to-request-to-result links, terminal disposition, and digest inventory. Mark an unavailable value as unavailable. Keep transcripts and analysis outside the store's reserved layout.
5. **Analyze the admitted evidence.** Track planned slots, attempts, starts, admissions, post-launch failures, prelaunch refusals, and warmup exclusions. Count delivered commands, accepts, and expected rejects against the relevant denominator. For timings, record statistic, units, sample size, workload, host, probe mode, and run order. Report command/state outcomes, descriptive performance, and instrumentation effects in their own terms.
6. **Confirm cleanup.** Require the applicable launch teardown evidence before admission. At closeout, reconcile every owned process or worker, profile, sandbox, and scratch directory. For the corrected campaign path, verify owned-child exit after teardown and use post-close process evidence. Record remaining resources, unavailable checks, and the basis for checks that do not apply. A prelaunch refusal can establish that no child started. An offline archive verifier checks retained records and archived directories. A current host assertion requires a current observation.
7. **Report or recover.** Record the disposition, evidence identities, cleanup, open questions, and reviewer decision. Keep the original evidence. Halt subsequent launches while isolation or cleanup is unresolved. An approved rerun uses approved revised controls, a fresh evidence root, and an explicit link to the prior attempt and the changed condition. [Corrected TCI performance report](../whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md)

## Identity and evidence rules

Record separate byte hashes and typed semantic identities. A byte SHA-256 identifies the exact file. A typed semantic digest identifies the schema-bound canonical representation. In M1 the campaign-result digest uses ATS canonical JSON with UTF-8, sorted keys, and deterministic separators. The result is bound to the event stream and replay identity. Verify each child artifact through the retained inventory and preserve the original on a schema, hash, or linkage disagreement. An exported copy gets its own reviewed digest and provenance.

Use a dedicated evidence directory for each execution and the same directory for that execution's replay. The store reserves its own manifest, record, and result layout. Replaying a properly retained run reconstructs persisted data without re-executing the target. Keep raw evidence, derived analysis, and the human decision available for review. [ATS canonicalizer](../../src/adversarial_testing/schema/canonical.py) · [Evidence replay](../../src/adversarial_testing/evidence/replay.py) · [Evidence verification](../operations/REPRODUCTION_GUIDE.md#verify-retained-evidence-offline)

## Failure classification

| Disposition | Operator decision |
| --- | --- |
| Candidate target defect | An admitted result with valid evidence violates the declared mechanical expectation. Preserve the counterexample and send it to a human for finding review. |
| Harness defect | A runner, schedule, adapter, oracle, capture, or cleanup fault prevents a valid target judgment. Keep the failed attempt and exclude it from admitted target results. |
| Environmental interference or unsupported prerequisite | A host condition or mandatory measurement cannot meet the preregistered gate. Record the failed prerequisite, whether a child started, and the supporting diagnostic. Leave the effect of a refused comparison unmeasured. |
| Inconclusive | Required identity, telemetry, interpretation, or cleanup evidence is missing or contradictory. State which claim remains unresolved and stop further execution under the plan. |
| Expected rejection | The oracle prescribed the rejection and the retained index and reason agree. Count the delivery and expected rejection. Decide run admission separately. |

Record both the cause established by evidence and any consequence that remains unknown. TASK-050 r1 establishes a teardown-order defect and leaves independent post-close process confirmation unavailable. TASK-059 r1 establishes a refusal before either child started. TASK-060 corrected campaign evidence ledger (SHA-256 `bdb3e588962f1a827627c306891256760016639005aa8037d8373ef0d5f6bba9`) · [Worked receipt examples](FIXTURE_CARDS.md)

The later adaptive campaign identified a deterministic derivative-estimation and
reconstruction-gain mechanism that narrowed the accepted operating envelope. It
then evaluated committed end-point projection (CEP) as an experimental
correction. A frozen 1,500-request differential replay failed the preregistered
effectiveness gates, so CEP was rejected and is not an approved TCI or ATS
operating mode. The campaign found no attributable safety regression in that
replay, but it did not establish complete safety qualification. See the
[ATS-over-TCI campaign paper](../whitepapers/ATS_TCI_WHITEPAPER.md) for the
evidence and limitations.

## Advisory cache operation

Base ATS is cache-free. Cached ATS defaults to disabled and needs an explicit
backend for any enabled mode. Exact reuse binds the advisory request, including
operation, node, output schema, provider/model, instruction and context digests,
seed, and token limit. Gated semantic reuse also requires an injected qualified
selector. The wrapper checks provider/model, output schema, local security scope,
and the applicable provenance. The ordinary typed output and admission path
governs use of every hit. Bind the selector, gate policy, and any
embedding/runtime inputs in the approved namespace and configuration.

The pending Cached ATS `1.0.0` release candidate binds upstream
[GatedSemanticCache](https://github.com/mariadb-JagsR/gated-semantic-cache) `0.1.0` at commit
`06a8dc22358ab3aef35dbe41af18f6dac1890477` through a verified-local-wheel
manifest. Before gated-semantic product use, verify approved dependency bytes and
offline requirements, install into a dedicated environment, verify the loaded
module origin, and retain compatibility, clean-install, and paired
mechanical-findings regression receipts. Stop on any provenance mismatch. The
standard ATS, deterministic exact-cache, historical offline-analysis, and
provider-free M1 fixture paths do not require the Jags wheelhouse. Only
gated-semantic caching requires that verified dependency package. [Jags pin and packaging gate](REPOSITORY_AND_VERSION_MAP.md#required-upstream-identity-for-gated-semantic-cache)

An authorized advisory invocation can fall back to its approved provider on a miss, veto, provenance mismatch, or backend fault. Provider authorization and budgets still apply. Cache reuse is confined to advisory transport. Target execution, telemetry, mechanical oracles, campaign state, evidence, safety classification, and human finding decisions each retain their own authority.

The earlier three-arm semantic-cache qualification study (internal identifier
`M4 v3`) retained 306 measured trials, 102 per arm.

| Metric | No cache | Exact cache | Gated semantic |
| --- | ---: | ---: | ---: |
| Live model calls | 102 | 90 | 78 |
| Provider tokens | 37,649 | 33,096 | 28,724 |
| Descriptive p95 advisory-call latency across measured trials | 5,875 ms | 5,578 ms | 5,328 ms |
| Seeded defects detected | 9/9 | 9/9 | 9/9 |
| False findings | 0 | 0 | 0 |

Relative to no cache, the gated arm avoided 24 calls and 8,925 tokens. The retained summary records zero observed unsafe reuse and six gated drift vetoes. Latency uses nearest-rank p95 with warmups excluded. Currency cost and target execution time were unmeasured. Quality counts apply to the seeded defects and controls in this workload. M4 v3 published benefit projection (SHA-256 `5c5b17a6784af03cf35f37388efe8ac0b8a87c7b54fb1c782ab539bba6541041`) · M4 v3 independent advisory analysis (SHA-256 `97a37c155622eee4a5f26998c6912e24cb71ae8b77d21115c1e2857b858ffbb7`) · Cache benefit and replication guide in the separately released Cached ATS repository (immutable URL bound after release approval)

The final trace-compatible semantic-cache qualification study (internal
identifier `M4g`) retained 792 measured trials, 264 per arm. Relative to no
cache, gated semantic reuse reduced live provider calls from 264 to 144 (45.45%)
and measured provider tokens from 96,195 to 52,422 (45.50%). It preserved 24/24
seeded-defect detections and recorded zero matched-control false findings, unsafe
reuse, cross-scope reuse, or finding disagreement. Reproduce it from Cached ATS
`studies/semantic-cache/`; expected report digest:
`a760ec4acc9e8744d90e985d180d054dc015d70a913f46f019de1a71678c359e`.
Final trace-compatible study result in the separately released Cached ATS repository (immutable URL bound after release approval)
