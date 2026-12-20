# Model-Free M1 Acceptance

## Scope

M1 is a deterministic, local vertical slice of ATS Core. It exercises the
integrated campaign kernel, fake target, mechanical oracle, schema validation,
evidence store, replay reader, and command-line interface. It makes no model,
provider, network, TCI runtime, cache, robot, or hardware claim.

## Acceptance Guarantees

The accepted implementation must demonstrate all of the following with the
committed model-free fixture and independent regression pack:

- campaign selection and scheduling are stable under input permutation;
- case, step, elapsed-time, artifact-byte, and failure budgets terminate with
  explicit bounded reasons;
- canonical JSON bytes, content digests, persisted records, and replay state
  are deterministic for identical inputs;
- evidence mutation, truncation, reordering, digest rewriting, and orphaned or
  unsafe paths fail closed;
- evidence roots and owned paths cannot escape through traversal or symlinks;
- missing or mismatched evidence cannot become a passing oracle conclusion;
- the M1 source tree has no model, graph, DSPy, semantic-cache, HTTP, socket,
  subprocess, TCI runtime, or hardware integration dependency.

These guarantees cover only the fake target and mechanical oracle operating on
local fixture data. They do not establish quality, safety, or compatibility for
any live model, provider, network service, TCI command stream, robot, or other
mutable external system.

## Verification Commands

From the public ATS root, set `$Python` to the Python executable in the
prepared frozen-lock environment. Run these focused checks as one PowerShell
submission:

```powershell
$ErrorActionPreference = 'Stop'
& $Python -IB -m pytest -q -p no:cacheprovider tests/e2e/test_model_free_campaign.py tests/regression/test_model_free_isolation.py tests/regression/test_evidence_tampering.py tests/regression/test_path_confinement.py tests/regression/test_budget_boundaries.py tests/regression/test_determinism.py
if ($LASTEXITCODE -ne 0) { throw 'Model-free acceptance tests failed' }
```

## Public fixture and evidence

The [committed M1 fixture](../../examples/model-free/campaign.json) and its
[end-to-end tests](../../tests/e2e/test_model_free_campaign.py) are part of the
public source. Use [Fixture Cards A and B](../operator/FIXTURE_CARDS.md) for a
reviewed Git checkout. The [M1 release evidence](M1_RELEASE_EVIDENCE.md)
records the historical demonstration and its expected outcomes.

For a standalone source export, use the same locked interpreter with an unused
absolute `$EvidenceRoot` outside the export in operator-controlled scratch.
Run the fixture once, replay that root, and compare the evidence inventories
before and after replay. Keep the transcript outside the evidence store.

```powershell
$ErrorActionPreference = 'Stop'
if ($EvidenceRoot -notmatch '\A[A-Za-z]:[\\/]') { throw 'Use an absolute local evidence path' }
$EvidenceRoot = [IO.Path]::GetFullPath($EvidenceRoot)
$sourceRoot = (Get-Location).ProviderPath.TrimEnd('\')
if ($EvidenceRoot -ieq $sourceRoot -or
    $EvidenceRoot.StartsWith($sourceRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'Use an evidence directory outside the export'
}
if (!(Test-Path -LiteralPath (Split-Path -Parent $EvidenceRoot) -PathType Container) -or
    (Test-Path -LiteralPath $EvidenceRoot)) { throw 'Use an unused external evidence directory' }
& $Python -IB -m adversarial_testing run --campaign examples/model-free/campaign.json --run-id campaign-model-free-m1 --evidence-root $EvidenceRoot
if ($LASTEXITCODE -ne 0) { throw 'Fixture stopped before replay' }
$before = @(Get-ChildItem -LiteralPath $EvidenceRoot -File -Recurse | Sort-Object FullName | Get-FileHash)
& $Python -IB -m adversarial_testing replay --run-id campaign-model-free-m1 --evidence-root $EvidenceRoot
if ($LASTEXITCODE -ne 0) { throw 'Replay failed' }
$after = @(Get-ChildItem -LiteralPath $EvidenceRoot -File -Recurse | Sort-Object FullName | Get-FileHash)
if ($before.Count -ne 15 -or $after.Count -ne 15 -or
    (Compare-Object $before $after -Property Path, Hash)) { throw 'Evidence inventory mismatch' }
```

Expect both commands to report completion, four cases and 13 records, and the
same semantic digest. Keep the fresh run evidence with the test transcript so
another reviewer can check the result.

## Residual Risks

- SHA-256 evidence chains detect local mutation but are not a signed or remote
  attestation mechanism.
- Filesystem behavior can vary across platforms; symlink tests may be skipped
  only when the host cannot create the required fixture.
- Deterministic fake adapters do not model latency, concurrency, partial
  delivery, provider errors, or nondeterministic model output.
- Static import isolation cannot prove that future external integrations are
  secure; each later integration requires its own contract and adversarial
  campaign.

## Human Gate

M1 may be accepted only after an independent reviewer confirms the focused and
full suites pass, the retained run stays within the fixture scope, the acceptance claims remain
bounded to model-free behavior, and all retained evidence is internally
consistent. Integration, publication, live-system execution, and progression
to model-backed stages remain explicit human decisions.
