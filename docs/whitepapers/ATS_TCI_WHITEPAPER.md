# Evidence-First Adversarial Testing of a Teleoperation Command Interpolator

## A bounded empirical case study in adaptive investigation, contract discovery, and numerical boundary analysis

**Technical whitepaper**  
**Author:** Mark Strachan
**Evidence baseline:** ATS M3a / local software-only virtual time  
**Evidence date:** December 5, 2026

Synthetic agents assisted with source review, scenario ideation,
implementation, testing, analysis, and drafting. Claims were retained only after
source-control review, deterministic validation, mechanical oracles, evidence
binding, and human review.

## Abstract

This paper presents a bounded empirical case study of the Adversarial Testing System (ATS) applied to the public Teleoperation Command Interpolator (TCI) v1.0.0.. The Teleoperation Command Interpolator is designed for a human-controlled teleoperation pipeline operating a six-axis robot arm. It accepts lower-rate target commands and produces bounded interpolated trajectories for a higher-rate controller.  The Adversarial Testing System is a test platform for systems that expect streaming messages as input.  ATS combines typed admission, deterministic execution, mechanical oracles, content-addressed evidence, replay, and human finding authority. Models may propose or criticize work, but they do not decide whether a property passed, select executable identities, or accept findings.

Software assurance systems must distinguish a defect in the system under test from a defect in the test itself. This distinction becomes especially important when test scenarios are proposed or interpreted with model assistance: a plausible explanation is not evidence, and a large number of mismatches is not necessarily a large number of product defects.

At campaign level, ATS operated as a bounded intelligent learning system rather than a fixed test script. Its improvement occurred at two distinct levels. First, it learned how to repair its measuring instrument by identifying defects in its own corpus and strengthening feasibility, reachability, and isolation checks. More importantly, it learned how to improve the investigation itself. Within the owner-authorized TCI scope, it had bounded freedom to use retained results to reassess assumptions, identify confounders, form new hypotheses, design paired controls, reduce counterexamples, and choose deeper source-informed and real-thread investigations that were not fixed in the initial campaign. Its feedback process followed the scientific method: observation changed the next question, competing explanations were made falsifiable, and only mechanically supported outcomes advanced into findings or design changes.

The first native characterization executed eleven scenarios three times each. All 33 executions exited cleanly, emitted empty standard error, and were byte-deterministic within each scenario. The campaign nevertheless produced ten expectation mismatches. Investigation separated those mismatches into two causes. First, the ATS corpus contained invalid assumptions: nominal motion could exceed configured trajectory limits, its declared case count disagreed with its emitted inventory, and later corpus revisions exposed additional horizon, resume-spacing, repeated-gap, and watchdog-design errors. Second, a controlled boundary probe isolated one TCI contract/implementation discrepancy. The published design treated the minimum sender interval as inclusive, while the implementation rejected an interval exactly equal to the minimum.

ATS preserved the original evidence, repaired the corpus through a new version, and represented the TCI correction as a separately pinned local candidate rather than rewriting the published target. Focused below/equal/above regression tests and a strict-less-than candidate comparison were recommended. The corrected candidate then completed 33 of 33 constrained Windows production-host launches across eleven scenarios, with eleven exact expectation passes, deterministic results, no retries, no harness errors, empty standard error, and no residual process, profile, or sandbox state. A separate retained orchestration canary completed one production launch, validated replay identity, and verified cleanup.

Later campaigns extended the study beyond that virtual-time correction. A bounded corrected-build real-thread follow-up admitted 148 launches, retained 124 measured launches, and characterized scheduled delivery through 500 messages/s, Hold and recovery, ordered jitter, stale-message rejection, short sustained ingress, controller lateness, skipped periods, and cleanup. A separate source-informed campaign exposed a second target-side issue: a requested nonzero subnormal acceleration could be lost when represented by quintic polynomial coefficients. The corrected implementation rejects a segment when that requested boundary would disappear and retains focused native regressions for lost and representable subnormals.

The investigation then tested whether that exotic boundary could be made consequential under ordinary message-driven operation. The represented numerical loss was tiny, and bounded searches did not establish consequential post-Running behavior.  The task intended to reproduce the issue in system states beyond that within which the issue was first identified, remains unresolved. The controlled search nevertheless exposed a different issue: deterministic derivative-estimation inconsistency could receive approximately `10^5` reconstruction gain in the dominant boundary-velocity channel, causing otherwise modest command streams to be refused by the trajectory validator. ATS characterized the mechanism, proposed committed end-point projection (CEP) as a solution, challenged and revised that proposal through independent review, implemented it under a separate identity, and executed a frozen 1,500-request differential replay. CEP was evaluated and rejected. It accepted only 18 of 200 F-family cases (9.0%, against a preregistered target of at least 95%) and still refused 91 of 148 Track B cases (61.5%, against a target below 5%). CEP was ineffective against the preregistered acceptance targets and is not adopted. The replay found no attributable safety regression, but the delivered-derivative audit cannot certify the condition set(G6) and the replay did not directly perform the literal continuity measurement(G7.) Safety qualification therefore remains incomplete.

The result is not a claim of universal correctness, hard-real-time behavior, hardware safety, or autonomous patch acceptance. The real-thread observations are bounded to the pinned Windows host, and the subnormal result is source-and-test evidence rather than a corrected-bridge or hardware before/after experiment. Together, the campaigns show that ATS can expose distinct contract and numerical discrepancies, identify faults in its own experimental apparatus, preserve separate evidence histories, and support a reproducible design-improvement cycle.

The rejected correction also defines a concrete follow-on research direction: compare simpler interpolation, timestamp-aware Kalman derivative estimation, explicit jerk-limited planning, constrained splines, and an ATS-guided learned selector or meta-interpolator under shared scenarios and deterministic validation. These approaches are proposed research, not adopted TCI designs or hardware-qualified control methods.

## 1. Research Questions

This case study addresses six questions.

1. **Can ATS produce reproducible evidence at a native process boundary?** The relevant measures are deterministic output, explicit target identity, bounded execution, schema-valid evidence, replay, and verified cleanup.
2. **Can ATS distinguish a target discrepancy from a defective test corpus?** A useful assurance system must investigate its own assumptions rather than promoting every mismatch as a product finding.
3. **Can a boundary discrepancy be reduced to a small discriminating experiment?** The decisive experiment should separate values below, equal to, and above the declared threshold.
4. **Can a proposed correction be evaluated without rewriting historical evidence?** The published target, original campaign, repaired corpus, and corrected candidate must retain separate identities.
5. **Can the same workflow improve system design beyond finding a single defect?** The process should clarify contracts, strengthen test design, suggest bounded patches, create regressions, and expose architectural feedback while preserving human authority.
6. **Can ATS learn from campaign evidence and design a better next experiment?** The system should use observed mismatches, failed assumptions, negative results, and source structure to revise hypotheses and experimental strategy without converting advisory reasoning into execution or finding authority.

## 2. Systems Under Study

### 2.1 The Teleoperation Command Interpolator

TCI is the first system under test for ATS. This study used the public TCI v1.0.0 source at commit `bb3f6e83f5fa74fa743cfc0ea526429bc9d37d87`. The experimental boundary was the local software-only virtual-time harness. The pinned source was built as a native executable bridge and invoked through a constrained Windows host. No robot, ROS2 graph, fieldbus, live network target, or physical actuator was involved.

The study concentrated on message-ingress and state behavior that can be evaluated mechanically: normal completion; sender intervals below, equal to, and above a configured minimum; duplicate and out-of-order sender times; out-of-range position; excessive sender gap; holding; receive timeout; controller-tick ceiling; telemetry accounting; terminal reconciliation; and deterministic replay. The current corpus contains eleven ordered scenarios bound to an immutable manifest.

### 2.2 The Adversarial Testing System

ATS is an evidence-first testing system designed to discover, reproduce, reduce, and report software failures. Its core is intentionally domain-neutral; TCI-specific schemas, scenarios, adapters, and oracles attach to reusable campaign, evidence, replay, and review machinery.

The architecture follows a strict authority chain:

1. A model may propose a scenario or criticize an explanation.
2. Typed validation decides whether the proposal is admissible.
3. A deterministic runner executes only admitted work within explicit budgets.
4. A mechanical oracle classifies retained evidence.
5. A human accepts, rejects, or defers a material finding.

No model, cache, development agent, or orchestration framework may bypass this chain. LangGraph provides durable checkpoints for proposal, approval, campaign execution, interruption, and restart. DSPy supports bounded optimization and held-out comparison of advisory model programs. Neither framework owns oracle truth. The executable target, budgets, process facts, evidence completeness, safety classification, and finding acceptance remain host-controlled, deterministic, or human-controlled as appropriate.

The deterministic ATS kernel selects and schedules admitted cases under explicit budgets, retains canonical records, and supports replay of persisted evidence. A target adapter implements the target boundary. A mechanical oracle evaluates the resulting evidence against explicit expectations. Human reviewers accept, reject, or defer material findings.

In model-assisted workflows, the advisory model proposes typed records for validation. A durable LangGraph checkpoint records intent before a model call. An ambiguous call outcome requires reconciliation before resuming so the workflow does not automatically repeat the call. DSPy evaluation uses bounded training, development, and held-out inputs. Its results inform advisory behavior and grant no execution or findings authority.

### 2.3 Evidence and process boundary

Each TCI execution binds the target profile, target commit, build identity, executable digest, request digest, result digest, launch specification, and adapter identity. Requests select one compiled-in profile and cannot supply an arbitrary executable path or substitute identity members. A completed run must produce a closed, schema-valid child document that is incorporated into a host envelope and checked against the exact request.

The Windows host launches the selected executable directly, without a shell or arguments, in a fresh empty working directory. The reviewed profile requires a zero-capability AppContainer, a Job Object with kill-on-close and a one-process limit, bounded standard streams and elapsed time, no ambient retry, a restricted child environment, and redaction before standard-error retention. Content-addressed artifacts and canonical JSON digests bind the retained evidence. Replay reads retained records; it does not execute the target again.

## 3. Method

### 3.1 Pinned identities and immutable baselines

The first characterization pinned three principal identities:

- ATS commit `755ac558a36d77201b3b2a00c4edbcc5d9637ed2`;
- TCI v1.0.0 commit `bb3f6e83f5fa74fa743cfc0ea526429bc9d37d87`;
- native bridge SHA-256 `221be637cffb36e5643328672dcc8947844273b722d822a8ef21c72cf950733e`.

Corpus v1 was frozen after characterization. It was not rewritten after defects were discovered. Corpus v2 was created as a new deterministic baseline with its own corpus and per-scenario digests. The corrected TCI was likewise represented as a second target profile rather than as an alteration to the published v1.0.0 identity.

### 3.2 Characterization protocol

Eleven scenarios were executed three times each. The campaign recorded process disposition, standard-error status, structured input and control telemetry, terminal state, fault reason, and the exact result bytes. Repetition tested whether a mismatch was stable enough to investigate. The first run established 33 clean exits and byte-identical results for each repeated scenario, but only one frozen expectation passed; ten mismatched.

Determinism did not make those expectations correct. It made the discrepancy reproducible.

### 3.3 Disposition discipline

ATS did not equate an expectation mismatch with an accepted target finding. Each mismatch had to survive three questions:

1. Was the request and result evidence complete, valid, and bound to the pinned target?
2. Was the tested property isolated from unrelated constraints and terminal mechanisms?
3. Did the observed behavior disagree with the governing contract, or did the corpus encode an invalid expectation?

This discipline was decisive. The ten mismatches shared two confounders: the exact-minimum ingress rule and infeasible nominal motion. Later characterization of the repaired corpus also exposed test-design problems involving interpolation horizon, boundary-adjacent recovery, repeated excessive gaps, and watchdog scenarios that could appear to pass because the command buffer emptied.

### 3.4 Controlled boundary probe

The minimum-message-interval discrepancy was reduced to a controlled probe around `10,000,000 ns`:

| Sender interval | Contract expectation | Published v1.0.0 observation |
| ---: | --- | --- |
| `9,999,999 ns` | reject as below minimum | rejected |
| `10,000,000 ns` | accept as equal to inclusive minimum | alternating accepted/rejected behavior in the isolated sequence |
| `10,000,001 ns` | accept as above minimum | all four probe inputs accepted before an independently exposed trajectory-feasibility fault |

At exactly `10,000,000 ns`, the observed ingress sequence was accepted, rejected as too small, accepted, rejected as too small. Rejected samples did not advance the implementation's last-accepted sender timestamp, so the following sample was separated from the last accepted sample by `20,000,000 ns` and was accepted. At `10,000,001 ns`, all four inputs were accepted. This sharp one-nanosecond transition isolated the comparison rule from nondeterminism and bridge parsing.

The governing design described an interval as admissible when it was **not below** the configured minimum. The v1.0.0 implementation rejected `sender_interval <= minimum_interval`. Those two statements disagree at equality.

### 3.5 Corpus repair

The study found defects in ATS as well as TCI. Corpus v1 changed joint positions by as much as `0.15 rad` over approximately `10 ms` while configured velocity limits were approximately `1.5-2.5 rad/s`. Once the interval rule was moved one nanosecond above the rejection boundary, the target accepted the commands and then deterministically reported `trajectory_velocity_limit_exceeded`. The builder documentation also described ten cases while emitting eleven.

These were test-corpus defects, not additional TCI defects. Corpus v2 therefore:

- uses constant joint positions for non-trajectory properties;
- applies a deterministic quintic feasibility preflight covering peak velocity, acceleration, and jerk;
- binds the declared, manifest, and generated inventory to exactly eleven scenario identifiers;
- proves that expected running states retain enough commands and interpolation horizon;
- prevents watchdog expectations from being satisfied by buffer exhaustion;
- resumes after an intentional rejection at ordinary non-boundary spacing;
- reduces the excessive-gap scenario to one accepted input and one rejected excessive gap; and
- preserves the exact-minimum inclusive expectation rather than adapting the test to the published defect.

The original corpus and results remain immutable negative evidence. The repaired corpus is a new version with a different identity.

### 3.6 Corrective candidate and regression strategy

The evidence supported a narrow corrective recommendation, not autonomous source modification or acceptance:

1. Add focused tests for an interval below the minimum, exactly equal to the minimum, and one nanosecond above it.
2. Resolve the semantic ambiguity explicitly. The recommended interpretation is inclusive: below rejects; equality and above accept.
3. If that interpretation is accepted by the product owner, change the implementation comparison from less-than-or-equal to strict less-than.
4. Preserve the rule that rejected samples do not advance the last-accepted sender timestamp.
5. Update the behavioral inventory and release record.
6. Build and identify a new candidate; do not mutate the v1.0.0 record.
7. Run the full upstream test suite, focused boundary probes, and the corrected ATS corpus.

The resulting local candidate was pinned at commit `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1` and named `tci-virtual-time-v1.0.1-candidate`. It was not represented as a published TCI release. Its profile records that the only intended behavioral change from v1.0.0 was the inclusive-minimum correction, accompanied by explicit below/equal/above tests and a local package version change.

### 3.7 Campaign Evolution and Adaptive Investigation

The complete campaign was not designed in one pass. ATS retained enough state about observations, failed assumptions, evidence identities, and unresolved alternatives to let each stage reshape the next. It was given bounded freedom to choose the next investigative step inside the authorized TCI scope: it could revise hypotheses, propose controls, select deeper analytical perspectives, and design follow-up experiments in response to evidence. This is the deeper sense in which the system learned. It did not merely repair defective test cases; it improved the investigation policy and experimental design from feedback while leaving executable admission, oracle truth, and finding acceptance under deterministic or human authority.

The post-Running investigation was organized into four bounded programs. The letters identify successive evidence phases rather than independent products:

| Program | Purpose | Disposition |
| --- | --- | --- |
| **A — Analytical closure** | Inventory the ordinary operating envelope, specify the post-Running state invariant and floating-point assumptions, and assess the original subnormal question under its frozen decision rule. | The evidence supported neither observed escalation nor exclusion across the complete envelope; the question remained unresolved. |
| **B — Reachability by construction** | Formalize whether ordinary TCI messages could drive the pinned controller to the known native numerical refusal after fresh Running output, then build a confined harness and reviewed profile for a bounded search. | The bounded search did not establish the proposed post-Running escalation. |
| **C — Extended message-sequence exploration** | Exercise a frozen 1,500-request corpus across ordinary, boundary, and adversarial message sequences and characterize the retained baseline. | It did not establish the original escalation, but exposed the separate derivative-estimation and reconstruction-gain mechanism and its acceptance cliff. |
| **D — Correction and differential replay** | Design, independently review, isolate, qualify, and replay committed end-point projection (CEP) against the exact frozen baseline. | CEP failed the preregistered effectiveness gates and was rejected without integration or adoption. |

Together, Programs A–D moved the investigation from analytical closure, through bounded reachability and broader exploration, into correction testing. Each phase retained its own inputs, results, and acceptance rule.

| Stage | Evidence that changed the question | Adaptive investigative response | Result |
| --- | --- | --- | --- |
| 1. Native characterization | Ten deterministic expectation mismatches appeared across 33 repeated virtual-time launches. | Separate repeatability from correctness and disposition each mismatch instead of counting failures as defects. | The campaign established a reproducible signal but withheld target-finding claims. |
| 2. Experimental self-audit | Nominal motion, inventory text, horizon construction, recovery spacing, repeated gaps, and watchdog scenarios could confound the intended properties. | Treat the corpus as part of the measuring instrument; add feasibility and reachability checks; preserve the original corpus and create a new version. | Apparatus defects were separated from target behavior and the repaired corpus became independently identifiable. |
| 3. Counterexample reduction | Exact-minimum behavior remained unexplained after corpus repair. | Construct below, equal, and one-nanosecond-above probes with the last-accepted timestamp held explicit. | The disagreement collapsed to the inclusive equality boundary at `10,000,000 ns`. |
| 4. Versioned correction | Evidence supported one narrow semantic choice but did not authorize rewriting history. | Propose a strict-less-than implementation change, add layered regressions, pin a new candidate, and rerun the frozen repaired corpus. | The candidate passed 33/33 constrained launches and retained the historical baseline. |
| 5. Real-thread expansion | Virtual time could not answer scheduler-sensitive rate, recovery, jitter, reordering, sustained-ingress, or cleanup questions. | Build a closed real-thread profile and expand the campaign across bounded performance axes with warmups, ordering policies, paired controls, and explicit denominators. | The corrected follow-up retained 148 admitted launches, including 124 measured launches and 2,980 measured deliveries. |
| 6. Anomaly-driven follow-up | Fixed-order timing signals, mixed recovery effects, and affinity/load behavior admitted competing host and target explanations. | Counterbalance probe order, reduce sender-skew boundaries, vary processor placement, distinguish listener from worker affinity, and retain unsupported or inconclusive arms. | Apparent effects were narrowed to bounded software-state or host-topology observations rather than promoted as interpolation defects. |
| 7. Source-informed introspection | Runtime envelopes still left numerical, state, buffer, and harness mechanisms underexplored. | Inspect eight pinned source components from failure-analysis and experiment-design perspectives: command ingress, derivative estimation, trajectory construction, quintic validation, state and timeouts, bounded buffers, virtual-time harness, and real-time harness. | Sixteen qualified review jobs produced 48 candidate hypotheses. They remained proposals, not findings. |
| 8. Conventional confirmation | One candidate predicted that coefficient construction could erase a requested nonzero subnormal acceleration. | Reduce the mechanism to exact source operations, construct paired representable and nonrepresentable cases, review the correction, and retain focused native regressions. | The subnormal boundary became the second supported target-side issue; the corrected implementation rejects a lost boundary value. |
| 9. Hypothesis stress test | The represented subnormal loss was tiny, while its reachability and consequence through ordinary message ingress remained unresolved. | Formalize the operating envelope and Running-state invariant, then execute bounded Program B/C searches and extended message-sequence exploration without treating the desired escalation as a foregone conclusion. | Bounded searches did not establish consequential post-Running behavior; TASK-072 remained unresolved. |
| 10. Mechanism discovery and correction proposal | Extended exploration exposed a separate over-refusal mechanism in which deterministic derivative-estimation inconsistency received approximately `10^5` reconstruction gain in the dominant boundary-velocity channel. | Decompose the mechanism, preregister effectiveness and regression gates, subject CEP revisions to independent semantic review, and preserve every rejected design and build attempt. | The design converged only after five revisions, then advanced through isolated implementation, activation repair, timing characterization, and hardened r3c identity checks. |
| 11. Frozen differential replay | A correction that looked plausible still required evidence against the exact retained baseline. | Replay 1,500 byte-comparable requests under the frozen manifest and adjudicate the preregistered gates without adding post-result experiments. | CEP failed its two decisive effectiveness gates and was rejected. The negative result closed Program D without adoption or another iteration. |

The loop was therefore more than automated test repetition or test-corpus repair. Repairing the apparatus improved the reliability of the measurement; adapting the investigative strategy improved what the campaign was capable of asking and discovering. ATS used negative evidence to reject explanations, self-critique to repair its own apparatus, controlled comparisons to distinguish target behavior from host interference, and introspection into the pinned design and source to identify weak points that black-box scenarios had not exposed. The unexpected subnormal result is the clearest example: synthetic reasoning generated a new, falsifiable mechanism outside the initial scenario plan, but conventional source review and native tests supplied the confirming evidence.

## 4. Results

### Consolidated Issue and Disposition Inventory

The publication record supports two target-side TCI issues. Other campaign irregularities were traced to the ATS corpus, adapter, host bookkeeping, or inconclusive experimental signals and are listed separately so they are not inflated into TCI defects.

| Identifier | Classification | Issue or observation | Evidence-bounded disposition |
| --- | --- | --- | --- |
| `TCI-INGRESS-001` | TCI contract/implementation discrepancy | Published v1.0.0 rejected equality at the configured minimum sender interval although the design described an inclusive minimum. | Reduced to the `10,000,000 ns` equality boundary; corrected by the separately pinned inclusive-minimum candidate and covered by below/equal/above regressions. |
| `TCI-SUBNORMAL-001` | TCI numerical representation issue | A requested nonzero subnormal acceleration could disappear when represented by quintic polynomial coefficients, causing the represented boundary to disagree with the request. | Corrected source checks represented acceleration at both boundaries before committing a segment; focused native tests reject lost subnormals and preserve tested representable subnormals. No corrected-bridge or hardware before/after claim is made. |
| `TCI-JERK-AMPLIFICATION-001` | TCI estimator/reconstruction over-refusal mechanism | Under the retained software profile, deterministic boundary-derivative estimation inconsistency could receive approximately `10^5` reconstruction gain in the dominant boundary-velocity channel, driving otherwise modest candidate streams into validator refusal. | Program D retained the baseline, quantified the mechanism, and evaluated CEP as a separately identified experimental correction. The finding concerns software acceptance behavior; no physical jerk-amplification or hardware-damage claim is made. |
| `TCI-CEP-001` | Rejected experimental correction | CEP recovered a bounded subset of previously refused cases but failed the preregistered effectiveness thresholds. | Frozen replay completed 1,500/1,500 launches. G1 accepted 18/200 F-family cases (9.0% versus at least 95%); G2 retained 91/148 Track B refusals (61.5% versus below 5%). CEP was not integrated or adopted. |
| ATS corpus revisions | Experimental-apparatus defects, not TCI findings | Infeasible nominal motion, stale inventory text, horizon construction, recovery spacing, repeated-gap construction, and watchdog confounding produced misleading expectations. | Original evidence retained; corpus repaired under new identities with deterministic preflight and one-property isolation. |
| Host, adapter, and timing irregularities | Non-target failures or inconclusive signals | An envelope-validator binding error, host receipt bookkeeping defects, one failed warmup, one pre-launch refusal, an order-sensitive 300 messages/s signal, and an unmatched contention arm occurred during campaign development and follow-up. | Retained as failed or inconclusive evidence; excluded from TCI defect claims. The companion performance report preserves denominators and detailed dispositions. |

### 4.1 What ATS exposed

ATS exposed one high-confidence contract/implementation discrepancy in the pinned published target: equality at the configured minimum sender interval was rejected even though the design admitted intervals not below that minimum. The system reduced the discrepancy to a one-nanosecond boundary and preserved the exact input and output evidence needed to explain it.

The finding was initially retained as a candidate contract/implementation discrepancy because the product owner could instead choose strict-greater semantics and revise the design. This distinction matters: the experiment establishes disagreement, while the owner determines which side expresses the intended product contract. The recommended interpretation was to make equality valid because both the wording and the configuration name describe an inclusive lower bound.

### 4.2 What ATS found wrong with itself

ATS also found that its first corpus could not support the ten apparent target claims suggested by the raw mismatches. Motion feasibility, stale inventory text, horizon construction, recovery timing, gap repetition, and watchdog confounding all affected interpretation. These observations led to versioned corpus repair and stronger deterministic preflight checks.

This self-correction is a positive result. An assurance system that reports every failed expectation as a product defect would have converted experimental error into false confidence. ATS instead retained the mismatches, explained why they were not independent target findings, and strengthened its apparatus before rerunning the target.

### 4.3 Corrected candidate production qualification

The corrected candidate was built with MSVC `19.50.35720.0`, x64 Release, after the upstream baseline passed 10 of 10 CTest suites. The candidate bridge SHA-256 was `30f43620164df633e98d3815b15968d9e237179b79adba81c1a90654b570b35f`.

<!-- PDF_PAGE_BREAK -->

The corrected corpus then ran eleven scenarios three times each through the constrained Windows production host:

| Measure | Result |
| --- | ---: |
| Clean production launches | 33/33 |
| Deterministic scenarios | 11/11 |
| Exact expectation passes | 11/11 |
| Retries | 0 |
| Harness errors | 0 |
| Runs with nonempty standard error | 0 |
| Residual processes | 0 |
| Residual AppContainer profiles | 0 |
| Nonempty sandboxes | 0 |

These results verify the registered candidate corpus under the pinned local software-only virtual-time configuration. They show that the corrected contract, corpus, bridge, adapter, and production-host path agree for these eleven scenarios. They do not establish broad defect coverage or timing behavior under a real scheduler.

### 4.4 Retained admitted-orchestration canary

A separate canary exercised the full admitted path once: canonical selection, immutable admission record, unchanged `AttackCase`, pre-call LangGraph checkpoint, constrained host execution, campaign result, replay, and cleanup. It made exactly one production launch with no retry. The result had exit code zero, empty standard error, a schema-valid envelope, identical replay, and no residual process, profile, or nonempty sandbox state.

Key evidence bindings are:

- evidence manifest SHA-256: `ae1233ea2e5648273b247a9edde127a7e43e8e102bf242fb74671dd19262683e`;
- admission record digest: `08efa17df1f65a12af7f535640728cb7b666fc803141fa8575a4d3b1b9dec737`;
- campaign result digest: `4d954d73d0316d1aa579c6e831cbc94d590c0be6f893ef719d69606b7d1196da`;
- replay digest: `6769a2546bb332a41edb5a57cd99ee94c15cb1288cf48caf62ed67b9ef9a0c71`.

One earlier preflight applied the outer adapter-envelope validator to the bridge child document and stopped before production execution. That failed preflight was retained separately, the validator binding was corrected, and it was not counted as a production attempt.

### 4.5 Positive findings about the system under test

The campaign produced positive bounded evidence as well as a discrepancy:

- all native characterization outputs were deterministic for repeated identical scenarios;
- below-minimum input was rejected consistently;
- one-nanosecond-above-minimum input crossed the ingress boundary consistently;
- configured trajectory limits detected infeasible nominal motion once ingress admitted it;
- excessive sender gap, holding, receive timeout, controller-tick ceiling, telemetry accounting, and terminal reconciliation were mechanically testable in the repaired corpus;
- the corrected candidate satisfied all eleven frozen expectations across three repetitions; and
- the pinned v1.0.0 and candidate profiles remained separate, preventing evidence from one identity from silently attesting to the other.

These are not proofs of correctness. They are reproducible observations about named properties under a pinned configuration.

The companion [TCI Performance and Reliability Characterization](TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md)
accumulates successful and unsuccessful real-thread campaigns into a measured operating profile.
It reports rates, latency and skipped-period observations, hold and recovery behavior, delivery
jitter, reliability accounting, evidence hashes, and explicit claim limits. This keeps performance
characterization visible even when a campaign discovers no defect.

### 4.6 Corrected real-thread follow-up

A separate bounded Windows study used corrected TCI commit `4f3b869c86f6a2b1edea70243027f849c0e5d6d8` and the closed `tci-real-thread-v1.0.1-corrected` profile. It attempted 150 slots, started the bridge 149 times and admitted 148 launches. One warmup failed after launch and a host-counter guard refused one slot before launch. Admitted results contain 3,514 deliveries, including 3,454 accepts and 60 expected stale rejections. The 124 measured launches excluded 24 admitted warmups. The 33 virtual-time launches above belong to the earlier M3a candidate and have a separate evidence identity.

The apparent 300 messages/s timing signal did not meet the preregistered same-sign rule in both probe orders. The contention arm yielded no matched comparison. The [TCI performance report](TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md#corrected-tci-follow-up) provides the workload, numerical regression, timing, and cleanup boundaries.

### 4.7 Numerical boundary and operating-profile findings

The most unusual numerical finding was a boundary value that vanished while TCI was building a
smooth path. A six-axis robot arm receives a stream of snapshots describing where each joint should
be. TCI uses several snapshots to estimate the motion between them, then constructs the intermediate
path a controller would follow. The mathematics is intended to reproduce the requested position,
speed, and acceleration at both ends of each path segment.

The confirmed edge case supplied the path builder with the smallest positive value that a `double`
can represent as a requested boundary acceleration. The implementation stored one half of that
value and later multiplied the stored half by two. Because no smaller positive `double` exists, the
half rounded to zero; multiplying zero by two could not recover the original. Configuration still
reported success, while evaluation at the boundary returned zero instead of the requested nonzero
value.

This is a complete relative loss of that particular input, but an immeasurably small absolute error.
The missing acceleration is approximately `4.94e-324` in the program's units, vastly below any
physically meaningful robot-motion scale and well inside ordinary engineering tolerances. It could
not make an arm jump, create a damaging shock, or produce observable mechanical stress by itself.
The campaign also did not demonstrate an ingress-level message sequence that reaches the exact case.
The finding should therefore be understood as a numerical-conformance edge, not as evidence of a
physical hazard.

What remains notable is how the edge was discovered. Routine motion tests use normal engineering
values and would have no reason to visit the single smallest representable number. Finding this case
by hand would require a tester to combine knowledge of floating-point underflow with the exact
trajectory formula, notice that its algebra can erase a representable input, and construct paired
examples on opposite sides of that boundary. ATS reached it by inspecting the source, proposing the
mechanism, and converting it into a falsifiable test. Conventional source review and native
regressions then confirmed it. The result is stronger evidence of ATS's investigative reach than of
the defect's practical severity.

TCI correction ancestor `cb152de2550786512c793c4862d9eec70783784d` now reconstructs the
represented acceleration at both ends before committing a segment. Focused native regressions
verify rejection when the smallest positive start or end subnormal would be lost and exact
preservation when the tested subnormal remains representable. The result turns an obscure numerical
edge into an explicit, reviewable numerical contract: a trajectory segment may not claim successful
configuration if its polynomial no longer represents the boundary state it was asked to honor.

The real-thread campaigns also produced a descriptive operating profile rather than only defect
findings. Under the tested corrected build, admitted rate runs accepted scheduled deliveries at 100,
300, and 500 messages/s; 60 and 120 ms idle cases entered Holding and recovered; ordered jitter
increased receive gaps and transient Holding without a fault; adjacent swaps produced the expected
stale rejections and accepted the following fresh inputs; and four short 100 messages/s sustained
runs recovered after idle. Measured probe-off p99 controller lateness in those short sustained runs
ranged from 0.5946 to 0.7367 ms, with one run recording two skipped periods. These are bounded
software observations on one Windows host, not a hard-real-time or hardware guarantee. Full
denominators, negative results, environment limits, and evidence identities are retained in the
[TCI performance and reliability report](TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md).

### 4.8 Program D: From Hypothesis Escalation to Rejected Correction

Program D began with a question the earlier evidence could not answer: could the confirmed but tiny subnormal representation loss be combined with ordinary message timing and trajectory construction to produce a meaningful post-Running failure? The campaign did not assume that the answer had to be yes. It first inventoried the documented operating envelope, specified the relevant state invariant and floating-point assumptions, formalized the reachability question, and built a confined native harness. Program B, Program C, and the extended exploration did not establish the proposed escalation. TASK-072, the task assigned to answer this question, therefore remains unresolved and separate from the findings below.

The search was still productive. It identified a different and more operationally relevant mechanism: estimated boundary derivatives could contain small inconsistencies that the quintic reconstruction amplified by approximately `10^5`. The validator then rejected trajectories whose commanded positions were ordinary but whose reconstructed derivatives crossed configured limits. This is an over-refusal defect, not evidence that TCI silently delivered an unsafe trajectory. It can deny usable motion and make the accepted operating envelope much narrower than the external command stream suggests.

ATS and its operator, a Hermes agent, decomposed the mechanism and proposed committed end-point projection (CEP) as a potential solution. Commanded positions remain fixed; CEP preserves the committed starting velocity and acceleration and adjusts only the ending velocity and acceleration estimates (`delta_v2`, `delta_a2`) before reconstructing and revalidating the segment. Independent review rejected four earlier proposal revisions for window-model mismatch, continuity gaps, incomplete asymmetric-limit handling, solver ambiguity, insufficient timing evidence, and fallback semantics. Version 5 was accepted for isolated implementation only. Subsequent checkpoints repaired ATS activation plumbing, established separate executable/profile/schema identities, characterized algorithmic timing without claiming hard-real-time certification, and stopped a first replay attempt before launch when the binary lacked the required Control Flow Guard property. The hardened r3c build then passed the frozen pre-launch checks.

The final replay executed all 1,500 frozen requests with zero launch failures or halts. It classified 105 intended recoveries, 888 expected refusals, 506 unchanged acceptances, one refusal-reason migration, and zero cases that changed from baseline acceptance to patched refusal. Repetition checked 600 files with zero mismatches. Those observations did not rescue the correction: the two decisive effectiveness gates failed.

| Gate | Frozen criterion | Result | Disposition |
| --- | --- | --- | --- |
| G1 | F-family acceptance at least 95% | 18/200 accepted (9.0%) | Failed decisively |
| G2 | Track B refusal below 5% | 91/148 refused (61.5%) | Failed decisively |
| G3 | Primary cliff at or above 11.0; secondary at 8.0 | Frozen sweep ended at 8.0 and all sampled configurations were accepted | Primary indeterminate; secondary passed |
| G4, G5, G8, G9, G11 | Frozen functional, regression, determinism, and fallback-attribution checks | Retained evidence satisfied each gate | Passed within the software replay |
| G6 | Independent delivered-stream derivative audit | Audit used differences of absolute magnitudes and never incremented its velocity-exceedance counter | Indeterminate; baseline reproduction shows extended hits were not CEP-attributable, but the audit cannot certify the gate |
| G7 | Literal cross-junction position, velocity, and acceleration agreement within `32*epsilon` | Native construction/tests support continuity; replay checked 374 junction ticks for limit consequences but did not perform the literal comparison | Structurally supported; replay consequence audit passed |

**CEP was evaluated and rejected.** CEP was ineffective against the preregistered acceptance targets and is not adopted. The replay found no attributable safety regression, but the delivered-derivative audit cannot certify G6 and the replay did not directly perform the literal G7 continuity measurement. Safety qualification therefore remains incomplete. The phrase *safe but ineffective* would overstate the evidence because G6 is indeterminate and the literal replay form of G7 was not measured. The flawed G6 audit remains retained with its correction note rather than being silently replaced after results were known.

This lifecycle is itself a result. The system did not force a dramatic interpretation of the original floating-point edge, promote a plausible correction merely because it was elegant, or move its thresholds after seeing the replay. It learned enough to discover a separate mechanism, proposed and repeatedly repaired a testable intervention, and then rejected its own intervention when the frozen evidence failed. The results indicate that the reconstruction-gain and over-refusal mechanism is rooted in the TCI’s present architecture rather than in a single isolated implementation error. Because the tested local correction was ineffective, future work should compare more fundamental architectural alternatives instead of assuming that another incremental patch will resolve the problem. This direction emerged only after a substantial body of retained evidence characterized the mechanism and tested the proposed correction. Future work may develop a signed, nonuniform-time-aware, boundary-aware delivered-derivative audit and separately pursue hardware and hard-real-time qualification. No additional Program D design iteration belongs to this publication campaign.

More broadly, the campaign demonstrates a role for human-synthetic collaboration in architectural judgment. ATS did more than generate tests or optimize toward passing results: it distinguished symptoms from mechanisms, preserved competing hypotheses, developed and scrutinized a candidate correction, and allowed negative evidence to redirect the engineering strategy. The synthetic system contributed sustained analysis across a large evidence body, while human oversight supplied operational meaning, engineering priorities, and final authority. In this collaboration, architectural judgment became explicit, testable, and accountable. The result was not simply a proposed implementation change, but an evidence-based decision to reconsider the underlying design.

## 5. Applying ATS to Improve System Design

The TCI study demonstrates a reusable design-improvement loop. ATS is most valuable when it connects executable evidence to explicit design choices rather than stopping at a failed test.

### 5.1 Contract discovery and clarification

Boundary tests make latent semantics visible. Terms such as *minimum*, *maximum*, *before*, *after*, *timeout*, and *within* often leave equality unstated. ATS can derive below/equal/above probes from a property catalog, compare outcomes with design language, and produce a compact ambiguity packet for human resolution. The outcome should be a versioned contract decision, not a test silently rewritten to match current code.

### 5.2 Corpus correction as experimental quality control

The scenario corpus is part of the measuring instrument. ATS should challenge its own fixtures for physical or numerical feasibility, reachability, inventory consistency, hidden terminal causes, and independence of the property under test. Failed preflight is useful evidence when it prevents an invalid experiment from becoming a false finding.

### 5.3 Adversarial design-space exploration

Once contracts and feasibility checks are stable, ATS can explore boundary neighborhoods, stateful message grammars, metamorphic relations, numerical limits, timeout transitions, and combinations of individually valid operations. Models can propose promising families or criticize explanations, while deterministic expanders produce exact cases and mechanical oracles classify the results. Coverage should be reported by property and mechanism, not inferred from scenario count alone.

### 5.4 Counterexample reduction

A large failing stream is difficult to understand and easy to misattribute. ATS can reduce a candidate to the smallest sequence that preserves the mechanical violation, then re-run it against the same pinned identity. In this case, the explanatory core became a single threshold with values one nanosecond below, exactly equal to, and one nanosecond above it. Reduced counterexamples improve review quality, documentation, and patch precision.

### 5.5 Evidence-bounded patch suggestion

ATS can suggest a patch when the counterexample and source evidence isolate a mechanism. Suggestions should identify the governing contract, the exact predicate or state transition implicated, alternatives when the specification is ambiguous, and tests that would distinguish those alternatives. Here, the evidence supported changing `<=` to `<` only after a human chose inclusive semantics. ATS did not autonomously accept or publish the patch.

### 5.6 Regression design

Every accepted correction should become a permanent regression at the right layers: a focused unit test for the predicate, a request/result contract fixture, a scenario-level expectation, and a retained process-boundary replay where appropriate. Regression identities should bind the target revision and contract version so an old pass cannot be mistaken for evidence about a new build.

### 5.7 Architecture feedback

Campaign evidence can reveal structural improvements even when no additional target defect is accepted. The TCI work motivated explicit target profiles, strict request/result identity binding, a separate child and host envelope, deterministic corpus preflight, one-property scenario isolation, and verified cleanup receipts. More generally, repeated findings can suggest clearer state-machine boundaries, more observable telemetry, narrower adapters, explicit error taxonomies, stronger invariants, or redesigned APIs that make invalid states unrepresentable.

### 5.8 Design-change evaluation

ATS can compare a published baseline and a candidate without erasing either. A proposed change is evaluated by rerunning the minimized reproducer, affected regressions, the broader frozen corpus, and selected non-regression properties. The report should show which behavior changed, which remained invariant, and which conclusions require a new campaign. Program D demonstrates the stronger case: a correction proposed by the same adaptive process that discovered the mechanism was independently reviewed, rebuilt under a new identity, and rejected when its frozen replay failed the effectiveness gates. Human review remains the acceptance gate for material findings and design changes.

## 6. Threats to Validity

In empirical research, *threats to validity* are conditions that could make a result misleading or limit what the evidence can support. They do not mean that the study is invalid. Internal validity asks whether the observed behavior came from the proposed mechanism rather than the experimental apparatus. Construct validity asks whether the chosen scenarios and measurements actually represent the property being discussed. External validity concerns how far the result can generalize beyond the pinned software, host, and workload. Statistical validity concerns what the repetitions and sample sizes justify. Synthetic augmentation and automation validity asks whether synthetic assistance or orchestration could have biased selection, interpretation, or reporting. The following subsections state those boundaries directly.

### 6.1 Internal validity

The bridge, schemas, adapters, corpus, and mechanical oracles could contain correlated defects. The study reduced this risk through closed schemas, explicit semantic predicates, deterministic repetition, source/design comparison, versioned corpus repair, focused probes, and separate published and candidate identities. It did not eliminate the possibility of a shared implementation error.

### 6.2 Construct validity

The experiment operationalized selected ingress, state, trajectory, telemetry, and terminal properties. Passing them does not imply that every important TCI property was tested. The exact-minimum result is a contract discrepancy under the cited design wording; if the product owner intentionally chooses strict-greater semantics, the appropriate correction could instead be to revise the contract. Program D's G3 sweep did not extend beyond 8.0, its G6 sampled-derivative audit was invalid for signed delivered derivatives, and its replay did not perform G7's literal `32*epsilon` continuity comparison. Those gates are reported as indeterminate or structurally supported rather than retrospectively repaired.

### 6.3 External validity

Results apply to the pinned commits, compiler and build identity, Windows production host, registered scenarios, virtual-time harness, and recorded budgets. They do not generalize automatically to another compiler, platform, real-thread scheduling, ROS2 integration, network transport, robot, or physical hardware.

### 6.4 Statistical validity

Three repetitions establish deterministic agreement for this virtual-time workload; they are not a statistical characterization of real-time reliability. No confidence interval for scheduler-sensitive behavior is claimed.

### 6.5 Synthetic augmentation and automation validity

Synthetic assistance can prioritize or explain the wrong evidence. ATS mitigates this by constraining synthetic agents to advisory roles and retaining typed validation, mechanical oracles, deterministic replay, and human finding authority. The case study does not claim that synthetic agents independently verified or accepted a patch. It does show that their bounded reasoning changed the investigative strategy and generated hypotheses that were subsequently tested through conventional evidence.

## 7. Bounded Claims

The retained evidence supports the following claims:

1. ATS executed a pinned TCI virtual-time target through a bounded, identity-checked local process boundary and retained replayable evidence.
2. The first campaign produced deterministic mismatches and separated a real contract/implementation disagreement from defects in the ATS corpus.
3. A below/equal/above probe isolated the equality boundary at `10,000,000 ns`.
4. A separately pinned candidate implementing inclusive-minimum semantics passed eleven registered expectations across 33 constrained production-host launches.
5. A retained admitted-orchestration canary completed one launch and identical replay with verified cleanup.
6. The process generated actionable design feedback: contract clarification, corpus preflight, a narrow patch recommendation, layered regressions, and stronger evidence architecture.
7. Campaign feedback changed subsequent experimental strategy, including corpus repair, counterexample reduction, counterbalanced timing studies, topology-aware controls, and source-informed review.
8. Sixteen qualified source-review jobs over eight pinned components and two perspectives produced 48 candidate hypotheses; those candidates carried no execution, oracle, or finding authority.
9. One source-informed numerical hypothesis was reduced to the supported subnormal boundary issue and retained as conventional source-and-test evidence with focused native regressions.
10. Extended bounded search did not establish the feared escalation of that subnormal edge, but it exposed and quantified a separate estimator/reconstruction over-refusal mechanism with approximately `10^5` gain.
11. A separately identified CEP correction completed a frozen 1,500-request differential replay and was rejected after decisive failures of its two preregistered effectiveness gates.
12. The replay found zero baseline-accepted to patched-refused regressions, but complete safety qualification was not established because G6 remained indeterminate and G7's literal numerical comparison was not executed.

The evidence does **not** support claims of universal TCI correctness, exhaustive defect discovery, certification, autonomous patch acceptance, hard-real-time guarantees, general thread-scheduling safety, ROS2 correctness, network resilience, robot safety, hardware safety, or production deployment of an automatically generated fix.

## 8. Conclusion

The most important result of this case study is not simply that ATS found two unusual boundaries. It is that ATS improved in two materially different ways. It first improved the reliability of its own measuring instrument: ten deterministic mismatches initially looked like target failures, but the evidence showed that most were defects in the experiment. It then improved the intelligence of the investigation itself. Because ATS preserved enough state to understand what kind of problem had been found and had bounded freedom to redesign the next inquiry, it could move beyond the initial campaign rather than merely rerun a repaired corpus. The first improvement gave ATS stronger feasibility and reachability checks and a clearer experimental discipline; the second changed the questions, controls, execution regimes, and source-level mechanisms the campaign examined.

The later campaign demonstrates how that discipline became an intelligent feedback process. ATS expanded from virtual-time contract testing into real-thread operating-profile characterization, challenged apparent effects with counterbalanced and topology-aware controls, and then inspected the pinned design from multiple analytical perspectives. The resulting source-informed hypothesis about lost subnormal acceleration was unexpected, mechanically specific, and testable. It became a supported issue only after conventional source review and native regression evidence confirmed the mechanism.

The final Program D lifecycle is an equally important demonstration. The system investigated whether the exotic numerical edge could be escalated, retained the unresolved result when bounded searches did not establish consequential post-Running behavior, discovered a separate estimator/reconstruction over-refusal mechanism, proposed and repeatedly repaired a correction, and then rejected that correction after a complete frozen replay. The scientific achievement is not that every hypothesis or patch succeeded. It is that the process changed its questions in response to evidence while preserving preregistration, independent review, immutable baselines, and the authority to say no to its own idea.

The corrected virtual-time campaign, real-thread follow-up, bounded source review, and retained canary together demonstrate a path from registered property to observation, hypothesis revision, controlled experiment, isolated execution, mechanical evaluation, evidence retention, replay, and design improvement. Future work should preserve the same separation of authority while extending corrected-bridge numerical before/after testing, longer-duration and cross-platform execution, sanitizers, mutation studies, ROS2 integration, and additional systems under test.

## 9. Future Refinement Directions

The Program D result suggests that the reconstruction-gain problem may require architectural refinement rather than another local correction around the existing quintic path. The failed CEP experiment is useful evidence: it narrows the design space and supplies a frozen comparison baseline for alternatives that reduce dependence on short-interval boundary-derivative estimates.

A follow-on ATS campaign could compare several independently attributable approaches over the same versioned command histories and mechanical oracles:

| Candidate | Intended contribution | Principal tradeoff |
| --- | --- | --- |
| Existing quintic TCI | Preserve the current continuity model and provide the comparison baseline. | Remains sensitive to estimated boundary derivatives under short intervals. |
| Linear or cubic interpolation | Reduce polynomial order and remove one or more derivative-estimation layers. | May introduce velocity or acceleration discontinuities that require explicit evaluation. |
| Timestamp-aware Kalman estimation | Retain a classical interpolator while replacing raw finite differences with a state estimate that accounts for timing. | Adds filter delay, initialization, covariance, and tuning contracts. |
| Explicit jerk-limited planning | Construct motion directly from velocity, acceleration, and jerk limits. | Requires a different planning formulation and a defined response to short or infeasible moves. |
| Constrained spline methods | Use lower-order, locally supported pieces while retaining useful smoothness. | Causal fitting and bounded execution cost require separate qualification. |
| Learned selector or meta-interpolator | Learn which validated deterministic approach performs best in different regions of the operating envelope. | Requires frozen training, validation, adversarial holdout, abstention, and fallback boundaries. |

ATS could serve as the comparative evidence generator. Each candidate would receive the same ordinary, numerical-boundary, timing-jitter, reordering, stale-message, recovery, and dynamic-limit scenarios. Deterministic oracles would evaluate position, velocity, acceleration, jerk, continuity, state behavior, cleanup, and execution time. A method would not be considered better merely because it accepted more commands; feasibility and mechanical constraints would remain authoritative.

The safest learned first step would be a selector rather than a model that directly generates actuator trajectories. The selector could choose among deterministic candidates, while the selected method would still construct the trajectory and the deterministic validator would still decide whether it was admissible. Out-of-distribution inputs, invalid selections, or model abstention would invoke a specified deterministic fallback or explicit refusal.

Only after a selector demonstrated a repeatable advantage on frozen and adversarial holdouts would a later study consider distilling the validated outputs into a learned meta-interpolator. That experiment would remain a new hypothesis, not a presumed replacement for TCI. A simpler classical method could ultimately perform best and would still constitute a successful result.

This direction is proposed research only. It has not been implemented, validated, adopted, or approved for hardware use. Mechanical validation, evidence identity, independent review, human acceptance, and a separately authorized deployment-qualification process would remain mandatory. The expanded concept is retained in `docs/whitepapers/LEARNED_META_INTERPOLATOR_FUTURE_DIRECTION.md`.

## Appendix A. Reproducibility Record

### A.1 Principal identities

| Artifact | Identity |
| --- | --- |
| Published TCI target | v1.0.0, commit `bb3f6e83f5fa74fa743cfc0ea526429bc9d37d87` |
| Initial ATS characterization | commit `755ac558a36d77201b3b2a00c4edbcc5d9637ed2` |
| Initial bridge | SHA-256 `221be637cffb36e5643328672dcc8947844273b722d822a8ef21c72cf950733e` |
| Corrected local TCI candidate | commit `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1` |
| Candidate profile | `tci-virtual-time-v1.0.1-candidate` |
| Candidate profile digest | `2cd390ef2564586aeceb88221333a79bcc138053738e236e7c946eec989b7e7b` |
| Candidate bridge | SHA-256 `30f43620164df633e98d3815b15968d9e237179b79adba81c1a90654b570b35f` |
| Candidate corpus | `tci-virtual-time-corpus-v2-candidate`, version `2.0` |
| Candidate corpus digest | `2333d0b52f181fdbf850fdf60d9684c24c8b7b2813eb70e440da0d2959e3cbc5` |
| M3a canonical integration | `c5ecec05bc862201d3ccffe82a299d054b28ab1c` |
| Corrected real-thread source | `4f3b869c86f6a2b1edea70243027f849c0e5d6d8` |
| Corrected real-thread profile | `tci-real-thread-v1.0.1-corrected` |
| Subnormal-boundary correction ancestor | `cb152de2550786512c793c4862d9eec70783784d` |
| Bounded source-informed review | Source commit `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`; 16 qualified jobs; 48 candidate hypotheses |
| Program D baseline and correction lineage | Immutable TASK-090 through TASK-095 evidence; CEP remained isolated and was not integrated |
| Program D frozen replay | 1,500/1,500 launches; 105 intended recoveries; 888 expected refusals; 506 unchanged acceptances; one refusal-reason migration; zero baseline-accepted to patched-refused regressions |

### A.2 Qualification observations

The candidate qualification command emitted the following canonical summary:

```json
{"clean_production_launches":33,"deterministic_scenarios":11,"exact_expectation_passes":11,"harness_errors":0,"nonempty_sandboxes":0,"residual_processes":0,"residual_profiles":0,"retries":0,"status":"passed","stderr_nonempty":0}
```

The retained admitted-orchestration canary reported one production launch, no retry, exit code zero, empty standard error, schema-valid output, identical replay, and zero residual process, profile, or sandbox state. Its evidence manifest SHA-256 is `ae1233ea2e5648273b247a9edde127a7e43e8e102bf242fb74671dd19262683e`.

### A.3 Maintained repository evidence

- [ATS Field Guide](../ATS_FIELD_GUIDE.md)
- [Operator fixture cards](../operator/FIXTURE_CARDS.md)
- [Reproduction and retained-evidence verification](../operations/REPRODUCTION_GUIDE.md)
- [Adversarial Testing System design](../design/AdversarialTestingSystemDesign.md)
- [M3a release evidence](../operations/M3A_RELEASE_EVIDENCE.md)
- [TCI virtual-time adapter and corpus history](../operations/TCI_ADAPTER_M3.md)
- [TCI process contract](../contracts/tci-process-v1.md)
- [Candidate target profile](../../config/tci/v1.0.1-candidate.json)
- [Candidate corpus manifest](../../catalogs/tci/virtual-time-corpus.v2.v1.0.1-candidate.manifest.json)
- [Minimum-interval boundary example](../../examples/minimum-interval-boundary.json)
- [TCI contract regressions](../../tests/tci/test_contract.py)
- [TCI scenario regressions](../../tests/tci/test_scenarios.py)

### A.4 Reproduction conditions

Reproduction requires the pinned source identities, reviewed build configuration, exact bridge digest, candidate profile and manifest, constrained Windows host prerequisites, and repository test environment described by the maintained operations documents. The native target is not discovered from `PATH`, the registry, a model response, or a case payload. Evidence from a different target commit, executable digest, profile, schema pair, or corpus version is a different experiment and must not be substituted into this record.

## Appendix B. Interpretation Checklist

Before promoting an ATS mismatch as a system finding, reviewers should confirm:

1. target, build, executable, request, result, schema, property, and corpus identities are exact;
2. evidence is complete, mechanically evaluable, and replayable;
3. the scenario isolates one property and satisfies independent numerical and state preconditions;
4. the observed behavior is reproducible under the declared evidence class;
5. a reduced counterexample preserves the violation;
6. the governing contract is explicit, or ambiguity is routed to a human;
7. alternative explanations include corpus, adapter, oracle, and harness defects;
8. a proposed patch is evaluated against focused regressions and the frozen broader corpus; and
9. acceptance, publication, and any expansion toward real-time or hardware testing remain explicit human decisions.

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
