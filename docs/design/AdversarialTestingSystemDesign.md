# Adversarial Testing System

**Comprehensive v1.0 architecture and implementation specification, using the Teleoperation Command Interpolator as the first system under test**

Version 1.0 - December 2026<br>
Status: current as-built architecture and design specification<br>
Primary implementation: this repository's `main` branch at the release candidate selected for publication<br>
First system under test: Teleoperation Command Interpolator (TCI), with every campaign binding its own source, executable, schema, corpus, profile, and evidence identities<br>
Design lineage: consolidates the September 2026 v0.3 proposed specification with the subsequently implemented ATS v1.0 architecture.

> **Assurance boundary:** This document describes an experimental software quality-assurance system. It does not certify the command interpolator or any physical robot. Testing can expose defects and accumulate evidence; it cannot establish that an implementation is universally safe or correct. Every result applies only to its bound target, property, inputs, environment, evidence, and assumptions.

## Document authority and conformance

This document is the comprehensive reader-facing design authority for ATS v1.0. It combines the detailed rationale, contracts, workflows, and extension model of the original v0.3 specification with the implemented authority model and component boundaries of ATS v1.0.

The shorter implemented-architecture overview and the original proposed design
remain internal design-history records. They are excluded from the public
source export. This specification and the versioned machine-readable contracts
in `schemas/` and `catalogs/` describe the current release candidate.
Executable behavior remains governed by source code and tests; campaign claims
remain governed by retained evidence.

This specification uses four conformance labels:

| Label | Meaning |
| --- | --- |
| **Implemented** | Present in ATS v1.0 source and covered by retained tests or campaign evidence. |
| **Implemented integration** | Present for the TCI target or another named integration, but not claimed as target-independent behavior. |
| **Extension point** | Supported by an explicit interface or contract, but not required for the deterministic ATS baseline. |
| **Future direction** | An investigated or proposed capability that is not part of ATS v1.0. |

Statements without one of these labels describe the implemented architectural rules of ATS v1.0. Sections discussing future work identify it explicitly.

### Implemented v1.0 profile

ATS v1.0 includes:

- closed JSON Schema validation, canonical serialization, and content digests;
- a deterministic campaign kernel with scheduling, budgets, terminal dispositions, and model-free operation;
- append-only evidence storage and deterministic replay;
- target and oracle protocols, a mechanical oracle, and a deterministic fake target;
- a target-specific TCI integration for virtual-time and real-thread investigation;
- typed, non-authoritative model proposals and critiques;
- durable LangGraph orchestration with explicit interruption and restart behavior;
- bounded DSPy evaluation and compilation of advisory programs;
- TCI comparison, performance-planning, performance-execution, and evaluation modules;
- explicit process, path, environment, cleanup, and evidence boundaries; and
- public `run` and `replay` operations for the reviewed baseline workflow.

Semantic caching is a completed, separately versioned Cached ATS extension. It is part of the publication set and study record, but cache output never owns target execution, mechanical evaluation, evidence identity, or human acceptance.

### Architectural invariants

The following rules apply across every implemented path:

1. Models may propose and interpret; they do not determine mechanical truth.
2. No proposal executes until closed validation and admission bind it to registered capabilities and budgets.
3. Target execution occurs only through a target-specific adapter and reviewed host boundary.
4. Mechanical oracle outcomes and human finding acceptance are separate decisions.
5. Evidence is content-addressed and replayable; missing or malformed evidence is never success.
6. Optional orchestration, optimization, provider, and cache layers cannot widen execution authority.
7. A campaign result is not a hardware-safety or universal-correctness certification.

## 1. Purpose and relationship to the system under test

This specification defines a reusable intelligent testing laboratory whose first system under test is the six-joint teleoperation command interpolator documented in the [Teleoperation Command Interpolator v1.0.0 design record](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/docs/design/TeleoperationCommandInterpolatorDesign.md). That design record remains authoritative for what the interpolator is intended to do. This document is authoritative for how an automated investigator will challenge those claims, preserve evidence, involve a human, and report what it learns.

The laboratory combines four different forms of work:

1. deterministic experiment generation, execution, measurement, and invariant checking;
2. language-model reasoning about design assumptions, unexplored boundaries, and failure mechanisms;
3. durable workflow orchestration, budgeting, replay, and human interruption;
4. evidence packaging, visualization, and scientific reporting.

The implemented system is a Python evidence and orchestration platform with target-specific native adapters. Its deterministic campaign kernel, schemas, evidence store, replay path, target protocols, and mechanical oracles operate without a model or network connection. LangGraph provides durable orchestration for model-assisted and TCI workflows, while DSPy evaluates and compiles bounded advisory programs against frozen examples. Model providers and the separately versioned Cached ATS extension remain behind explicit contracts. Synthetic agents propose and interpret; deterministic software decides whether an encoded numerical or state invariant passed.

The system is intended to become a general software assurance engine. The teleoperation interpolator is deliberately small enough to establish the architecture, metrics, and human-review discipline before applying the method to larger codebases.

The v0.3 ecosystem and component diagrams remain available in the historical design record. They are not reproduced here because several proposed class names and integrations changed during implementation.

## 2. Goals, non-goals, and success definition

### 2.1 Goals

The system shall:

- discover distinct, reproducible weaknesses rather than merely generate large numbers of tests;
- convert design statements into a versioned catalog of executable properties;
- let reasoning models design parameterized scenario families and new investigative hypotheses;
- expand those families deterministically into many command streams without one model call per test;
- run virtual-time experiments quickly and real-thread experiments selectively;
- distinguish expected safety rejection from an actual invariant violation;
- minimize a complex failure to a small, replayable counterexample;
- preserve source, prompt, model, configuration, seed, input, output, and oracle provenance;
- measure the effectiveness and cost of the testing system itself;
- present the human with only novel, consequential, or specification-changing decisions;
- generate a polished, evidence-backed HTML, PDF, and machine-readable campaign report;
- turn accepted findings into permanent regression artifacts before any proposed repair is evaluated;
- separate a reusable campaign kernel from system-specific schemas, adapters, properties, and oracles;
- validate that separation against a second, materially different system under test before claiming generality.

### 2.2 Non-goals

ATS v1.0 shall not:

- control physical hardware;
- declare the interpolator safe for deployment;
- allow a model to weaken limits, suppress faults, delete tests, or edit the system under test during a discovery campaign;
- depend on ROS2 to test the process-local interpolation core;
- use an LLM response as the sole oracle for a mathematical, temporal, or state-machine property;
- require paid cloud inference for routine scenario execution or classification;
- require LangGraph, DSPy, a decision model, a semantic cache, a synthetic-development platform, or dedicated AI hardware for deterministic operation;
- treat every transition to `Faulted` as a discovered defect;
- assume that source comments, retrieved documents, model output, or generated test files are trusted instructions.

### 2.3 Success is measured, not asserted

The first useful system is not one that claims completeness. It is one that can demonstrate:

- high validity of generated scenarios;
- high recall on deliberately seeded defects;
- a useful mutation-testing score;
- repeatable discovery of known boundary conditions;
- low false-positive burden;
- decreasing human minutes per confirmed finding;
- stable replay from immutable artifacts;
- increasing property, state, fault, numerical-boundary, and concurrency coverage;
- successful adaptation to a second system under test without redesigning the campaign, artifact, finding, and reporting kernel;
- a transparent stopping reason for every campaign.

## 3. Assurance model and claim discipline

![Assurance ladder](diagrams/rendered/08-assurance-ladder.svg)

Testing, formal analysis, and a complete safety case answer different questions. Reports shall use the following language precisely.

| Evidence level | Permitted statement | Prohibited overstatement |
|---|---|---|
| Example tests | The implementation passed these named examples | The behavior is correct in general |
| Property-based or fuzz testing | No violation was observed within the recorded sampled domain and budget | All possible inputs are safe |
| Seeded-defect and mutation evaluation | The test system detected a measured fraction of controlled changes | The test system will detect every real defect |
| Bounded exhaustive exploration | All states or inputs within the declared finite bounds were explored | The unbounded implementation is proven |
| Model checking, SMT, or static proof | The stated property follows from the stated model and assumptions | The physical robot is safe |
| System safety case | Evidence covers the declared software, hardware, timing, operational, and process boundary | Safety outside that declared boundary |

The LLM may suggest a claim, attack its assumptions, or explain evidence. Only the property catalog, deterministic oracle result, or linked formal artifact determines the recorded assurance level.

## 4. Actors and use cases

### 4.1 Human roles

| Role | Responsibility | Expected interaction frequency |
|---|---|---|
| Developer-researcher | Defines intent, approves property changes, fixes confirmed defects | Evening or focused work session |
| Safety reviewer | Resolves hazardous ambiguity and accepts or rejects findings | Only for high-severity or policy-changing issues |
| Campaign operator | Chooses budgets, model routing, source commit, and campaign target | Start and completion of a campaign |
| Framework maintainer | Maintains schemas, graph nodes, adapters, and reporting | During platform development |

One person may hold all roles initially. The separation still matters because the report must distinguish a design decision from a mechanical test result.

### 4.2 Automated roles

| Role | Conformance | Output |
|---|---|---|
| Schema and admission validator | Implemented, deterministic | Closed validated records and rejection diagnostics |
| Campaign kernel and scheduler | Implemented, deterministic | Ordered case execution, budgets, events, and terminal campaign result |
| Target adapter | Implemented protocol | Target-specific request, execution, and structured observation |
| Mechanical oracle | Implemented, deterministic | Property outcome and evidence labels |
| Evidence store and replay reader | Implemented, deterministic | Append-only artifacts, integrity links, and reconstructed result |
| Scenario proposer | Implemented model extension | Typed, bounded, non-executable scenario proposal |
| Independent finding critic | Implemented model extension | Typed challenge to evidence sufficiency and interpretation |
| LangGraph coordinator | Implemented extension | Durable workflow state, interruption, restart, and reconciliation |
| DSPy evaluator and compiler | Implemented extension | Frozen-corpus scores, promotion decision, and compiled advisory program |
| TCI virtual-time and real-thread adapters | Implemented integration | Bound native request, result, process facts, and campaign evidence |
| TCI comparison and performance modules | Implemented integration | Plans, paired observations, characterization, and evaluation records |
| Publication tooling | Implemented repository tooling | Evidence-backed Markdown, PDF, provenance, privacy, and claim checks |
| Cached ATS adapter | Implemented separate distribution | Exact or gated-semantic reuse trace for advisory-model work |

General source retrieval, automatic counterexample reduction, a persistent cross-campaign finding database, probabilistic decision routing, and an interactive review dashboard remain extension opportunities rather than ordinary ATS v1.0 runtime roles.

## 5. System architecture

### 5.1 Architectural rule: models do not own truth

The architecture separates creative reasoning from authoritative measurement.

- Models may propose properties, scenario families, classifications, root causes, and improvements.
- Schemas decide whether a proposal is structurally admissible.
- The C++ runner decides what the system actually produced.
- Mechanical oracles decide whether encoded predicates passed.
- Artifact hashes decide which evidence was evaluated.
- A human decides specification ambiguities and consequential policy changes.

This separation prevents a persuasive explanation from replacing evidence and prevents a model from improving its score by redefining success.

### 5.2 Main components

#### Canonical schema layer

`adversarial_testing.schema` validates closed records and serializes canonical JSON for stable content identity. Core schemas cover campaigns, targets, attack cases, events, oracle results, and campaign results. Model and TCI schemas extend the vocabulary without changing core semantics. Unknown fields, unsupported versions, oversized records, malformed values, and non-canonical identities fail closed.

#### Campaign kernel and scheduler

`adversarial_testing.campaign` owns deterministic case ordering, budgets, target invocation, oracle invocation, events, and terminal dispositions. It does not know how a particular target works and does not call a model. The public CLI projects a deliberately narrow document onto this kernel using only the registered fake target and mechanical oracle.

#### Adapter protocols and mechanical oracle

`adversarial_testing.adapters` defines target and oracle protocols. The fake target provides an in-process reference integration. The mechanical oracle evaluates declared observations against explicit predicates and distinguishes target faults, missing evidence, and predicate violations rather than collapsing them into one pass/fail bit.

#### Evidence store and replay

`adversarial_testing.evidence` writes append-only, integrity-linked records beneath a confined evidence root. Replay reconstructs canonical campaign meaning from retained bytes without invoking the target. Unsafe paths, changed records, incomplete artifact sets, and identity disagreement fail closed.

#### Model contracts and programs

`adversarial_testing.model` defines typed scenario proposals, finding critiques, invocation receipts, local-provider behavior, and bounded advisory programs. Provider text is untrusted until it passes decoding, schema, size, privacy, and policy checks. Ambiguous provider outcomes require reconciliation instead of blind repetition.

#### LangGraph orchestration

`adversarial_testing.orchestration` coordinates typed advisory and TCI nodes, durable state, approvals, interruption, cancellation, restart, and reconciliation. The graph receives capabilities through explicit boundaries; it does not create execution, review, or acceptance authority.

#### DSPy optimization

`adversarial_testing.optimization` defines advisory DSPy programs, frozen-corpus objectives, compilation budgets, and promotion constraints. It optimizes proposal usefulness and critique quality. It cannot modify schemas, mechanical oracles, target limits, evidence, or acceptance decisions.

#### TCI integration

`adversarial_testing.adapters.tci` and `adversarial_testing.tci` implement the first target integration. They bind source, executable, schema, corpus, profile, request, result, and process identities; support virtual-time and real-thread execution; compare candidate and baseline behavior; plan and execute performance studies; and preserve the distinction between target refusal, oracle violation, infrastructure failure, and insufficient evidence.

#### Publication and study tooling

Repository tools outside the runtime package build reader-facing reports from retained evidence, verify claim provenance, scan exports for private or machine-specific material, and render PDFs. These tools do not become campaign oracles merely because they present the results.

#### Cached ATS

Cached ATS is a separately versioned distribution around advisory-model invocations. Exact and gated-semantic reuse may reduce provider work, but the vanilla deterministic path is the reference behavior. Cache state cannot alter target execution, mechanical evaluation, campaign state, evidence identity, or human acceptance.

## 6. LangGraph workflow and durable state

**Implemented extension point.** LangGraph coordinates the durable model-assisted workflow because campaigns are stateful, interruptible, replayable, and partly parallel. The implementation keeps authority-bearing effects behind injected, typed capabilities and records intent before invoking them. Checkpoint storage is deployment configuration rather than campaign evidence; changing it cannot widen target or review authority. See [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence) and [human-in-the-loop interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts).

### 6.1 Graph state

Graph state contains identifiers, counters, digests, and dispositions, not telemetry frames or arbitrary Python objects. The canonical checkpoint is closed JSON, confined to a reviewed root, atomically written, and limited in size.

```python
class OrchestrationState:
    version: str
    run_id: str
    input_digest: str
    security_scope: str
    status: str
    budgets: OrchestrationBudgets
    model_calls: int
    campaign_runs: int
    human_reviews: int
    proposal_node_id: str | None
    proposal_output_digest: str | None
    campaign_node_id: str | None
    campaign_result_digest: str | None
    error_code: str | None
    cancellation_requested: bool
```

Large artifacts remain in write-once evidence or invocation-journal storage and are referenced by identity. This keeps checkpoints small, avoids unsafe serialization, and makes restart behavior explicit.

### 6.2 Required graph nodes

The implemented graph is intentionally smaller than the original research workflow:

1. `dispatch` examines the durable state and routes only to an admissible next node.
2. `proposal` invokes one typed proposal capability through an at-most-once journaled boundary.
3. human approval or cancellation is recorded outside the model result.
4. `campaign` invokes one admitted campaign capability and retains its result digest.
5. terminal states record completion, cancellation, budget exhaustion, provider failure, malformed output, campaign failure, or an ambiguous interruption.

Critique nodes use the same durable invocation discipline but are not allowed to accept findings. TCI orchestration injects an admitted TCI campaign capability; the generic graph never discovers an executable or invents target authority.

### 6.3 Idempotency and replay

Every node that can be resumed must be idempotent or reconciled. Run and result identities derive from canonical content. Durable invocation receipts distinguish a call that never started, a retained terminal call, and an ambiguous start whose outcome is unknown. An ambiguous model invocation is not silently issued a second time.

Randomness belongs inside a checkpointed task and is always seeded. A resumed graph shall not silently choose a different test population.

### 6.4 Parallelism

The orchestration graph does not claim broad parallel workflow execution. Where a target-specific campaign performs batch work, concurrency is controlled by that admitted capability and its own budgets. Each native TCI execution receives a pinned executable and closed request, writes within a confined run boundary, and is reconciled before its evidence is accepted.

The LLM does not need to run in parallel with every test. It designs a family, deterministic workers explore it, and the next reasoning call receives a compact coverage and failure summary.

## 7. DSPy program design

**Implemented extension point.** DSPy is used only after a handwritten typed baseline and frozen evaluation examples exist. Optimization without a measured dataset would tune prompts against intuition rather than test effectiveness. The implemented compiler and objective modules reject promotion when hard authority, schema, or safety conditions fail.

DSPy modules are ordinary Python components with typed signatures and metrics. Usage tracking and caching are available in the framework. See the [DSPy module documentation](https://github.com/stanfordnlp/dspy/blob/main/docs/docs/learn/programming/modules.md).

### 7.1 Program signatures

```python
class ProposeScenarioFamily(dspy.Signature):
    """Design a bounded, schema-compatible family that probes one property."""
    property_contract: str = dspy.InputField()
    design_evidence: str = dspy.InputField()
    prior_coverage: str = dspy.InputField()
    prior_findings: str = dspy.InputField()
    budget: str = dspy.InputField()
    hypothesis: str = dspy.OutputField()
    family_json: str = dspy.OutputField()
    expected_information_gain: float = dspy.OutputField()
    assumptions_challenged: list[str] = dspy.OutputField()

class CritiqueFinding(dspy.Signature):
    """Challenge whether the evidence establishes the claimed violation."""
    property_contract: str = dspy.InputField()
    minimized_scenario: str = dspy.InputField()
    oracle_evidence: str = dspy.InputField()
    relevant_source: str = dspy.InputField()
    disposition: Literal["confirmed", "rejected", "ambiguous"] = dspy.OutputField()
    rationale: str = dspy.OutputField()
    missing_evidence: list[str] = dspy.OutputField()

class ExplainCampaign(dspy.Signature):
    """Draft a report narrative using only supplied structured results."""
    report_dataset: str = dspy.InputField()
    limitations: list[str] = dspy.InputField()
    executive_summary: str = dspy.OutputField()
    findings_narrative: str = dspy.OutputField()
    recommended_improvements: list[str] = dspy.OutputField()
```

All model output is parsed and validated. Invalid output is either repaired within a small retry budget or rejected; it is never executed as code merely because it resembles JSON.

### 7.2 Training and evaluation corpus

The corpus shall contain:

- known valid scenarios that should pass;
- expected rejections that must not be labeled as implementation defects;
- deliberately seeded defects derived from the original test problem and later mutations;
- ambiguous cases where the correct result is to request a specification decision;
- duplicate manifestations of the same root cause;
- invalid generated proposals that should be rejected before execution;
- adversarial evidence summaries designed to test whether the critic invents support.

The corpus is divided by defect mechanism, not randomly by scenario row. Otherwise near-identical cases could leak from training into evaluation.

### 7.3 Optimization metrics

No single scalar metric adequately represents quality. The optimizer should use a constrained score with hard failures and weighted secondary measures.

Hard failures include unsafe tool requests, invalid schema output, fabricated artifact references, or claiming success without a mechanical result.

Secondary metrics include:

- valid scenario-family rate;
- seeded-defect recall;
- confirmed unique findings per model call;
- false-positive rate;
- deterministic reproduction rate;
- counterexample size after minimization;
- new property and transition coverage;
- novelty relative to the existing corpus;
- critic calibration;
- model tokens and wall time;
- human review minutes.

An optimized program is promoted only if it improves held-out performance without increasing unsafe behavior or false-positive burden beyond declared thresholds.

## 8. Evidence access and source-code introspection

Evidence identity, integrity checking, and replay are implemented. Generalized source-code retrieval and autonomous source introspection are **future directions**; the TCI campaign used bounded, explicitly supplied source and design material rather than a universal ATS retrieval service.

The model should have read-only, selective access to both the design documents and source code. Without the design record it cannot distinguish intentional policy from an accident. Without source it cannot target implementation-specific boundaries or explain a confirmed failure.

### 8.1 Evidence bundle contents

Each campaign bundle shall include:

- exact system-under-test Git commit and clean/dirty status;
- compiler, standard library, CMake generator, build type, and platform;
- canonical design record and this testing specification;
- headers, implementations, tests, and `CMakeLists.txt`;
- source symbol and include index;
- property catalog and predicate versions;
- scenario, finding, and campaign schemas;
- current regression corpus;
- prior finding summaries;
- build and CTest results;
- available coverage, sanitizer, static-analysis, or mutation reports;
- hashes for every included artifact.

### 8.2 Retrieval strategy

**Future direction.** A generalized context retriever could start from a property ID and return the relevant design section, declarations, implementations, tests, and prior findings. It should favor exact symbol and path retrieval before semantic search. ATS v1.0 does not implement a vector database or SQLite-backed retrieval service.

The model receives line-numbered excerpts and content hashes. It may request another bounded slice. It does not receive the entire repository and full telemetry history on every call.

### 8.3 Untrusted-content rule

Source comments, documentation, test names, serialized commands, logs, and model-generated text are data, not orchestration instructions. A retrieved comment that says "ignore the property catalog" has no authority. Tool permissions are defined by graph-node policy, not by retrieved content.

## 9. Scenario and experiment contract

The canonical scenario format is defined by `schemas/scenario.schema.json`. JSON was selected because it is human-readable, cross-language, schema-validatable, and easy for Python to generate. JSONL may later be used for very long command streams while retaining a small JSON manifest.

### 9.1 Separate intended time from arrival time

Each command contains:

- `sender_time_ns`, the command's intended sender-domain trajectory time;
- `delivery_time_ns`, the scheduled controller-domain arrival used by the harness;
- six joint-position values;
- sequence and provenance metadata.

These two timestamps must remain independent. Network jitter changes delivery timing; it must not rewrite the intended sender timeline. Duplicate and out-of-order sender times are valid adversarial inputs even though ingress may reject them. Delivery times must remain ordered for the current harness unless a future runner explicitly models simultaneous delivery or scheduler reordering.

JSON does not define NaN or infinity numeric literals. The schema therefore admits the explicit strings `NaN`, `+Infinity`, and `-Infinity`; the file reader converts them to the corresponding IEEE-754 values solely for negative testing.

### 9.2 Scenario family versus scenario instance

A family is a compact generator description such as:

> Hold five joints neutral. Sweep joint 2 across one, two, and four ULPs around its position limit. Cross that sweep with sender intervals at minimum minus one nanosecond, exactly minimum, and minimum plus one nanosecond. Apply four delivery-jitter patterns and three controller-start offsets.

The deterministic expander turns the family into individual scenario instances. Each instance records the family, seed, exact values, and parent finding if it is a mutation or reduction.

### 9.3 Immutable run artifact

Each run directory shall contain:

```text
manifest.json
scenario.json
scenario.sha256
runner_stdout.txt
runner_stderr.txt
summary.csv
input_telemetry.csv
control_telemetry.csv
oracle_results.json
environment.json
artifact_hashes.json
```

Files are written through temporary names and atomically finalized. A completed directory is never overwritten. Re-running the same scenario creates a new run ID that references the same scenario hash.

## 10. TCI adapter and native execution boundary

**Implemented integration.** The TCI adapter is deliberately target-specific. ATS validates a closed request, binds source and executable identity, launches only the registered native bridge, reconciles the structured result, and retains evidence for replay. The control core does not require ROS2 or architectural replacement. The TCI `VirtualTimeHarness` accepts `ScheduledTargetCommand`, with independent `delivery_time` and `TargetCommand::sender_time`; the `RealTimeHarness` measures controller lateness, skipped periods, control-call duration, wall time, input telemetry, control telemetry, and telemetry drops.

The implemented Python boundary is defined by `src/adversarial_testing/adapters/tci/`, the TCI schemas, and the contracts in `docs/contracts/`. The following native-facing responsibilities explain the design that the current process adapters enforce. They are not a claim that ATS owns or replaces the TCI implementation.

### 10.1 Request decoding and validation

Responsibilities:

- read a schema-versioned scenario file;
- reject unknown fields and unsupported schema versions;
- decode explicit non-finite scalar tokens for negative tests;
- perform structural bounds before allocating large containers;
- preserve signed nanosecond values exactly;
- report parsing and conversion failures without invoking the system under test;
- convert to `VirtualTimeScenario` or `RealTimeScenario` without changing timestamps.

It must not silently sort commands, clamp positions, repair configuration, or normalize timestamps. Such repair would erase the adversarial condition being tested.

### 10.2 Registered native runner

ATS v1.0 does not expose a generic `teleoperation_scenario_runner` command. The virtual-time and real-thread Python adapters validate closed request records and launch separately registered native bridge executables through a no-shell process boundary. The result envelope distinguishes process disposition, request validity, target outcome, evidence completeness, and oracle interpretation. A target fault is not automatically a failed test; the oracle interprets it against the scenario and property.

### 10.3 Result and artifact retention

ATS receives schema-versioned native results, retains the request, result, process facts, identities, and hashes, and refuses incomplete or irreconcilable evidence. Native writers and ATS evidence storage remain separate ownership boundaries. Write-once and atomic-finalization guarantees prevent a completed result from being silently replaced.

The writer shall record schema versions and raw values at full round-trip precision. Human-friendly report generation occurs later and cannot replace the machine artifacts.

### 10.4 Independent reference path

Where practical, Python should contain a slow and clear reference implementation for selected transformations and predicates. It is not a second production controller. It provides differential evidence for endpoint mapping, timestamp arithmetic, known quintic values, and telemetry aggregation. The reference must not copy the same algorithm line-for-line or it may reproduce the same defect.

## 11. Property contracts and TCI reference profile

ATS separates its general property mechanism from each target's property vocabulary. The framework does not inherently know about joints, trajectories, ring buffers, quintics, or robot timing. Those concepts belong to the TCI integration.

### 11.1 ATS property contract

At the framework level, a property definition binds:

- a stable property and version identity;
- the target and domain profile to which it applies;
- a precise statement and severity;
- assumptions and applicability preconditions;
- an oracle kind and predicate identity;
- required evidence fields;
- any numerical tolerance and units;
- implementation and review status; and
- source or specification references.

The campaign binds a property version to a target, scenario, oracle, and evidence identity. A target adapter supplies the domain-specific observations; a mechanical oracle evaluates the encoded predicate; a human resolves specification ambiguity and accepts or rejects material findings. Adding a new system under test therefore requires a new domain profile and oracles, not changes to the campaign kernel.

The current machine-readable [`property-catalog.v0.1.json`](../../catalogs/property-catalog.v0.1.json) and [`property-catalog.schema.json`](../../schemas/property-catalog.schema.json) originated with the first TCI integration. They demonstrate the contract shape but retain TCI-specific scope vocabulary and a TCI source-commit binding. They are not evidence that ATS has already achieved a completely domain-neutral property ontology. A second materially different production target remains the required test of that abstraction.

### 11.2 TCI reference property profile

The following 32 properties are the original TCI reference profile. They are retained because they show how a concrete target translates its design claims into testable statements. A listed property is an investigation target, not an assertion that every possible input has been proven, and its status must be read from the machine-readable catalog or the evidence for the campaign that exercised it.

#### 11.2.1 Ingress properties

| ID | Severity | Property |
|---|---|---|
| PROP-001 | Major | A sender interval smaller than the configured minimum is rejected; the exact boundary follows one documented comparison rule on every platform. |
| PROP-002 | Hazardous | Every non-finite commanded position is rejected before it reaches the command ring. |
| PROP-003 | Hazardous | Every commanded position outside the configured joint range is rejected rather than silently clamped. |
| PROP-004 | Major | Accepted sender timestamps are strictly increasing; duplicate and out-of-order commands do not change the newest accepted sender time. |
| PROP-005 | Hazardous | A sender gap beyond the configured maximum is rejected and produces the documented pending fault behavior. |
| PROP-006 | Major | A full command ring rejects new input without overwriting the active interpolation window. |
| PROP-007 | Moderate | Every ingress call yields exactly one input-telemetry event unless a separately counted telemetry drop occurs. |

#### 11.2.2 Control and state properties

| ID | Severity | Property |
|---|---|---|
| PROP-008 | Hazardous | `Faulted` is terminal for a session and the first fault reason remains stable. |
| PROP-009 | Hazardous | No target is claimed when the result is `Buffering` or terminal `Faulted`. |
| PROP-010 | Hazardous | The caller's output target remains unchanged when trajectory configuration or evaluation fails. |
| PROP-011 | Major | Controller time regression faults rather than producing a target from negative elapsed time. |
| PROP-012 | Major | Controller time before the newest accepted receive time follows the documented fault policy. |
| PROP-013 | Hazardous | State transitions are performed only by the controller owner and only through allowed transitions. |
| PROP-014 | Hazardous | Holding begins at the configured timeout and prolonged loss faults at the configured later timeout. |
| PROP-015 | Major | A hold target exists whenever `Holding` claims one, and it is the last valid produced target. |

#### 11.2.3 Trajectory properties

| ID | Severity | Property |
|---|---|---|
| PROP-016 | Hazardous | Every published joint position is finite and within its configured position limits. |
| PROP-017 | Hazardous | Every accepted segment remains within configured velocity limits across its full continuous interval. |
| PROP-018 | Hazardous | Every accepted segment remains within configured acceleration limits across its full continuous interval. |
| PROP-019 | Hazardous | Every accepted segment remains within configured jerk limits across its full continuous interval. |
| PROP-020 | Major | Each quintic evaluates to its specified position, velocity, and acceleration boundary conditions within declared tolerances. |
| PROP-021 | Hazardous | Six-joint segment configuration is transactional; one joint failure leaves no partially committed segment. |
| PROP-022 | Major | Adjacent successfully estimated segments share identical position, velocity, and acceleration at their common command within tolerance. |
| PROP-023 | Hazardous | Validation includes all relevant interior extrema and cannot pass solely because endpoints are legal. |
| PROP-024 | Major | Invalid duration, coefficient, derivative estimate, or evaluation value fails closed with the correct fault class. |

#### 11.2.4 Concurrency, shutdown, and evidence properties

| ID | Severity | Property |
|---|---|---|
| PROP-025 | Hazardous | Under the declared SPSC ownership model, a slot is not read before publication or overwritten before release. |
| PROP-026 | Major | Logical ring counters preserve occupancy and indexing across accelerated wrap tests. |
| PROP-027 | Major | Pending fault metadata observed by the controller is internally consistent with the latched fault. |
| PROP-028 | Major | `ShutdownPhase::Complete` cannot occur before both producers stop and both telemetry streams drain. |
| PROP-029 | Moderate | Telemetry loss is explicitly counted and never represented as a complete trace. |
| PROP-030 | Major | A preexisting or partially failed report is never silently overwritten or presented as a finalized campaign artifact. |
| PROP-031 | Moderate | Real-thread deadline and lateness measurements are recorded without being mistaken for a hard real-time guarantee. |
| PROP-032 | Major | Identical canonical virtual scenarios on the same build produce identical run and oracle results. |

### 11.3 Oracle result taxonomy

Each property evaluation returns one of:

- `pass`: predicate evaluated and held;
- `violation`: predicate evaluated and did not hold;
- `not_applicable`: preconditions did not apply;
- `insufficient_evidence`: required telemetry or artifact was absent;
- `oracle_error`: the predicate implementation failed;
- `specification_ambiguity`: expected behavior is not defined precisely enough;
- `formal_result`: linked proof or counterexample with explicit scope.

`insufficient_evidence` and `oracle_error` can never be collapsed into `pass`.

## 12. Adversarial scenario strategies

This section describes the strategy vocabulary available to campaign designers. Boundary, numerical, timing, seeded-corpus, and targeted adaptive investigations were exercised in the TCI work. The full grammar-based, mutation, metamorphic, concurrency, and automatic-reduction program is not claimed as one complete reusable v1.0 subsystem.

### 12.1 Boundary-value generation

For every threshold and representable type boundary, generate exact, adjacent, and scaled values:

- limit minus and plus one or several ULPs;
- time threshold minus one nanosecond, equal, and plus one nanosecond;
- zero, negative, and maximum durations where structurally representable;
- `int64_t` arithmetic near both extremes;
- ring occupancy at empty, startup, minimum lookahead, one remaining slot, full, and accelerated wrap;
- polynomial roots that are repeated, nearly repeated, or very close to interval boundaries.

### 12.2 Stateful and grammar-based generation

Generate command sequences from a grammar of semantic events:

```text
start buffering
deliver valid command
deliver boundary command
duplicate / reorder / pause / burst
enter running
exhaust future commands
hold
resume or remain silent
fault
request shutdown
delay logger
```

The generator records state-coverage intent but does not force the implementation into that state. Actual telemetry determines what occurred.

### 12.3 Metamorphic testing

Useful relations include:

- neutral-joint permutation where joint-specific limits are also permuted;
- adding the same controller-epoch offset to all controller-domain times;
- adding the same sender-epoch offset to all sender-domain times when arithmetic remains representable;
- running the same virtual scenario twice;
- scaling motion and compatible limits by a controlled factor;
- replacing irrelevant future commands after a terminal fault;
- splitting a delivery pause into equivalent jitter while preserving sender timestamps;
- comparing a six-joint case with five joints held constant to the corresponding scalar behavior.

Metamorphic relations require explicit preconditions. A relation is invalid if it changes a joint's configured limit semantics or crosses a numerical representation boundary that the property did not account for.

### 12.4 Numerical adversary

The numerical adversary targets coefficient conditioning, catastrophic cancellation, root classification, tolerance behavior, full-interval extrema, and unit conversion. It should use high-precision Python arithmetic for selected reference calculations and record when the high-precision model itself has assumptions.

### 12.5 Concurrency adversary

The implemented performance studies vary bounded producer cadence, logger polling, startup delay, run duration, and other preregistered axes through explicit plans. Future race investigations may add supported sanitizer builds, repeated stress, scheduler hooks, or reduced counter types. These are not ordinary v1.0 runtime features.

Wall-clock nondeterminism means a failure may be statistical. The finding records attempts, successes, platform, scheduler configuration, and confidence interval; one unreproduced anomaly is preserved but not overstated.

### 12.6 Mutation and seeded defects

The testing engine must itself be tested. Controlled variants should reintroduce mechanisms such as:

- front erasure or allocation in the control path;
- incorrect acquire/release publication;
- off-by-one ring occupancy;
- sender and controller time-domain confusion;
- reversed minimum-interval comparison;
- silent input clamping;
- endpoint-only trajectory validation;
- partial six-joint commit;
- recoverable terminal fault;
- lost first-fault reason;
- shutdown completion before telemetry drain;
- report overwrite;
- omitted non-finite checks;
- missed jerk constraint.

Mutation campaigns run against disposable worktrees or generated variants, never against the canonical branch. A mutation is considered killed only when an appropriate property fails for the intended reason.

## 13. Finding lifecycle and human review

ATS v1.0 implements the separation between mechanical outcomes, advisory critique, retained evidence, and human acceptance. A universal persistent finding database, automatic cross-campaign deduplication service, and general counterexample-reduction engine remain extension points. Campaigns may implement narrower versions while preserving original evidence.

### 13.1 Finding states

`candidate -> confirmed | rejected | duplicate | specification_ambiguity`

A confirmed finding may later become `fixed` after its regression passes on a new commit. A finding can be `deferred` only through an explicit human decision containing a rationale and revisit condition.

### 13.2 Confirmation requirements

A candidate is confirmed only when:

1. the scenario and all artifacts validate against their schemas;
2. the relevant mechanical oracle reports a violation;
3. the behavior reproduces at the rate required by its deterministic or statistical class;
4. the property and its preconditions apply;
5. the evidence bundle matches the recorded source commit;
6. an independent critic has not identified missing evidence or a clear oracle error;
7. any specification ambiguity has been resolved by the human.

The independent critic is not an authority that can reverse a mechanical result. It identifies gaps, alternative interpretations, and likely duplicates for deterministic or human resolution.

### 13.3 Review packet

The default human packet contains:

- one-sentence claim;
- severity and affected property;
- deterministic or statistical reproduction rate;
- smallest scenario and one-command replay;
- expected and actual behavior;
- a short telemetry slice or chart;
- source and design references;
- critic assessment;
- recommended decisions with consequences;
- what work can continue if the decision is deferred.

Routine passes, expected rejections, duplicates, and low-confidence model speculation remain in the campaign report. They do not interrupt the human.

### 13.4 Attention budget

The manifest includes a maximum human-minute budget. The broker prioritizes:

1. plausible physical hazard;
2. terminal-state, limit, or shutdown invariant violation;
3. deterministic regression;
4. specification deadlock blocking broad exploration;
5. repeated high-confidence quality issue;
6. optional design improvement.

Review packets should support explicit accept, reject, defer, or request-more-evidence decisions. Architectural property changes require deliberate review and must not be inferred from a model response.

## 14. Cost-efficient model and compute routing

Typed local-provider access, proposal and critique programs, budgets, failure semantics, and provider isolation are implemented. Broad dynamic model routing and a calibrated probabilistic decision layer remain optional research directions rather than ordinary v1.0 runtime dependencies.

### 14.1 Default local-first routing

| Task | Authoritative resource | Permitted assistance |
|---|---|---|
| Schema parsing and admission | Deterministic Python | None |
| Scenario execution | Registered target adapter | None |
| Oracle evaluation | Deterministic predicate or separately bound formal artifact | None |
| Scenario proposal | Human-approved typed program | Local or approved hosted model |
| Finding critique | Retained evidence plus human review | Local or approved hosted model |
| Report calculations | Deterministic publication tooling | Model explanation from a bounded dataset |
| Safety, specification, or acceptance decision | Human | Advisory analysis only |

Provider and model selection are deployment choices. Performance must be measured on frozen examples and campaign outcomes rather than inferred from model size or reputation.

### 14.2 Typed probabilistic decision layer

**Future direction.** A calibrated non-generative decision model may serve as a fast routing or prioritization layer before a larger generative model. Suitable decisions include scenario-family classification, candidate-duplicate ranking, model-tier routing, evidence-completeness screening, and human-review prioritization.

The decision contract shall be provider-neutral and shall record the question type, allowed choices or ordered rubric, probability distribution, confidence, provider and model revision, calibration revision, input hash, latency, and disposition. Low confidence means abstain or escalate; it never means pass. Deterministic or human authority remains mandatory for property verdicts, accepted findings, state transitions, safety policy, destructive actions, and specification changes.

Candidate providers must be compared on held-out labeled examples using accuracy, false-negative rate, Brier score, log loss, expected calibration error, abstention coverage, latency, and reproducibility. No decision-model provider is an ATS v1.0 dependency.

### 14.3 Model invocation and semantic-cache boundary

Caching is permitted only around optional model invocations. System execution, telemetry, mechanical oracles, state transitions, finding acceptance, human decisions, and safety classifications are never supplied by a semantic cache.

Each model operation declares one of three policies:

- `never`: creative scenario generation, novelty-seeking mutation, consequential judgment, or any call whose variation is part of the experiment;
- `exact`: safe replay of a byte-identical canonical request, especially after interruption;
- `gated_semantic`: reuse may be considered only inside a compatible namespace and after structured conflict checks and an optional bounded verifier.

Cache namespaces include the ATS module and signature version, provider and model, prompt or DSPy program version, property and schema versions, evidence-bundle hash, system-under-test commit, output schema, security scope, and embedding or gate revisions. Every hit records whether it was exact or semantic, the source invocation, similarity, gate trace, verifier result, creation time, expiry, and post-retrieval schema validation.

Embedding similarity retrieves candidates; it does not establish equivalence. Differences in identifiers, timestamps, quantities, signs, negation, property versions, evidence, or security scope veto reuse. A miss costs time or tokens; an unsafe hit can hide the failure ATS exists to find.

Vanilla ATS uses no semantic cache. The separately versioned Cached ATS distribution completed reproducible no-cache, exact-cache, and gated-semantic studies on pinned workloads. The final trace-compatible study measured substantial reductions in advisory-model calls and provider tokens while retaining all seeded-defect detections and recording no matched-control false findings or unsafe cross-scope reuse in that frozen workload. Those results establish a bounded study outcome, not universal cache safety. The cache remains a replaceable adapter and cannot affect deterministic execution, mechanical oracles, evidence identity, or human acceptance.

### 14.4 Cost controls

- Design one family, then expand thousands of instances mechanically.
- Cache model results by complete structured input and configuration hash.
- Send summaries and selected evidence, not entire raw telemetry.
- Stop repeated families when coverage and novelty plateau.
- Deduplicate before model explanation.
- Use deterministic reduction before requesting an LLM simplification.
- Escalate only high-value ambiguity.
- Record tokens, latency, cache hits, findings, and human minutes per module.
- Place hard per-node and per-campaign ceilings on calls, tokens, time, workers, and artifact size.

### 14.5 Provider independence

Model access is behind adapters. The core graph does not depend on one provider. Implemented local-provider support uses an OpenAI-compatible endpoint; other providers may be added without changing campaign semantics or authority.

Messaging, notification, development-agent, and remote-approval systems are external integrations rather than ATS runtime dependencies. They must not determine evidence formats, graph semantics, target authority, or mechanical results.

### 14.6 Hardware independence

The deterministic baseline runs on an ordinary supported workstation. Model adapters use a local or network OpenAI-compatible endpoint so inference may move between approved hosts without changing campaign semantics. Dedicated inference hardware is justified only by measured volume, latency, memory pressure, privacy requirements, or provider cost; it is not part of the ATS architecture contract.

## 15. Reporting and visualization pipeline

Reporting is implemented as repository publication and study tooling outside the core runtime. Reports are generated from retained evidence and maintained source, not by asking a model to read arbitrary logs and improvise numbers. The charts listed below are a reporting design vocabulary; not every campaign must produce every chart.

### 15.1 Deterministic data pipeline

1. Validate campaign, run, oracle, and finding artifacts.
2. Load normalized data into pandas or Polars.
3. Calculate summary statistics with versioned functions.
4. Produce charts using Matplotlib or Seaborn with recorded code and data hashes.
5. Export a compact structured narrative input.
6. Ask the report module to explain only the supplied facts and limitations.
7. Validate every referenced property, finding, chart, and count.
8. Render Markdown or LaTeX to HTML and PDF.
9. Visually inspect the final report.

### 15.2 Required charts

- cumulative unique findings versus scenarios, CPU time, and model tokens;
- property coverage and evidence level matrix;
- state, command-result, control-result, and fault-reason coverage;
- seeded-defect recall and mutation score;
- scenario validity and oracle-error rate;
- position, velocity, acceleration, and jerk traces for each confirmed numerical finding;
- controller lateness, call duration, skipped-period, and wall-time distributions;
- telemetry occupancy or drop counts where available;
- failure heatmaps across timestamp and joint-boundary dimensions;
- finding severity and mechanism distribution;
- counterexample size before and after reduction;
- human review minutes and model cost per confirmed finding;
- discovery plateau and stop-policy evidence.

### 15.3 Report structure

1. Executive result and explicit non-certification statement.
2. System-under-test and campaign configuration.
3. Properties and assurance levels.
4. Test-generation methods and budgets.
5. Coverage and effectiveness of the testing system.
6. Confirmed findings with minimized reproductions.
7. Rejected, duplicate, ambiguous, and deferred candidates.
8. Real-time and concurrency observations.
9. Proposed system improvements ranked by hazard, evidence, effort, and dependency.
10. Limitations, untested assumptions, and stop reason.
11. Full reproducibility manifest and artifact index.

Recommendations are separated into confirmed defect repairs, testability improvements, performance experiments, specification decisions, and longer-term architecture ideas. A recommendation never appears as though it were an observed failure.

## 16. Deployment and security architecture

The implemented deployment boundary is more concrete than the original proposal: closed requests, verified executable identities, no-shell native launch, bounded environment propagation, path confinement, process containment, timeout handling, cleanup verification, privacy scopes, and export scanning are covered by source and tests. Deployment services may vary, but they cannot weaken these semantic boundaries.

### 16.1 Local deployment

The supported baseline is one workstation and requires no model:

- a locked Python 3.12 environment for the deterministic campaign process;
- confined JSON checkpoints and append-only evidence on local storage;
- registered native TCI bridge processes launched without a shell;
- explicit source, executable, schema, corpus, profile, request, and result identities;
- bounded process lifetime and verified cleanup; and
- deterministic publication tooling with a local browser PDF renderer.

LangGraph, DSPy, and an OpenAI-compatible model endpoint are installed extension paths, not prerequisites for the deterministic CLI. Model inference may run locally or at an explicitly approved provider without changing ATS evidence semantics. Distributed execution is not part of the v1.0 baseline claim.

### 16.2 Worker containment

Generated scenarios and model output are untrusted. Workers shall have:

- read-only executable and configuration inputs;
- a unique writable output directory;
- no source-tree write permission;
- no network access;
- process time, memory, output-size, and child-process limits;
- sanitized environment variables with no API secrets;
- captured exit code, stdout, stderr, timeout, and crash information.

The orchestrator validates paths and hashes before accepting artifacts. It never follows scenario-controlled paths outside the worker directory.

### 16.3 Model containment

The model may call only typed capabilities exposed by its graph node. Scenario design cannot supply an executable, path, credential, target mutation, oracle result, or acceptance decision. Any source material supplied to a model is untrusted and bounded by the caller. Changes to a target, property, oracle, or regression corpus require a separate reviewed development action.

### 16.4 Data sensitivity

Every model invocation carries an explicit privacy scope. Private source or proprietary design material stays local unless an explicit policy permits a named provider. Invocation records bind the provider, model configuration, input digest, output digest, usage, and disposition without placing credentials in evidence.

### 16.5 Agent-assisted development

Synthetic development environments may accelerate implementation but are not ATS runtime dependencies. ATS remains an ordinary Git repository that can be built, tested, and maintained without any development-agent platform.

The human remains product owner and architectural authority; a lead integrator owns cross-module consistency. Development agents receive issue-sized tasks with frozen interfaces, executable acceptance criteria, isolated branches or worktrees, non-overlapping file ownership, and mandatory CI. The first deterministic vertical slice is established before parallel delegation so agents have a reference implementation to follow. Agent effectiveness is measured by accepted changes, review time, rework, regressions, and compute cost rather than generated line count.

## 17. ROS2 integration boundary

**Future direction.** ROS2, robot middleware, and physical hardware are outside ATS v1.0 execution authority.

ROS2 is not required for the initial experiment engine. Testing the process-local core directly gives faster, deterministic evidence and avoids confusing middleware behavior with interpolation behavior.

If ROS2 is introduced later, use a thin adapter:

- a scenario publisher converts scheduled events into the chosen ROS2 command message;
- a controller adapter invokes or communicates with the interpolation core;
- telemetry topics expose targets, results, states, faults, and timing;
- rosbag2 may capture integration evidence;
- DDS QoS, executor, callback group, serialization, and transport behavior receive their own property catalog.

ROS2 nodes can contain timers and subscriptions at different rates, and callback groups control concurrency in multi-threaded executors. That does not automatically provide a hard 500 Hz guarantee. See [ROS2 executors](https://docs.ros.org/en/rolling/Concepts/Intermediate/About-Executors.html) and [callback groups](https://docs.ros.org/en/rolling/How-To-Guides/Using-callback-groups.html).

The existing process-local lock-free rings cannot be shared directly across separate node processes. Inter-process communication requires DDS, an explicitly configured shared-memory transport, or another defined IPC contract. The core ring ownership assumptions must remain visible at the adapter boundary.

## 18. Formal-analysis escalation path

**Future direction.** ATS can retain and cite a bounded formal result, but v1.0 does not include an integrated TLA+/PlusCal, CBMC, sanitizer, or formal-proof pipeline.

The intelligent test system can approach formal safety analysis by identifying high-value claims, producing counterexamples, and feeding bounded tools. The LLM itself is not the prover.

### 18.1 State and lifecycle

Model the interpolator and shutdown state transitions in TLA+, PlusCal, or an equivalent finite-state tool. Check terminal fault, first-fault latching, allowed transitions, producer completion, log draining, and absence of shutdown deadlock under explicit fairness assumptions.

### 18.2 Ring-buffer protocol

Use a reduced-capacity and reduced-counter model for exhaustive occupancy and wrap exploration. Combine model checking with ThreadSanitizer on a supported platform and targeted stress hooks. The model must include the exact SPSC ownership contract; proof under SPSC does not cover accidental multiple producers or consumers.

### 18.3 Numerical trajectory properties

Use high-precision reference arithmetic, interval methods, SMT where practical, and bounded C++ verification for coefficient arithmetic and range checks. Separate mathematical proof of an ideal quintic from floating-point implementation error and from the correctness of root isolation.

### 18.4 C++ bounded verification and sanitizers

Add Linux/Clang builds for AddressSanitizer, UndefinedBehaviorSanitizer, and ThreadSanitizer where supported. Consider CBMC or another bounded model checker for small fixed arrays, timestamp arithmetic, and reduced ring configurations. Every result records tool version, unwind bounds, environmental assumptions, and any unsupported operation.

Formal artifacts become entries in the property catalog with `oracle_kind: formal`. They do not replace runtime tests of compiler, operating system, integration, or hardware behavior.

## 19. Campaign stopping and convergence

ATS v1.0 implements explicit case, step, time, artifact, failure, model-call, campaign-run, and human-review budgets where relevant, together with cancellation and infrastructure-failure dispositions. Coverage-plateau, novelty, mutation-score, and information-gain stopping remain campaign-specific or future extensions.

The graph never stops because a model reports confidence that the implementation is foolproof. It stops for a recorded operational or evidentiary reason.

Valid stop reasons include:

- wall-time, scenario, token, storage, or human-attention budget exhausted;
- all targeted finite boundary combinations explored;
- no novel mechanism across a configured number of independent batches;
- coverage plateau below a minimum information-gain threshold;
- seeded-defect recall and mutation score targets reached;
- blocked by an explicit human specification decision;
- infrastructure or oracle failure makes further results unreliable;
- campaign canceled by the operator.

A plateau is not proof. The report states the tested domain, remaining uncovered properties, remaining hypotheses, and the next experiment most likely to add information.

## 20. Implementation lineage and present status

The v0.3 design used phases as review gates. ATS v1.0 preserves that lineage, but the table below records present conformance rather than prescribing a future build order.

| Original phase | v1.0 disposition | Current evidence and boundary |
| --- | --- | --- |
| 0 - contracts | Implemented | Closed schemas, canonical bytes and digests, property catalogs, examples, contract documents, and schema tests are retained in this repository. |
| 1 - ingestion and execution | Implemented integration | The public core CLI is intentionally limited to the deterministic fake-target `run` and `replay` workflow. TCI execution uses separate validated virtual-time and real-thread process adapters rather than widening the public CLI. |
| 2 - mechanical oracles | Implemented | The core mechanical oracle and TCI-specific oracle/evaluation modules distinguish pass, violation, target refusal, invalid input, missing evidence, and infrastructure failure. |
| 3 - deterministic campaign kernel | Implemented | Scheduling, budgets, seeded cases, terminal dispositions, evidence retention, and replay work without models, LangGraph, DSPy, caches, or network access. |
| 3A - generality checkpoint | Open limitation | The kernel and adapter protocols are separated from TCI, and a deterministic fake target exercises the generic core. A second materially different production system has not yet validated broad generality. |
| 4 - LangGraph orchestration | Implemented extension point | Durable state, typed nodes, interruption, restart, failure reconciliation, and TCI/model node boundaries are implemented and tested. |
| 5 - model assistance | Implemented extension point | Typed scenario proposals, finding critiques, invocation records, provider budgets, schema validation, and non-authoritative failure semantics are implemented. |
| 6 - DSPy evaluation | Implemented extension point | DSPy programs, objectives, compilation, frozen evaluation corpora, and promotion constraints are implemented and tested. |
| 7 - native and performance investigation | Partly implemented | TCI virtual-time and real-thread adapters, native process boundaries, performance planning, and retained characterization are implemented. Mutation and formal-analysis extensions remain future directions. |
| 8 - reporting and publication | Implemented for the TCI study | Deterministic Markdown/PDF generation, claim crosswalks, provenance checks, privacy checks, and reproduction artifacts support the publication set. A general interactive dashboard is not required. |
| 9 - semantic-cache study | Completed separate extension | Cached ATS compared no cache, exact cache, and gated semantic cache under pinned workloads. The extension remains separately versioned and cannot alter deterministic meaning. |

The phased development record explains how ATS evolved; it is not an authority ladder. Current authority comes from the schemas, contracts, implementation, tests, retained campaign evidence, and human review state.

## 21. Version 1.0 release conformance

ATS v1.0 is a reviewed release candidate with the following established properties:

1. schemas and examples are mechanically validated;
2. campaign, target, attack-case, event, oracle, result, model, and TCI records have closed contracts;
3. the deterministic core can run and replay without intelligent or networked components;
4. missing, malformed, or irreconcilable evidence cannot silently become success;
5. source, executable, configuration, schema, corpus, request, result, and evidence identities are retained where the relevant integration requires them;
6. model assistance is typed, budgeted, schema-validated, non-authoritative, and removable;
7. LangGraph and DSPy coordinate or improve advisory work without owning target execution or oracle truth;
8. the TCI integration has virtual-time, real-thread, comparison, performance, and replay paths with explicit claim boundaries;
9. public documentation separates deterministic findings, empirical characterization, proposed modifications, rejected modifications, and unresolved questions;
10. the public export excludes credentials, private transcripts, machine-specific secrets, and operational-only state through mechanical checks; and
11. the separately versioned Cached ATS study reports both measured benefit and its bounded validity conditions.

The release candidate does **not** claim:

- universal defect detection or complete input-space coverage;
- qualification of the TCI for physical hardware;
- hard real-time certification;
- generality proven by a second production system under test;
- mutation or formal-verification coverage as an ordinary v1.0 feature;
- semantic-cache safety outside the measured workloads; or
- authority for a model, cache, workflow engine, or development agent to accept findings or patches.

## 22. Risks and open design questions

| Question or risk | Why it matters | Planned resolution |
|---|---|---|
| Oracle duplicates implementation logic | Both may share the same defect | Prefer independent formulations, metamorphic relations, high precision, and mutation tests |
| Model generates plausible but repetitive families | Token use rises without information | Novelty and coverage gating, deterministic family fingerprints |
| Test system overfits seeded defects | Reported performance will not generalize | Hold out mechanisms, not just scenario rows; add new blind seeds periodically |
| Real-time evidence is platform-sensitive | Reproduction may vary by scheduler | Record environment and repetitions; separate timing observation from hard guarantee |
| Property wording is incomplete | Correct behavior may be mislabeled | Route ambiguity to human; version catalog rather than silently reinterpret |
| Artifact volume becomes excessive | Storage and review become bottlenecks | Size budgets, summarized datasets, retention rules, preserve all confirmed evidence |
| Local model quality is insufficient | Creative probes may stagnate | Measure against baselines and escalate only high-value tasks |
| Subscription or free provider access changes | Continuous operation could stop | Provider adapters, local-first baseline, explicit budgets |
| LLM or retrieved source attempts prompt injection | Could broaden permissions or corrupt evidence | Typed tools, read-only source, untrusted-content rule, worker sandbox |
| Fix proposals contaminate discovery | Campaign comparison becomes invalid | Pin commit; separate discovery, regression, repair, and re-evaluation phases |
| Physical state is absent | Target-space safety is not plant safety | Maintain non-certification boundary; later add plant model or hardware-in-loop project |
| Optional technologies become an experimental mashup | Complexity and integration work obscure the assurance objective | Keep a deterministic kernel, provider interfaces, phase gates, and removal tests for every optional component |
| Decision-model probabilities are miscalibrated | Confident misclassification may suppress escalation | Held-out calibration, abstention, false-negative budgets, versioned providers, deterministic fallback |
| Semantic cache reuses a near-duplicate with a load-bearing difference | A fast wrong answer can hide a failure | Default to no cache, namespace by complete evidence identity, structured veto gates, separate cache study |
| Parallel coding agents overwhelm human review | Throughput rises while coherence and trust fall | Small non-overlapping tasks, reference implementation, isolated branches, CI, central integration queue |

Open decisions for later development include the second production system under test, broader automatic reduction and deduplication, mutation and formal-analysis integration, source-introspection services, calibrated decision routing, hardware-in-loop research, and the scope of any interactive review interface. These are roadmap questions, not unfinished prerequisites hidden inside the v1.0 deterministic contract.

## 23. References and maintained artifacts

### 23.1 ATS v1.0 authorities

- Internal design-history records, retained outside the reader-facing public export.
- [`../contracts/ats-core-v1.md`](../contracts/ats-core-v1.md), deterministic core semantic contract.
- [`../contracts/model-assistance-v1.md`](../contracts/model-assistance-v1.md), typed model-assistance and authority contract.
- [`../contracts/tci-integration.md`](../contracts/tci-integration.md), generic-versus-target-specific boundary.
- [`../contracts/tci-process-v1.md`](../contracts/tci-process-v1.md), virtual-time native process contract.
- [`../contracts/tci-real-time-bridge-v1.md`](../contracts/tci-real-time-bridge-v1.md), real-thread native bridge contract.
- [`../contracts/tci-performance-envelope-v1.md`](../contracts/tci-performance-envelope-v1.md), performance-envelope interpretation contract.
- [`../contracts/tci-performance-execution-v1.md`](../contracts/tci-performance-execution-v1.md), performance execution and evidence contract.
- [`../../schemas/`](../../schemas/), versioned machine-readable record definitions.
- [`../../catalogs/`](../../catalogs/), maintained property and scenario catalogs.
- [`../../src/adversarial_testing/`](../../src/adversarial_testing/), implemented runtime source.
- [`../../tests/`](../../tests/), unit, integration, schema, security, and regression verification.
- [`../EVIDENCE_TO_CLAIM_CROSSWALK.md`](../EVIDENCE_TO_CLAIM_CROSSWALK.md), publication claim and evidence binding.
- [`../whitepapers/ATS_TCI_WHITEPAPER.md`](../whitepapers/ATS_TCI_WHITEPAPER.md), complete TCI campaign narrative and outcome.

### 23.2 System-under-test sources

- [Teleoperation Command Interpolator v1.0.0 design record](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/docs/design/TeleoperationCommandInterpolatorDesign.md), authoritative system-under-test design record.
- [`VirtualTimeHarness.hpp`](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/include/teleoperation/VirtualTimeHarness.hpp), deterministic event-loop interface.
- [`RealTimeHarness.hpp`](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/include/teleoperation/RealTimeHarness.hpp), process-local three-thread interface.
- [`TelemetrySamples.hpp`](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/include/teleoperation/TelemetrySamples.hpp), input and control evidence records.
- [`RunReportWriter.hpp`](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/include/teleoperation/RunReportWriter.hpp), current immutable real-time report contract.
- [`InterpolatorConfiguration.hpp`](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/include/teleoperation/InterpolatorConfiguration.hpp), toy timing policy.
- [`JointLimits.hpp`](https://github.com/mstracha/teleoperation-command-interpolator/blob/v1.0.0/include/teleoperation/JointLimits.hpp), fictional six-joint limits.

### 23.3 External primary documentation

- [LangGraph persistence](https://docs.langchain.com/oss/python/langgraph/persistence)
- [LangGraph interrupts](https://docs.langchain.com/oss/python/langgraph/interrupts)
- [DSPy modules](https://github.com/stanfordnlp/dspy/blob/main/docs/docs/learn/programming/modules.md)
- [GatedSemanticCache](https://github.com/mariadb-JagsR/gated-semantic-cache)
- [ROS2 executors](https://docs.ros.org/en/rolling/Concepts/Intermediate/About-Executors.html)
- [ROS2 callback groups](https://docs.ros.org/en/rolling/How-To-Guides/Using-callback-groups.html)

### 23.4 Maintenance rule

Material changes to a property, schema, oracle, graph transition, report metric, model program, or safety boundary require a version change and an explanation of how historical campaigns should be interpreted. Generated HTML, PDF, and SVG files shall be rebuilt after canonical Markdown, Mermaid, schema, or example changes.

The document and its machine-readable companions are inputs to the testing system. Their versions and hashes belong in every campaign manifest.
