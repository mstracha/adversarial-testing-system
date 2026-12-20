# ATS repository and version map

Use the exact evidence identities below when reviewing a release candidate. Public repository and artifact locators require separate approval. A branch or distribution version alone does not identify executable or evidence bytes.

## Repositories

| Repository | Public locator | Reviewed evidence identity |
| --- | --- | --- |
| Base ATS | Release URL pending (L33) | Public candidate `1.0.0`, Python `>=3.12,<3.13`. Code qualification is bound to `bcec0e859598b7e2ba62ac9ea2d0bf72dbf82524`; documentation qualification is recorded at `fc73b2550c663d1b84bcb57841f6d761085697a3`. The final release tag will bind the composed documentation-review commit. |
| Cached ATS | Release URL pending (L34) | Verified public-export candidate `1.0.0` at `f50ba61911f32c3dffde72ac6e2f7d75cd4e6814`, tree `88e18d6038f56b8dcd6adb4e1abb95f3107dc828`; source-qualification checkpoint `071dd8935e7b0cde7aa818f72095c19d0223adb3`. It contains the verified [GatedSemanticCache](https://github.com/mariadb-JagsR/gated-semantic-cache) `0.1.0` composition and sanitized final trace-compatible semantic-cache qualification package. Caching defaults to disabled. |
| Teleoperation Command Interpolator | Release URL pending (L35) | Public candidate `1.0.1` at `f8f3b90a5d10f349573d94a5706e7e912c8a9fe1`, tree `f995c993d622f48af92788976738ee48ffd75d96`, on `ats/minimum-interval-inclusive-v1.0.1`. Corrected source `4f3b869c86f6a2b1edea70243027f849c0e5d6d8` and subnormal correction `cb152de2550786512c793c4862d9eec70783784d` are ancestors. |

The standalone semantic-cache study checkout remains an internal research workspace.
Its reviewed, sanitized final trace-compatible study source, evidence, analyzer,
and result (internal identifier `M4g`) are staged under
`studies/semantic-cache/` in Cached ATS. Use reviewed TASK-060 and TASK-061 evidence
exports for historical citations. Public locators remain pending until the owner
authorizes remote creation and publication. [Operator reading order](START_HERE.md#reading-order)

## Required upstream identity for gated semantic cache

The earlier three-arm semantic-cache qualification (internal identifier `M4 v3`) used upstream GatedSemanticCache `0.1.0` at commit `06a8dc22358ab3aef35dbe41af18f6dac1890477`, Git tree `b0235eb7f752cff1346033d9bafb5816f4facdc2`. The terminal manifest binds the version, full commit, and adapter `gated-semantic-cache-adapter/1`. The sealed runtime receipt binds the commit and source inventory. The Cached ATS integration checkpoint and the cache-study source have their own identities. M4 v3 sealed runtime identity (canonical runtime identity SHA-256 `529bbe1f41467c47171679410ceb2490de1ae442e066178b893a1d8e7c53f3be`) · Release URL pending (L42) for the M4 v3 frozen identities

Cached ATS `1.0.0` declares the gated-semantic integration in
`[tool.cached-ats.gated-semantic]` and binds the approved wheel, source inventory,
upstream commit, runtime target, and offline requirements through
`src/adversarial_testing/model/jags-artifact.json`. `NOTICE.md` and `LICENSES/`
retain MIT attribution. Release qualification must verify the artifact before and
after installation, confirm module origin in a fresh process, and run the packaged
integration and paired mechanical-findings regressions. Standard ATS operation
and deterministic exact caching do not require the Jags wheelhouse. [Dependency release
procedure](../PUBLIC_RELEASE_AND_REPRODUCTION.md) · Release URL pending (L44) for
cached ATS variant

## Build and evidence families

| Family | Required binding |
| --- | --- |
| Corrected real-thread TCI | Profile `tci-real-thread-v1.0.1-corrected`, MSVC `19.50.35720.0` x64 NMake Release `/MT`, executable byte SHA-256 `e3fb4b7774264b48d3ed101ddd78fa62797e3bc7a7fa67deb1624180f3c96266`. The corrected campaign ledger’s `identity` entry binds build, profile, probe, policy, and library identities. |
| Corrected closed schemas | `real-time-request-v1.0.1-corrected.schema.json` byte SHA-256 `9829697bf40c4406bc6f9f59b9ec0a02dfb8911e74b3b483feade8569b5d274e`. `real-time-result-v1.0.1-corrected.schema.json` byte SHA-256 `4a99c8be8b091c73fdc3288ff6e03d314608e6c5ee31e857e84a6d37acefd04c`. The corrected campaign ledger’s `identity.corrected_schemas` entry supplies the full schema IDs. |
| Corrected plan and launches | Choose a `runs[]` entry in the corrected campaign ledger by task revision. Follow its `controls_sha256`, `retained_files_sha256`, `schedule_digest`, and `execution_records` where present. TASK-058 and TASK-059 retain schedules, launch receipts, analysis, and summaries without a separate schema-bound execution record. |
| Current native TCI qualification | Corrected source commit, separate `/MD` library and `out/build/task046-z7` qualification. The ledger’s `identity.native_ctest` entry, native CTest transcript, and native build configuration bind the retained configuration and 11 CTest suites passed. The subnormal boundary claim comes from source and conventional tests. A corrected-bridge subnormal before/after remains unmeasured. |
| Historical virtual-time TCI | TASK-019 r5 at TCI `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`. The historical virtual-time qualification and result inventory bind 33 accepted launches across 11 scenarios with three repetitions and zero recorded residuals. Preserve the original expectation limitations. |
| Earlier three-arm cache qualification (`M4 v3`) | The independent analysis and terminal evidence manifest bind the independent corpus, sealed plan, terminal manifest, and analysis. The analysis byte SHA-256 is `97a37c155622eee4a5f26998c6912e24cb71ae8b77d21115c1e2857b858ffbb7`. The study, integration, and upstream cache commits are separate identities. |
| Final trace-compatible cache qualification (`M4g`) | The Cached ATS study package binds plan `89925dbcb97be89054111428e818784d1304f0840586ca3816e81d64f19a4de0`, corpus `74287f9b9034e0d57e7955d34662927644d47f0dd7b39b5d1c10b3c8ad0ffbb8`, terminal manifest `279bc6aa1d1936fc8b5dd57416eb29537bee655c7a633d982d87fb5fc75c061e`, and report `a760ec4acc9e8744d90e985d180d054dc015d70a913f46f019de1a71678c359e`. |

For a reviewed bridge execution, bind the exact plan, workload, configuration, seed, case order, probe mode, and request/result linkage, along with the toolchain and runtime policy. A rebuilt image has its own digest. State which identity level a reproduction verifies. Review the trusted local monotonic receive-time precondition before publishing or endorsing an explicit receive-time integration. TASK-060 corrected campaign evidence ledger (SHA-256 `bdb3e588962f1a827627c306891256760016639005aa8037d8373ef0d5f6bba9`); tci-real-thread-v1.0.1-corrected (canonical profile SHA-256 `88c75f794ec27ad45b962ea53be7c812eb43de04468095db8bb87c5c562691aa`) · Corrected TCI /MT performance bridge executable (SHA-256 `e3fb4b7774264b48d3ed101ddd78fa62797e3bc7a7fa67deb1624180f3c96266`) · [Release handoff](../PUBLIC_RELEASE_AND_REPRODUCTION.md)
