# Reproduction guide

Draft for TASK-061 assignment D. The procedures below cover local software and retained evidence. Any fresh execution follows the corresponding authorization and preflight.

## Choose the procedure

| Procedure | What it establishes | Status |
| --- | --- | --- |
| Verify the retained archives | The archived identities, results, and receipts match the verifier’s checks. | Passed on the existing local setup. |
| Run and replay the model-free fixture | A fresh operator can produce bounded local evidence and reconstruct it from the same store. | Canonical Card A checked against source and tests. Final composed-candidate operator receipt pending. |
| Build and test native TCI | The pinned TCI source passes its conventional Windows tests. | Clean-clone MSVC 19.50 Release build passed all 11 suites at TCI candidate `f8f3b90a5d10f349573d94a5706e7e912c8a9fe1`. |
| Reproduce a bridge campaign | A reviewed runner executes a frozen software-only workload under the recorded isolation and admission rules. | Clean-clone execution pending for the historical virtual-time and corrected real-thread packages. |
| Reanalyze M4g | The retained three-arm advisory-cache study yields the pinned analysis and report digest. | Reproduced provider-free from Cached ATS candidate `071dd8935e7b0cde7aa818f72095c19d0223adb3`; 12 packaged-study tests passed and report digest `a760ec4acc9e8744d90e985d180d054dc015d70a913f46f019de1a71678c359e` matched. |

## Pin the checkouts and inputs

| Repository or evidence source | Full revision and role |
| --- | --- |
| Corrected TCI | Candidate `f8f3b90a5d10f349573d94a5706e7e912c8a9fe1` on `ats/minimum-interval-inclusive-v1.0.1`. Corrected source `4f3b869c86f6a2b1edea70243027f849c0e5d6d8` and subnormal fix `cb152de2550786512c793c4862d9eec70783784d` are ancestors. |
| Vanilla ATS | Planned release `1.0.0`; clean-clone code qualification is bound to `bcec0e859598b7e2ba62ac9ea2d0bf72dbf82524`, with documentation qualification at `fc73b2550c663d1b84bcb57841f6d761085697a3`. Bind the final composed documentation-review commit before release. |
| Cached ATS | Candidate `1.0.0` at `071dd8935e7b0cde7aa818f72095c19d0223adb3`, including the verified [GatedSemanticCache](https://github.com/mariadb-JagsR/gated-semantic-cache) composition and sanitized M4g study package. |
| Historical virtual-time TCI | `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`. The retained TASK-019 r5 qualification names ATS source `979453f7237a49d6c9e19f95501a76657d676b42`. |

In each checkout, run `git --no-optional-locks rev-parse HEAD` and `git --no-optional-locks status --porcelain=v1 --untracked-files=all` from the repository root. Compare the full object ID to the selected procedure’s pin. A clean candidate must produce empty status output. If using an approved tag, resolve it to a commit and compare the full ID. Stop on a mismatch, missing object, dirty clean-clone candidate, missing dependency pin, or pre-existing run or build output directory. The reviewed archive verifier must specify its exact target branch and reviewed ATS revision. [Repository and version map](../operator/REPOSITORY_AND_VERSION_MAP.md#repositories)

The historical M4 v3 study used GatedSemanticCache `0.1.0` (`gated-semantic-cache`) at commit `06a8dc22358ab3aef35dbe41af18f6dac1890477`. The terminal manifest and clean upstream checkout agree on the commit, and the sealed plan binds the audit’s runtime receipt. For a clean study setup, verify the source inventory and resolved import against the pinned receipt before claiming reproduction of that runtime. Stop this stage on an identity or digest mismatch. M4 v3 sealed runtime identity (canonical runtime identity SHA-256 `529bbe1f41467c47171679410ceb2490de1ae442e066178b893a1d8e7c53f3be`), Release URL pending (L04) for offline source and import verification

Cached ATS `1.0.0` declares its optional verified-local-wheel composition under
`[tool.cached-ats.gated-semantic]`. Before exercising gated semantic mode, verify
the wheelhouse and requirements against `jags-artifact.json`, install offline into
a dedicated environment, verify the loaded module origin in a fresh process, and
run the Jags integration regressions. Base and exact-cache qualification do not
require the optional wheelhouse. [Cached ATS packaging gate](../operator/REPOSITORY_AND_VERSION_MAP.md#required-upstream-identity-for-gated-semantic-cache),
[Dependency release procedure](../PUBLIC_RELEASE_AND_REPRODUCTION.md)

For a fresh Windows x64 qualification, record the Windows build and architecture, Git, Python 3.12 patch version, `uv` version and lockfile hash, and the MSVC, Windows SDK, CMake, NMake, and CTest versions used for native work. Before a bridge stage, also record the result of the reviewed isolation preflight. Keep each build, run, and analysis output in a fresh location outside the retained archives.

## Verify retained evidence offline

### Verify the public PDFs

The [public PDF inventory](../../output/pdf/public-pdf-provenance.json) binds the
whitepaper Markdown and both reviewed PDF files. The public export rejects any
inventory mismatch. From the ATS root, use a local PDF-tooling Python environment
with \`pypdf\` to run \`python -B -m tools.verify_public_pdfs\`. The verifier checks
the whitepaper source identity and disclosures, extracts public PDF text, and
rejects private paths, local-file actions, scripts, and attachments.

To rebuild the whitepaper, use a local Python environment with ReportLab and
run \`python -B tools/build_tci_whitepaper_pdf.py --output <new-local-PDF>\`.
Render and review the result before replacing the tracked PDF and updating the
reviewed inventory.

Use the verifier supplied with the approved evidence bundle. The release bundle must document its working directory, Python environment, command, and expected result. The retained review established archive consistency and did not run a target. Stop on any identity, digest, or cleanup-record mismatch. **Release URL pending (L01).** The public verifier entry point requires release approval.

Read the top-level package inventories, then follow each pinned summary to its controls, schedule or typed execution record, request, result, and cleanup receipt. Verify byte SHA-256 over original file bytes. For ATS semantic digests, use the pinned `adversarial_testing.schema.canonical.canonical_digest` and corresponding schema or typed record, such as `PerformanceExecutionRecord`. Preserve the original archive and stop on a missing, extra, duplicate, unbound, or mismatched artifact. Record the failing path or field before investigating provenance. TASK-060 corrected campaign evidence ledger (SHA-256 `bdb3e588962f1a827627c306891256760016639005aa8037d8373ef0d5f6bba9`)

## Run and replay the model-free fixture

For the authorized model-free exercise, follow [Operator Fixture Card A](../operator/FIXTURE_CARDS.md#a-model-free-m1-run-and-replay) and retain the run and replay receipt for clean-clone review.

## Build and test native TCI

Use PowerShell 7 from the pinned TCI root in an initialized x64 Visual Studio Native Tools environment. For example, start PowerShell from the x64 Native Tools Command Prompt so it inherits the toolchain environment. Run each block as a single submission so a failure stops the remaining commands. The retained native gate used MSVC `19.50.35720.0`, CMake `4.4.0`, NMake Makefiles, Release, testing enabled, and `/MD`.

The retained build-directory command below is historical and is not a clean-clone procedure. Use it only when reviewing the specifically retained local build named by its evidence receipt. For release qualification, use the fresh-output procedure that follows.

```powershell
$ErrorActionPreference = 'Stop'
$cmake = (Get-Command cmake.exe -CommandType Application -ErrorAction Stop).Source
$ctest = (Get-Command ctest.exe -CommandType Application -ErrorAction Stop).Source
& $cmake --build out/build/task046-z7
if ($LASTEXITCODE -ne 0) { throw 'Native TCI build failed.' }
& $ctest --test-dir out/build/task046-z7 --output-on-failure --no-tests=error
if ($LASTEXITCODE -ne 0) { throw 'Native TCI tests failed.' }
```

For a fresh qualification, set `$NativeOut` to an approved, unused absolute build path outside the checkout. Use the following candidate configuration after review and authorization. The flags come from the retained native cache and generated compiler flags. Confirm the approved SDK and linker versions before configure and check the effective `/MD` flags before testing.

```powershell
$ErrorActionPreference = 'Stop'
if (-not $NativeOut -or -not [IO.Path]::IsPathFullyQualified($NativeOut) -or
    (Test-Path -LiteralPath $NativeOut -ErrorAction Stop)) {
    throw 'Select an approved, unused absolute native build path.'
}
$cmake = (Get-Command cmake.exe -CommandType Application -ErrorAction Stop).Source
$ctest = (Get-Command ctest.exe -CommandType Application -ErrorAction Stop).Source
& $cmake -S . -B $NativeOut -G 'NMake Makefiles' -DCMAKE_BUILD_TYPE=Release -DBUILD_TESTING=ON -DCMAKE_MSVC_RUNTIME_LIBRARY=MultiThreadedDLL '-DCMAKE_CXX_FLAGS=/DWIN32 /D_WINDOWS /EHsc /guard:cf /Z7' '-DCMAKE_CXX_FLAGS_RELEASE=/O2 /Ob2 /DNDEBUG /Z7' '-DCMAKE_EXE_LINKER_FLAGS=/guard:cf /DEBUG:NONE'
if ($LASTEXITCODE -ne 0) { throw 'Native TCI configure failed.' }
& $cmake --build $NativeOut
if ($LASTEXITCODE -ne 0) { throw 'Native TCI build failed.' }
$flagsPath = Join-Path $NativeOut 'CMakeFiles/teleoperation_command_interpolator.dir/flags.make'
$flags = Get-Content -LiteralPath $flagsPath -Raw -ErrorAction Stop
if ($flags -notmatch '(?im)^\s*CXX_FLAGS\s*=[^\r\n]*\s[-/]MD(?:\s|$)') {
    throw 'The native TCI library compile flags do not show the expected Release /MD runtime.'
}
$listing = @(& $ctest --test-dir $NativeOut --show-only=json-v1)
if ($LASTEXITCODE -ne 0) { throw 'CTest suite listing failed.' }
$registry = ConvertFrom-Json -InputObject ($listing -join "`n") -ErrorAction Stop
if ($registry.kind -cne 'ctestInfo' -or $registry.version.major -ne 1 -or $registry.tests -isnot [array]) {
    throw 'CTest returned an invalid JSON suite listing.'
}
# TASK-060 evidence-ledger.json identity.native_ctest.tests
$expectedNames = @(
    'InterpolatorStateMachineTests'
    'CommandInterpolatorTests'
    'CommandRingBufferTests'
    'ShutdownCoordinatorTests'
    'QuinticSegmentTests'
    'JointTrajectorySegmentTests'
    'CommandDerivativeEstimatorTests'
    'QuinticValidatorTests'
    'VirtualTimeHarnessTests'
    'RealTimeHarnessTests'
    'RunReportWriterTests'
)
$registeredNames = @($registry.tests | ForEach-Object { $_.name })
$missingNames = @($expectedNames | Where-Object { $_ -cnotin $registeredNames })
$unexpectedNames = @($registeredNames | Where-Object { $_ -cnotin $expectedNames })
if ($registeredNames.Count -ne $expectedNames.Count -or $missingNames.Count -ne 0 -or $unexpectedNames.Count -ne 0) {
    throw ("CTest registry differs from TASK-060. Registered count {0}. Missing [{1}]. Unexpected [{2}]." -f
        $registeredNames.Count, ($missingNames -join ', '), ($unexpectedNames -join ', '))
}
$registeredNames
& $ctest --test-dir $NativeOut --output-on-failure --no-tests=error
if ($LASTEXITCODE -ne 0) { throw 'Native TCI tests failed.' }
```

The fresh preflight requires the full case-sensitive suite-name set in TASK-060 `identity.native_ctest.tests`. The retained success criterion is 11 suites passed and zero failed. Archive the configure and build transcripts, effective flags, registered suite names, CTest output, `CMakeCache.txt`, `Testing/Temporary/LastTest.log`, and native library hash. A configuration mismatch, empty or unexpected registry, or failed test blocks the native gate. The separately linked `/MT` bridge has its own qualification and artifact hashes. TASK-060 corrected campaign closure (SHA-256 `5054c8bc17360c45e95c56c9792623943d2c94156a81d3017864fb76b603093a`), Corrected TCI /MD native CTest transcript (SHA-256 `c78282e7045a31b8fcd8b1594a0510406058bde3f4df0f04f133d6cbe3441387`) · Corrected TCI /MD native build configuration (SHA-256 `a7586da330a7b2da6d88d7afa7a9d80ef700d689e1a685d09a04696b32f9d1f1`)

## Historical virtual-time package

TASK-019 r5 records 11 scenarios with three repetitions each. The completed candidate archive has 33 clean launches, 11 byte-deterministic scenarios, 11 exact mechanical expectation passes, and zero recorded harness errors, retries, nonempty standard-error streams, residual processes or profiles, and nonempty sandboxes. Its bridge SHA-256 is `30f43620164df633e98d3815b15968d9e237179b79adba81c1a90654b570b35f`. The earlier characterization also had 33 clean executions but ten frozen expectation mismatches. Keep its exact-minimum-interval and trajectory-feasibility corpus issues with that earlier result. TASK-019 r5 historical virtual-time qualification summary (SHA-256 `b80348d00e7a065ed88f202125dbbb79d653d8269b23b07859baf63d687f2052`) · TASK-019 r5 historical virtual-time result inventory (SHA-256 `926959d41b66064c963a066dd18a44263c0d9b89d41f27626e9d13ec34dc5920`), [offline retained-evidence replay](../../studies/tci/virtual-time-r5/README.md), [historical characterization and correction](M3A_RELEASE_EVIDENCE.md)

From a locked checkout, `uv run python tools/verify_tci_virtual_time_archive.py`
recomputes the closed evidence inventory, validates all 33 results against the
candidate result schema, replays the eleven mechanical expectations, verifies
byte determinism and receipt linkage, and confirms retained cleanup evidence.
It emits a machine-readable evidence-root digest and replay digest. This is an
offline replay of admitted evidence, not a claim that the target was launched
again on the reviewing host.

### Fresh B05 virtual-time qualification

Use a clean, reviewed ATS Git checkout with its locked Python environment already prepared and a clean TCI checkout at `f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1`. Use an initialized Windows x64 developer shell with MSVC `19.50.35720.0`, CMake, NMake, and the matching Windows SDK. Set `$TciCheckout`, `$BridgeBuild`, and `$FreshEvidence` to absolute local paths. Use an unused out-of-tree build directory and an unused evidence directory with an existing parent outside both checkouts, the build, and retained studies. Keep their parent directories under operator control. Run and retain the separate native CTest qualification for this TCI commit, which registers ten suites. The corrected real-thread commit has a different native registry.

From the ATS root, build and hash the Release bridge. Keep the configure and build transcripts, generated compiler and flags records, and executable hash. Review the printed executable hash and set `$ApprovedBridgeSha256` to that lowercase 64-character value before running the second block.

```powershell
$ErrorActionPreference = 'Stop'
cmake -S native/tci_virtual_time_bridge -B $BridgeBuild -G 'NMake Makefiles' -DCMAKE_BUILD_TYPE=Release '-DTARGET_PROFILE=tci-virtual-time-v1.0.1-candidate' "-DTCI_SOURCE_DIR=$TciCheckout" '-DTCI_SOURCE_COMMIT=f1b804f43ee8ba5d0a1b9cee15ec3fa6e6b444d1' '-DCMAKE_CXX_FLAGS=/DWIN32 /D_WINDOWS /EHsc /guard:cf /Z7' '-DCMAKE_CXX_FLAGS_RELEASE=/O2 /Ob2 /DNDEBUG /Z7' '-DCMAKE_EXE_LINKER_FLAGS=/guard:cf /DEBUG:NONE'
if ($LASTEXITCODE -ne 0) { throw 'Bridge configure failed' }
cmake --build $BridgeBuild --target ats_tci_virtual_time_bridge
if ($LASTEXITCODE -ne 0) { throw 'Bridge build failed' }
(Get-FileHash -LiteralPath (Join-Path $BridgeBuild 'ats_tci_virtual_time_bridge.exe') -Algorithm SHA256).Hash.ToLowerInvariant()
```

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -B tools/reproduce_tci_virtual_time.py --tci-checkout $TciCheckout --bridge-build $BridgeBuild --bridge-sha256 $ApprovedBridgeSha256 --output $FreshEvidence
if ($LASTEXITCODE -ne 0) { throw 'Fresh virtual-time execution stopped. Retain the evidence and review the diagnostic.' }
```

The entry point verifies the executable bytes, candidate corpus and schemas, and generated Release `/MT` bridge and library flags. It writes `plan.json` with the exact clean ATS commit and runner byte SHA-256 before launching any child. It launches 33 isolated children, one per slot in the 11 × 3 schedule. Admission requires the mechanical expectations, complete telemetry, empty standard error, byte-identical repetitions per scenario, and zero residual processes, profiles, and sandboxes.

Retain `plan.json`, the terminal `receipt.json`, and all four files per slot in `launches/`. The request and armed record are written before the child launch. An admitted record binds the output and successful teardown. A slot with an armed record but no admitted record has an unknown outcome. A caught error or interruption records a fixed failure code in `failure.json` when the output is writable. On abrupt interruption, preserve the directory and reconcile the last armed slot before authorizing another run. A directory without a complete passed receipt is incomplete, with or without a failure record.

### Offline verification of fresh B05 evidence

From an ATS Git checkout with the recorded runner commit available locally, set `$ExpectedAtsCommit`, `$ApprovedBridgeSha256`, and `$ApprovedReceiptSha256` from the reviewed execution record. Retain those pins independently of the evidence directory. Set `$FreshEvidence` to the absolute directory path.

```powershell
$ErrorActionPreference = 'Stop'
$env:PYTHONPATH = (Join-Path (Get-Location) 'src')
.\.venv\Scripts\python.exe -B -m tools.verify_fresh_tci_virtual_time --evidence $FreshEvidence --ats-commit $ExpectedAtsCommit --bridge-sha256 $ApprovedBridgeSha256 --receipt-sha256 $ApprovedReceiptSha256
if ($LASTEXITCODE -ne 0) { throw 'Fresh B05 evidence verification failed' }
```

For a standalone source export without the recorded Git commit, add `--exported-runner-sha256 $ApprovedRunnerSha256` to the verifier invocation. Obtain the runner SHA-256 from the reviewed execution record through the same trusted channel as the ATS commit, bridge hash, and receipt hash. The verifier compares the supplied pin with the shipped runner bytes and the plan. Use an export that ships the reviewed runner bytes.

The verifier checks the runner identity, the closed file inventory, canonical requests reconstructed from the pinned corpus, child results, per-scenario determinism, and recorded teardown facts. It emits an evidence SHA-256 binding the plan, requests, results, and slot records, plus a replay SHA-256 over the ordered mechanical results. The approved receipt binds the recorded build metadata and executable digest. The verifier reads evidence without starting a bridge or observing live host cleanup. Earlier fresh evidence lacks prelaunch runner identity and slot records, so this verifier requires the new format.

## Corrected real-thread package

The retained profile is `tci-real-thread-v1.0.1-corrected`. Its separate Windows x64 bridge used MSVC `19.50.35720.0`, NMake Release, and `/MT` for the bridge and its linked TCI library. The executable byte SHA-256 is `e3fb4b7774264b48d3ed101ddd78fa62797e3bc7a7fa67deb1624180f3c96266`.

The closed schema IDs share the prefix `https://musicshaper.dev/adversarial-testing-system/tci/`.

| Schema ID suffix | Byte SHA-256 |
| --- | --- |
| `real-time-request-v1.0.1-corrected.schema.json` | `9829697bf40c4406bc6f9f59b9ec0a02dfb8911e74b3b483feade8569b5d274e` |
| `real-time-result-v1.0.1-corrected.schema.json` | `4a99c8be8b091c73fdc3288ff6e03d314608e6c5ee31e857e84a6d37acefd04c` |

For future execution, the reviewed bundle must bind the ATS candidate, TCI commit, build flags and both library identities, bridge hash, profile, probe, static policy, schemas, workload generator and seed where applicable, concrete stimulus, schedule, warmup and order rules, and analysis plan. Each accepted result must bind to its own request, slot, and receipt. A rebuild carries its own recorded executable hash. Claim byte identity only if the hashes match. Any changed executable proposed for execution requires its own reviewed identity and fresh result record.

Require execution authorization and the reviewed runner export before providing an invocation. The runner must verify zero-capability AppContainer and constrained kill-on-close Job Object isolation, run one child in an empty sandbox, and prohibit network access, inherited credentials, and automatic retries. The retained templates pin 30,000 ms per child and stream limits of 1,048,576 bytes for stdin, 4,194,304 for stdout, and 16,384 for stderr. Keep those limits and the per-case command, tick, telemetry, and launch budgets from the reviewed plan. On timeout or cancellation, use the owned teardown path, close the job, wait for the owned child, and require post-close process, profile, and sandbox verification before admitting evidence. The TASK-060 handoff requires a documented trusted local monotonic receive-time precondition before endorsing an ingress integration. TASK-060 corrected campaign evidence ledger (SHA-256 `bdb3e588962f1a827627c306891256760016639005aa8037d8373ef0d5f6bba9`); tci-real-thread-v1.0.1-corrected (canonical profile SHA-256 `88c75f794ec27ad45b962ea53be7c812eb43de04468095db8bb87c5c562691aa`) · Corrected TCI /MT performance bridge executable (SHA-256 `e3fb4b7774264b48d3ed101ddd78fa62797e3bc7a7fa67deb1624180f3c96266`), [Release plan](../PUBLIC_RELEASE_AND_REPRODUCTION.md)

These numbers identify the frozen archive. Future authorization selects the exact subset and ceilings.

| Workload | Retained bounds and outcome |
| --- | --- |
| Calibration | TASK-050 r2 used 100 messages/s and 100 ms, with five accepted starts including one warmup. TASK-050 r1 stopped at its first warmup. |
| Rate and counterbalance | TASK-051 covered 100, 300, and 500 messages/s in 21 starts. TASK-052 counterbalanced 300 messages/s in 18 starts. |
| Idle and recovery | TASK-054 covered 40, 60, and 120 ms in 21 starts. TASK-055 counterbalanced 120 ms in 18 starts. |
| Jitter and reordering | TASK-056 covered ordered 0, 5, and 15 ms jitter in 30 starts. TASK-057 covered exactly 0, 2, and 4 adjacent swaps in 30 starts. The 60 stale rejections were expected at registered indexes. |
| Sustained execution | TASK-058 used one qualification and four measured launches, 1 or 2 seconds of sustained ingress per measured run, 100 messages/s, and a 500 Hz controller. |
| Contention | TASK-059 attempted its first slot and refused during counter preflight. Neither child started. This arm is unsupported on the measured host. |

The archive records **158 planned slots, 150 attempted slots, 149 starts, 148 accepted launches, one failed launch, and one prelaunch refusal**. Of 3,514 verified deliveries, 3,454 were accepted and 60 were expected stale rejections. After excluding 24 accepted warmups, the measured subset contains 124 launches and 2,980 verified deliveries, including 48 expected stale rejections. The failed TASK-050 r1 warmup’s delivered count and independent post-close process confirmation are unavailable. Its one recorded job member came from the invalid pre-close check.

Record target behavior through command verdicts and software-state transitions. Describe sampled timings with the case, probe state, order, sample count, units, and warmup policy attached. The apparent 300 messages/s probe-on timing signal failed TASK-052’s same-sign rule across orders. The 120 ms probe effect was mixed after counterbalancing. The host refusal supplies no quiet-versus-loaded comparison. Holding is a software state. Physical motion, certified stopping, and hard-real-time performance remain outside the evidence. [Corrected TCI performance report](../whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md)

The public compact performance package retains 200 immutable JSON inputs across
24 campaign summaries. Run
`uv run python tools/verify_tci_performance_evidence.py` to reject any missing,
extra, duplicated, or changed file and emit the evidence-root and campaign-index
digests. See the [performance evidence package](../../studies/tci/performance/README.md).
Then run `uv run python tools/render_tci_performance_tables.py` to regenerate all
16 report tables and compare every cell with the reviewed whitepaper. The
renderer writes `studies/tci/performance/generated-tables.md` and emits the
comparison and generated-output digests.

## Reanalyze the retained cache studies

The current public reproduction path is the provider-free M4g analysis in Cached ATS `studies/semantic-cache/README.md`. It binds the packaged plan, corpus, 792-trial evidence stream, terminal manifest, and expected report digest. The historical M4 v3 procedure below remains available for provenance review; it is not the current release's primary cache result.

For historical M4 v3 review, use the pinned Python environment. A clean-clone qualification of that historical runtime also requires upstream source and import verification. Release URL pending (L16). Set `$Evidence` and `$Plan` to the approved evidence directory and sealed plan. Set `$AnalysisOut` to a new empty directory outside both the checkout and retained archive; do not mix analysis output with source evidence. Supply `$ExpectedAnalysisA` and `$ExpectedAnalysisB` separately from the reviewed hash inventory, and set `$ExpectedBenefit` to the reviewed benefit-summary JSON. For the retained original, the expected SHA-256 for each report is `97a37c155622eee4a5f26998c6912e24cb71ae8b77d21115c1e2857b858ffbb7` and the expected benefit file is `docs\evidence\m4-v3-cache-benefit-summary.json`. For a reviewed export, use its own expected values and benefit file. Run the block as a single submission so any error stops the procedure.

```powershell
$ErrorActionPreference = 'Stop'
if ($ExpectedAnalysisA -isnot [string] -or $ExpectedAnalysisA -notmatch '\A[0-9a-f]{64}\z' -or
    $ExpectedAnalysisB -isnot [string] -or $ExpectedAnalysisB -notmatch '\A[0-9a-f]{64}\z') {
    throw 'Supply both reviewed analysis SHA-256 values.'
}
if (-not $Evidence -or -not (Test-Path -LiteralPath $Evidence -PathType Container -ErrorAction Stop) -or
    -not $Plan -or -not (Test-Path -LiteralPath $Plan -PathType Leaf -ErrorAction Stop) -or
    -not $ExpectedBenefit -or -not (Test-Path -LiteralPath $ExpectedBenefit -PathType Leaf -ErrorAction Stop) -or
    -not $AnalysisOut -or -not (Test-Path -LiteralPath $AnalysisOut -PathType Container -ErrorAction Stop)) {
    throw 'Supply the approved evidence, plan, benefit file, and output directory.'
}

$python = (Get-Item -LiteralPath '.\.venv\Scripts\python.exe' -ErrorAction Stop).FullName
$env:PYTHONPATH = 'src'
$a = Join-Path $AnalysisOut 'analysis-a.json'
$b = Join-Path $AnalysisOut 'analysis-b.json'
if ((Test-Path -LiteralPath $a -ErrorAction Stop) -or (Test-Path -LiteralPath $b -ErrorAction Stop)) {
    throw 'Analysis output already exists.'
}

& $python -B tools\analyze_paired_live_study.py --evidence-dir $Evidence --sealed-plan $Plan --output $a
$analysisExitA = $LASTEXITCODE
if ($analysisExitA -ne 0) { throw 'Analyzer A failed.' }
if (-not (Test-Path -LiteralPath $a -PathType Leaf -ErrorAction Stop)) { throw 'Analyzer A produced no report.' }

& $python -B tools\analyze_paired_live_study.py --evidence-dir $Evidence --sealed-plan $Plan --output $b
$analysisExitB = $LASTEXITCODE
if ($analysisExitB -ne 0) { throw 'Analyzer B failed.' }
if (-not (Test-Path -LiteralPath $b -PathType Leaf -ErrorAction Stop)) { throw 'Analyzer B produced no report.' }

$actualA = (Get-FileHash -LiteralPath $a -Algorithm SHA256 -ErrorAction Stop).Hash
$actualB = (Get-FileHash -LiteralPath $b -Algorithm SHA256 -ErrorAction Stop).Hash
if ($actualA -ne $ExpectedAnalysisA) { throw 'Report A SHA-256 differs from its reviewed value.' }
if ($actualB -ne $ExpectedAnalysisB) { throw 'Report B SHA-256 differs from its reviewed value.' }
if ($actualA -ne $actualB) { throw 'The two reports differ in bytes.' }
[pscustomobject]@{ report = $a; exit = $analysisExitA; expected = $ExpectedAnalysisA; sha256 = $actualA }
[pscustomobject]@{ report = $b; exit = $analysisExitB; expected = $ExpectedAnalysisB; sha256 = $actualB }

foreach ($report in @($a, $b)) {
    $projection = @(& $python -B tools\verify_published_benefit.py --analysis $report --expected $ExpectedBenefit)
    $projectionExit = $LASTEXITCODE
    $projection
    if ($projectionExit -ne 0) { throw "Benefit projection failed for $report." }
    $result = ConvertFrom-Json -InputObject ($projection -join "`n") -ErrorAction Stop
    if ($result.status -cne 'verified') { throw "Benefit projection did not verify $report." }
}
```

Record both analyzer exits, both report SHA-256 values and their reviewed expectations, and both benefit verifier results. Preserve the reports and any diagnostics on failure.

Bind the sealed runtime identity, corpus and sealed-plan digests, and terminal evidence root before interpreting the report. The 306 measured trials yielded 102, 90, and 78 model calls and 37,649, 33,096, and 28,724 measured tokens for no cache, exact cache, and gated semantic cache, respectively. The corresponding descriptive p95 model-call latencies were 5,875, 5,578, and 5,328 ms. The measured effects concern the advisory workload. Currency savings and TCI execution effects were unmeasured in M4 v3. M4 v3 published benefit projection (SHA-256 `5c5b17a6784af03cf35f37388efe8ac0b8a87c7b54fb1c782ab539bba6541041`) · M4 v3 independent advisory analysis (SHA-256 `97a37c155622eee4a5f26998c6912e24cb71ae8b77d21115c1e2857b858ffbb7`) · M4 v3 terminal evidence root (canonical manifest root SHA-256 `1ae95fc997c0835c11486d03afa127858c710d93fb6fa34a41b19d06ab14bd3e`)

## Close the clean-clone gate

1. Obtain the approved release candidates and reviewed evidence export. Use new checkout and output directories. Confirm each pin and clean status before installing or building. Verify the historical study’s upstream pin using the approved source and import verification procedure. Release URL pending (L18). Cached ATS already declares and locks the optional upstream artifact; stop gated-semantic qualification on any artifact, dependency-closure, or installed-module-origin mismatch. Obtain authorization for any dependency fetch. Recheck artifact bytes and export provenance after scrubbing, with the local originals preserved.
2. In each approved ATS root, use the checked-in CI commands for that candidate. The retained vanilla workflow pins `uv` `0.9.13` and runs `uv lock --check`, `uv sync --locked --all-groups`, `uv run python -m pytest tests -q -p no:cacheprovider`, `uv run ruff check .`, and `uv run mypy --strict src/adversarial_testing`. Also run `git diff --check` and the release bundle’s reviewed link check. The export needs to identify the public link-check entry point. TASK-061’s 12 local handoff link checks apply to its own package.
3. Run the model-free fixture and replay, the native qualification, and the applicable offline archive checks. Run only separately authorized bridge stages after their identity, isolation, and cleanup preflights pass. Record unsupported or unauthorized stages as such.
4. Retain one signed review record with the candidate IDs, tool versions, commands and working directories, exit codes, pass, fail and skip counts and reasons, hashes, expected and unexpected outcomes, retries, and applicable cleanup results. Stop at identity drift, a broken link, incomplete evidence, uncontrolled output, failed cleanup, or an unsupported host reading. Retain the failure and record the disposition before any authorized retry.

The rollout document supplies the reviewed release pins, export and link-check entry points, and publication approval. The independent operator teach-back remains a separate gate. Retain the fresh-context guide, safe fixture transcript, evidence digests, cleanup interpretation, and Atlas review before marking that gate complete. [Release handoff](../PUBLIC_RELEASE_AND_REPRODUCTION.md), [Operator teach-back protocol](../operator/TEACH_BACK_VALIDATION.md#protocol)
