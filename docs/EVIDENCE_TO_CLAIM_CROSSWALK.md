# Evidence-to-claim crosswalk

## Use

This register assigns stable identifiers to the headline quantitative and
safety-relevant claims intended for release. A claim is bounded by every
identity and limitation in its row. Repository-qualified paths refer to the
three coordinated release candidates and will become public links only after
their remotes and tags exist.

| Claim ID | Release claim | Primary evidence | Identity binding | Required limitation |
| --- | --- | --- | --- | --- |
| `TCI-INGRESS-001` | Published TCI v1.0.0 rejected equality at the configured minimum sender interval although the design described an inclusive minimum. | ATS `docs/whitepapers/ATS_TCI_WHITEPAPER.md` sections 3.4 and 4.1; retained M3a evidence | Historical target `v1.0.0`; corrected source ancestor `4f3b869c86f6a2b1edea70243027f849c0e5d6d8` | Contract/implementation discrepancy under the pinned profile, not a universal defect claim. |
| `TCI-CORRECTED-001` | The corrected virtual-time candidate passed 11 scenarios across 33 clean isolated launches with no retries, harness errors, or retained cleanup residue. | ATS `docs/whitepapers/ATS_TCI_WHITEPAPER.md` section 4.3 | Corrected candidate and corpus identities recorded in the release manifest | Software-only virtual-time qualification; not a real-time, hardware, or safety guarantee. |
| `TCI-REALTIME-001` | The historical real-thread characterization recorded 580 isolated launches, 14,777 delivered inputs, 14,693 accepted inputs, zero target faults, and zero retained isolation residue. | ATS `docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md` current evidence base | Target `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`; executable SHA-256 `00dbfd4d1668f9bde787d178f6212fa6a4226caef6a1c3b24bbfb5e7b3eed547` | Structured observations on one host; not an independent random sample or hard real-time guarantee. |
| `TCI-REALTIME-002` | The corrected follow-up admitted 148 launches and retained 3,514 deliveries: 3,454 accepts and 60 expected stale rejections. | ATS performance report, corrected follow-up; operator Fixture Card C | Corrected TCI `4f3b869c86f6a2b1edea70243027f849c0e5d6d8`; closed corrected profile | One failed warmup and one prelaunch refusal remain in the denominator and are not silently discarded. |
| `TCI-SUBNORMAL-001` | The corrected TCI rejects a requested nonzero subnormal acceleration when coefficient representation would lose that boundary value, and exactly preserves the tested representable subnormal. | TCI `src/QuinticSegment.cpp`; `tests/QuinticSegmentTests.cpp`; ATS performance report section “Subnormal boundary regression” | TCI correction ancestor `cb152de2550786512c793c4862d9eec70783784d` | Conventional source-and-test evidence only; no robot, bridge before/after, or physical-damage claim. |
| `TCI-JERK-AMPLIFICATION-001` | Program D found that deterministic derivative-estimation inconsistency could receive approximately `10^5` reconstruction gain in the dominant boundary-velocity channel, narrowing the accepted operating envelope through validator over-refusal. | ATS campaign whitepaper section 4.8; immutable Program D TASK-090 through TASK-095 evidence | Frozen baseline and separately attributable CEP build/profile/schema identities retained by Program D | Software acceptance behavior, not evidence of physical jerk amplification, silent unsafe output, or physical damage. TASK-072 remains unresolved and separate. |
| `TCI-CEP-REPLAY-001` | CEP was evaluated and rejected after a complete frozen 1,500-request replay: G1 accepted 18/200 F-family cases (9.0% versus at least 95%) and G2 retained 91/148 Track B refusals (61.5% versus below 5%). | ATS campaign whitepaper section 4.8; TASK-095 final replay and independent review | Hardened r3c identity and immutable TASK-095 evidence; CEP never integrated | CEP was ineffective against the preregistered acceptance targets and is not adopted. The replay found no attributable safety regression, but G6 cannot be certified and literal G7 continuity was not directly measured; safety qualification remains incomplete. |
| `TCI-RATE-001` | The historical rate sweeps did not reveal monotonic rate-linked saturation through the tested 1,000 messages/s input rate. | ATS performance report sections “Rate envelope” and “Reliability interpretation” | Historical real-thread identity in `TCI-REALTIME-001`; TASK-028 ascending and descending sweeps | Observed host/workload envelope, not a throughput contract or hard real-time guarantee. |
| `TCI-RECOVERY-001` | The tested 60 ms and 120 ms receive-silence cases entered Holding and recovered after accepted post-idle input. The corrected 120 ms counterbalanced follow-up reproduced Holding and recovery in 18/18 runs. | [TASK-054 recovery launches](../studies/tci/performance/evidence/TASK-054-r1/burst-recovery-001/launches.json) and [TASK-055 counterbalanced launches](../studies/tci/performance/evidence/TASK-055-r1/recovery-latency-001/launches.json) | Historical TASK-029 and corrected TASK-054/055 retain distinct target identities | State-transition characterization only. Arbitrary silence patterns and transport delay remain outside this result. |
| `TCI-JITTER-001` | The corrected ordered delivery jitter runs at 0, 5, and 15 ms accepted all 450 inputs and ended Running without a fault. Transient Holding was consistent with the observed receive gaps and interpolation windows. | [TASK-056 retained outcomes](../studies/tci/performance/evidence/TASK-056-r1/delivery-jitter-001/target-outcomes.json) and [verified TASK-056 timing projection](../studies/tci/performance/evidence/DERIVED/corrected-jitter-task056-r1.json) | Historical TASK-030 plus corrected TASK-056 | The tested deterministic patterns do not represent arbitrary network jitter. |
| `TCI-SKEW-001` | Sender-time skew produced a measurable state boundary under fixed delivery cadence, while the retained controller telemetry operated near the requested 1,000 Hz cadence. | ATS performance report sections “Sender-time skew behavior” and “Observed controller cadence” | Historical TASK-031 and TASK-031 r2 evidence | Windows software timing observations, not a scheduler or hardware guarantee. |
| `TCI-DUPLICATE-001` | All 42 injected duplicate timestamps were rejected, and all 294 valid messages in those streams were accepted. | ATS performance report section “Duplicate-message behavior” | Historical TASK-032 evidence | Isolated duplicate placements only; consecutive and mixed bursts remain future work. |
| `TCI-REORDER-001` | All 42 injected stale messages from adjacent reordering were rejected, and all 294 non-stale messages were accepted. | ATS performance report section “Reordered-message behavior” | Historical TASK-033 evidence | Adjacent-pair patterns only; no claim for arbitrary or sustained reordering. |
| `TCI-AFFINITY-001` | On the tested hybrid Windows host, selected-core affinity could amplify contention, listener-level exclusion was insufficient, and active worker-level exclusion restored the selected-core envelope for the bounded experiment. | ATS performance report section “Controller affinity under local model load” | TASK-034 through TASK-038 receipts and host identity in the report | Host-specific causal evidence; no portable processor-reservation guarantee. |
| `CACHE-M4G-001` | Gated semantic caching reduced live advisory-provider calls from 264 to 144, avoiding 120 calls or 45.45% relative to no cache. | Cached ATS `studies/semantic-cache/results/M4G_TRACE_COMPATIBLE_RESULT_2026-12-15.md` | Plan `89925dbcb97be89054111428e818784d1304f0840586ca3816e81d64f19a4de0`; report `a760ec4acc9e8744d90e985d180d054dc015d70a913f46f019de1a71678c359e` | Optional advisory workload only; TCI executed zero times. |
| `CACHE-M4G-002` | Gated semantic caching reduced measured provider tokens from 96,195 to 52,422, avoiding 43,773 tokens or 45.50%. | Same M4g result and packaged analyzer | Same M4g plan, corpus, terminal manifest, and report bindings | Measured provider tokens, not universal cost savings; future currency savings depend on pricing and workload mix. |
| `CACHE-M4G-003` | All three M4g arms preserved 24/24 seeded-defect detections with zero matched-control false findings, unsafe reuse, cross-scope reuse, or finding disagreement. | Same M4g result and retained 792-trial evidence | Corpus `74287f9b9034e0d57e7955d34662927644d47f0dd7b39b5d1c10b3c8ad0ffbb8`; terminal manifest `279bc6aa1d1936fc8b5dd57416eb29537bee655c7a633d982d87fb5fc75c061e` | Frozen eight-family workload; not proof of universal semantic equivalence. |
| `CACHE-M4B-001` | In the earlier M4b campaign, exact caching reduced calls by 18.18% and tokens by 18.20%, while gated semantic reuse added no benefit because it admitted 0/48 eligible safe paraphrases. | Cached ATS `studies/semantic-cache/results/M4B_OPENAI_SOL56_PAIRED_RESULT_2026-12-09.md` | Terminal manifest `ab12da36efd43253372bf8d489a8ff0412ee24cf0ca0d306ad3499b56365fc6e`; report `bbd0ef0b54ea5ed112007911f20616463cfd96510f98b07f3370dcc9f29dfc12` | Preserve as the non-promotion result; do not replace it with M4g. |
| `CACHE-M4G-INTEGRATION-001` | M4g recovered semantic reuse by correcting task-scope and source/target trace-compatibility defects without relaxing the frozen safety gates. | M4g result, “Why this run was necessary” | M4g plan and report digests above | Integration repair, not post hoc weakening of admission criteria. |

## Denominator and exclusion audit

| Evidence family | Planned or retained population | Measured denominator | Exclusions and failures retained in interpretation |
| --- | --- | --- | --- |
| Historical real-thread TCI | 580 isolated launches and 14,777 delivered inputs | All launches, including warmups and probe-on observations | Structured, repeated observations on one host; not independent random samples. |
| Corrected real-thread TCI | 158 planned slots; 150 attempted; 149 bridge starts; 148 admitted launches | 124 measured launches after excluding 24 admitted warmups | One failed warmup after launch and one prelaunch refusal remain reported. The failed warmup has no verified delivery count. |
| M4b diverse-probe cache study | 792 measured trials, 264 per arm | All 792 measured trials | Semantic recall failure at 0/48 is a retained non-promotion result. |
| M4g trace-compatible cache study | 792 measured trials, 264 per arm | All 792 measured trials | The campaign replayed retained deterministic facts and launched TCI zero times. Provider-call and token effects apply only to advisory work. |
| ATS v3 cache study | 306 measured trials, 102 per arm; 306 bound references | All 306 measured trials | Nine warmups are retained but excluded from measured latency and benefit denominators. Corpus repair and its overfitting risk are disclosed. |
| Program D CEP replay | 1,500 planned and completed launches | All 1,500 launches; G1 denominator 200 and G2 denominator 148 | G3 primary is indeterminate because the sweep ended at 8.0; G6 uses a flawed unsigned finite-difference audit; G7 did not perform the literal `32*epsilon` comparison. No post-result sweep or replacement audit was added. |

## Section inheritance

Tables and individual values in a named report section inherit the claim ID for
that section. This keeps identifiers stable without placing an identifier beside
every cell. A value may be cited only with the identity and limitation in its
claim row. Values outside a registered section are descriptive context rather
than release claims unless a later register revision assigns them an ID.

## Interpretation rules

- Report measured values as measured, derived ratios as derived, model output as
  advisory, and proposed future experiments as future work.
- Preserve negative, failed, truncated, and inconclusive executions when they
  affect interpretation or denominator accounting.
- Describe TCI performance as an observed envelope unless a named contract
  defines a bound.
- Do not infer physical damage, universal reliability, universal semantic
  equivalence, or deterministic-execution speedup from these claims.
- Public citations must bind a release tag or immutable artifact digest after
  the public locations exist.
