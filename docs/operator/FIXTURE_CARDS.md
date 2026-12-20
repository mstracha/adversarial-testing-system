# ATS operator fixture cards

Use these cards after the campaign owner approves the exercise and the preflight checks pass. The M1 commands use the Base ATS fake target and mechanical oracle in-process. They have no bridge, worker, provider, cache dependency, network, or hardware path.

## A. Model-free M1 run and replay

**Inputs and bounds.** One `run` and one `replay`. Use the approved Base ATS checkout, a Python 3.12 environment prepared from its reviewed lock, and the committed `examples/model-free/campaign.json`. The fixture declares four cases, four steps, 4,096 artifact bytes, a 1,000 ms virtual elapsed-time budget, and a two-case-failure budget. The CLI uses a fixed fixture clock, so the elapsed budget is a virtual fixture value.

From the approved Base ATS root in PowerShell 7, record the full checkout commit, checkout status, and locked Python version. Set `$ScratchRoot` to the approved, existing absolute local scratch directory outside the checkout. Use its ordinary drive-letter spelling and private scratch with no concurrent writers. Set `$ExpectedFixtureSha256` to the reviewed fixture hash. The retained model-free fixture byte SHA-256 is `e0acca8f68f681206121afe34ce97e187b1c4cf44c79e1e716c2d53ea9729a09`. Use the reviewed hash for a fixture export.

Card A is the canonical executable procedure for this fixture. Run the whole block as one submission. It verifies the qualified code ancestry, clean checkout, CPython 3.12, installed ATS 1.0.0 metadata, release lock bytes, fixture bytes, and fixed `campaign-model-free-m1` ID. It creates a fresh exercise directory under approved scratch and places the evidence store and both inventory files inside that directory. Keep the operator transcript outside the store. The supplied environment must already have been prepared from the reviewed lock; Card A deliberately does not fetch dependencies or require `uv` on PATH. Any exception stops the procedure. Preserve the transcript and files on refusal or failure.

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false

    function Assert-CardEntry([IO.FileSystemInfo] $Item) {
        if (($Item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $Item.LinkType) {
            throw "Unexpected link or reparse point: $($Item.FullName)"
        }
    }

    function Get-CardDirectory([string] $Path) {
        $directory = Get-Item -LiteralPath $Path -Force
        if ($directory -isnot [IO.DirectoryInfo]) { throw "Expected a directory: $Path" }
        for ($parent = $directory; $null -ne $parent; $parent = $parent.Parent) {
            Assert-CardEntry (Get-Item -LiteralPath $parent.FullName -Force)
        }
        $directory
    }

    function Get-CardInventory([string] $Root) {
        $store = Get-CardDirectory $Root
        $pending = [Collections.Generic.Stack[IO.DirectoryInfo]]::new()
        $pending.Push($store)
        $inventory = @(while ($pending.Count -gt 0) {
            $directory = Get-CardDirectory ($pending.Pop().FullName)
            foreach ($item in (Get-ChildItem -LiteralPath $directory.FullName -Force)) {
                Assert-CardEntry $item
                $path = [IO.Path]::GetRelativePath($store.FullName, $item.FullName).Replace('\', '/')
                if ($item -is [IO.DirectoryInfo]) {
                    $pending.Push($item)
                    [pscustomobject]@{ path = $path; kind = 'directory'; sha256 = $null }
                } elseif ($item -is [IO.FileInfo]) {
                    $sha = (Get-FileHash -LiteralPath $item.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
                    [pscustomobject]@{ path = $path; kind = 'file'; sha256 = $sha }
                } else {
                    throw "Unexpected evidence entry: $path"
                }
            }
        })

        if ($inventory.Count -ne $expectedPaths.Count -or
            @($inventory | Where-Object kind -CEQ 'directory').Count -ne 3 -or
            (Compare-Object -ReferenceObject $expectedPaths -DifferenceObject @($inventory.path) -CaseSensitive)) {
            throw 'Unexpected evidence layout. Preserve the store and stop.'
        }
        $inventory | Sort-Object -Property path -CaseSensitive
    }

    $checkout = Get-CardDirectory (Get-Location).ProviderPath
    $qualifiedCodeAncestor = 'bcec0e859598b7e2ba62ac9ea2d0bf72dbf82524'
    $head = @(& git -C $checkout.FullName rev-parse HEAD)
    if ($LASTEXITCODE -ne 0 -or $head.Count -ne 1 -or $head[0] -notmatch '\A[0-9a-f]{40}\z') {
        throw 'Unable to bind the checkout commit.'
    }
    & git -C $checkout.FullName merge-base --is-ancestor $qualifiedCodeAncestor $head[0]
    if ($LASTEXITCODE -ne 0) { throw 'The checkout does not contain the qualified code candidate.' }
    $status = @(& git -C $checkout.FullName status --porcelain=v1 --untracked-files=all)
    if ($LASTEXITCODE -ne 0 -or $status.Count -ne 0) { throw 'The checkout is not clean.' }
    if ($ScratchRoot -isnot [string] -or $ScratchRoot -notmatch '\A[A-Za-z]:[\\/]') {
        throw 'Set the approved, existing absolute local scratch directory.'
    }
    $scratch = Get-CardDirectory ([IO.Path]::GetFullPath($ScratchRoot))
    $checkoutPath = $checkout.FullName.TrimEnd([char[]]'\/')
    $scratchPath = $scratch.FullName.TrimEnd([char[]]'\/')
    if ($scratchPath -ieq $checkoutPath -or
        $scratchPath.StartsWith($checkoutPath + '\', [StringComparison]::OrdinalIgnoreCase)) {
        throw 'Scratch must be outside the checkout.'
    }

    $fixtureFolder = Get-CardDirectory (Join-Path $checkout.FullName 'examples\model-free')
    $fixture = Get-Item -LiteralPath (Join-Path $fixtureFolder.FullName 'campaign.json') -Force
    if ($fixture -isnot [IO.FileInfo]) { throw 'The fixture must be a file.' }
    Assert-CardEntry $fixture
    if ($ExpectedFixtureSha256 -isnot [string] -or $ExpectedFixtureSha256 -notmatch '\A[0-9a-f]{64}\z') {
        throw 'Set the approved fixture byte SHA-256 before execution.'
    }
    $fixtureBytes = [IO.File]::ReadAllBytes($fixture.FullName)
    $fixtureHash = [Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($fixtureBytes)).ToLowerInvariant()
    if ($fixtureHash -ine $ExpectedFixtureSha256) { throw 'Fixture byte SHA-256 mismatch.' }
    $fixtureDocument = [Text.UTF8Encoding]::new($false, $true).GetString($fixtureBytes) | ConvertFrom-Json -AsHashtable
    $runId = 'campaign-model-free-m1'
    if ($fixtureDocument.campaign.campaign_id -isnot [string] -or
        $fixtureDocument.campaign.campaign_id -cne $runId) {
        throw 'Fixture campaign_id must equal campaign-model-free-m1.'
    }

    $python = Get-Item -LiteralPath (Join-Path $checkout.FullName '.venv\Scripts\python.exe') -Force
    if ($python -isnot [IO.FileInfo]) { throw 'The approved Python executable is unavailable.' }
    $pythonVersion = @(& $python.FullName -c 'import sys; print(".".join(map(str, sys.version_info[:3])))')
    if ($LASTEXITCODE -ne 0 -or $pythonVersion.Count -ne 1 -or $pythonVersion[0] -notmatch '\A3\.12\.\d+\z') {
        throw 'The approved Python executable is not CPython 3.12.'
    }
    $lock = Get-Item -LiteralPath (Join-Path $checkout.FullName 'uv.lock') -Force
    Assert-CardEntry $lock
    $lockHash = (Get-FileHash -LiteralPath $lock.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
    if ($lockHash -cne 'd0596bfe56b841e6f02e215004e050ccb7b3919ec8e4aaa0219235d48b6eac99') {
        throw 'uv.lock differs from the qualified release lock.'
    }
    $installedVersion = @(& $python.FullName -c 'import importlib.metadata as m; print(m.version("adversarial-testing-system"))')
    if ($LASTEXITCODE -ne 0 -or $installedVersion.Count -ne 1 -or $installedVersion[0] -cne '1.0.0') {
        throw 'The installed ATS distribution is not the qualified 1.0.0 environment. Run the frozen-lock sync before Card A.'
    }
    "Checkout commit: $($head[0])"
    "Python version: $($pythonVersion[0])"
    "Installed ATS version: $($installedVersion[0])"
    "uv.lock SHA-256: $lockHash"

    $exercisePath = Join-Path $scratch.FullName ('model-free-' + [guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $exercisePath) { throw 'The exercise directory already exists.' }
    [void][IO.Directory]::CreateDirectory($exercisePath)
    $exercise = Get-CardDirectory $exercisePath
    if ($exercise.Parent.FullName -ine $scratch.FullName) {
        throw 'The exercise directory is outside approved scratch.'
    }
    $evidence = Join-Path $exercise.FullName 'evidence'
    if (Test-Path -LiteralPath $evidence) { throw 'The evidence root already exists.' }
    "Evidence root: $evidence"
    "Fixture SHA-256: $fixtureHash"

    $campaignKey = [Convert]::ToHexString(
        [Security.Cryptography.SHA256]::HashData([Text.Encoding]::UTF8.GetBytes($runId))
    ).ToLowerInvariant()
    $expectedPaths = @('manifest.jsonl', 'records', "records/$campaignKey", 'results', "results/$campaignKey.json")
    $expectedPaths += @(for ($sequence = 0; $sequence -lt 13; $sequence++) {
        'records/{0}/{1:D12}.json' -f $campaignKey, $sequence
    })

    $previousPythonPath = [Environment]::GetEnvironmentVariable('PYTHONPATH', 'Process')
    try {
        $env:PYTHONPATH = Join-Path $checkout.FullName 'src'
        $run = @(& $python.FullName -B -m adversarial_testing run --campaign $fixture.FullName --run-id $runId --evidence-root $evidence)
        $runExit = $LASTEXITCODE
        "Run exit: $runExit"
        $run
        if ($runExit -ne 0) { throw 'Fixture refused or failed. Preserve the transcript and store.' }

        $summary = "campaign=$runId disposition=completed stop_reason=work_complete cases=4+0/4 pass=1 violation=1 insufficient_evidence=1 records=13 semantic_digest="
        if ($run.Count -ne 1 -or $run[0] -cnotmatch ('\Arun ' + [regex]::Escape($summary) + '[0-9a-f]{64}\z')) {
            throw 'Unexpected fixture summary or semantic digest. Stop before replay.'
        }

        $before = @(Get-CardInventory $evidence)
        $beforeJson = ConvertTo-Json -InputObject $before -Compress
        Set-Content -LiteralPath (Join-Path $exercise.FullName 'before-replay.json') -Encoding utf8NoBOM -Value $beforeJson

        $replay = @(& $python.FullName -B -m adversarial_testing replay --run-id $runId --evidence-root $evidence)
        $replayExit = $LASTEXITCODE
        "Replay exit: $replayExit"
        $replay
        $after = @(Get-CardInventory $evidence)
        $afterJson = ConvertTo-Json -InputObject $after -Compress
        Set-Content -LiteralPath (Join-Path $exercise.FullName 'after-replay.json') -Encoding utf8NoBOM -Value $afterJson

        if ($replayExit -ne 0) { throw 'Replay refused or failed. Preserve the transcript and store.' }
        if ($beforeJson -cne $afterJson) { throw 'Evidence byte inventory changed during replay.' }
        if ($replay.Count -ne 1 -or $replay[0] -cne ('replay ' + $run[0].Substring(4))) {
            throw 'Replay summary or semantic digest differs from the fixture result.'
        }
        'Fixture and replay verified. Both evidence inventories match.'
    } finally {
        [Environment]::SetEnvironmentVariable('PYTHONPATH', $previousPythonPath, 'Process')
    }
}
```

A successful run and replay each exit `0` and report `completed / work_complete`, four executed cases, one pass, one violation, one insufficient-evidence outcome, and thirteen events. The bound result records the fourth case's declared `target_error`. The script checks the manifest, thirteen event files, and one result file by exact relative path and byte SHA-256. It also checks the store directory layout, matching semantic digests, and matching summaries. Keep both inventory files and both command exits. Record the checkout, Python, and lock identities printed by the card. This in-process exercise starts no bridge, worker, AppContainer, sandbox, network client, or hardware path; those cleanup checks are inapplicable unless an unexpected child or resource appears. The operator must interrupt and preserve the transcript if either CLI command has not returned within 30 seconds; this card records but does not claim a hard real-time bound. Stop and reconcile any unexpected child or isolation resource before reporting cleanup. The historical M1 golden digest belongs to baseline `b9b53e897140beb908471212a1f3f2f4934237f4`. Capture an independent receipt for the frozen candidate. [Fixture README](../../examples/model-free/README.md) · [CLI implementation](../../src/adversarial_testing/cli/main.py) · [Fixture end-to-end checks](../../tests/e2e/test_model_free_campaign.py) · [Historical M1 release evidence](../operations/M1_RELEASE_EVIDENCE.md)

## B. Controlled refusal on copied evidence

Use a successful Card A store as the source. Before changing anything, verify the original inventory, copy the complete store to a new approved sibling directory, check the copy's resolved path, and verify that the copied bytes match. Remove the complete final line of the copy's `manifest.jsonl`, retaining the newline after the preceding line and leaving the result file in place. Verify the copy's byte inventory differs only in `manifest.jsonl`. Preserve the original and its inventory. Replay once against the copy using the same fixed run ID. Set `$CardAExercise` to Card A's exercise directory and run this complete block from the same approved checkout:

```powershell
& {
    $ErrorActionPreference = 'Stop'
    $PSNativeCommandUseErrorActionPreference = $false
    $source = (Resolve-Path -LiteralPath (Join-Path $CardAExercise 'evidence')).Path
    $copy = Join-Path (Split-Path -Parent $source) ('evidence-refusal-' + [guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $copy) { throw 'Refusal copy already exists.' }
    if (@(Get-ChildItem -LiteralPath $source -Recurse -Force | Where-Object {
        ($_.Attributes -band [IO.FileAttributes]::ReparsePoint) -or $_.LinkType
    }).Count -ne 0) { throw 'Source evidence contains a link or reparse point.' }
    Copy-Item -LiteralPath $source -Destination $copy -Recurse

    function Get-FileInventory([string] $Root) {
        @(Get-ChildItem -LiteralPath $Root -File -Recurse | ForEach-Object {
            [pscustomobject]@{
                path = [IO.Path]::GetRelativePath($Root, $_.FullName).Replace('\', '/')
                sha256 = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash.ToLowerInvariant()
            }
        } | Sort-Object path)
    }
    $sourceFiles = Get-FileInventory $source
    $copyFiles = Get-FileInventory $copy
    if ((ConvertTo-Json $sourceFiles -Compress) -cne (ConvertTo-Json $copyFiles -Compress)) {
        throw 'Copied evidence does not match the source.'
    }

    $manifest = Join-Path $copy 'manifest.jsonl'
    $utf8 = [Text.UTF8Encoding]::new($false, $true)
    $text = $utf8.GetString([IO.File]::ReadAllBytes($manifest))
    if (-not $text.EndsWith("`n", [StringComparison]::Ordinal)) {
        throw 'Manifest does not end with a newline.'
    }
    $withoutTerminalNewline = $text.Substring(0, $text.Length - 1)
    $previousNewline = $withoutTerminalNewline.LastIndexOf("`n", [StringComparison]::Ordinal)
    if ($previousNewline -lt 0) { throw 'Manifest has no complete preceding line.' }
    [IO.File]::WriteAllText($manifest, $text.Substring(0, $previousNewline + 1), $utf8)

    $copyFilesAfter = Get-FileInventory $copy
    $changed = @($copyFilesAfter | Where-Object {
        $original = $sourceFiles | Where-Object path -CEQ $_.path
        $original.Count -ne 1 -or $original.sha256 -cne $_.sha256
    } | ForEach-Object path)
    if ($changed.Count -ne 1 -or $changed[0] -cne 'manifest.jsonl') {
        throw 'The refusal copy differs outside manifest.jsonl.'
    }

    $python = (Resolve-Path -LiteralPath '.\.venv\Scripts\python.exe').Path
    $previousPythonPath = $env:PYTHONPATH
    try {
        $env:PYTHONPATH = (Resolve-Path -LiteralPath 'src').Path
        $output = @(& $python -B -m adversarial_testing replay --run-id campaign-model-free-m1 --evidence-root $copy 2>&1)
        $exit = $LASTEXITCODE
        $output
        "Controlled refusal exit: $exit"
        if ($exit -ne 6) { throw 'Expected replay-integrity exit 6.' }
        if (($output -join "`n") -notmatch 'result file is not listed in manifest\.jsonl') {
            throw 'Expected unlisted-result diagnostic was not observed.'
        }
        $sourceFilesAfter = Get-FileInventory $source
        if ((ConvertTo-Json $sourceFiles -Compress) -cne (ConvertTo-Json $sourceFilesAfter -Compress)) {
            throw 'Original evidence changed during the controlled refusal.'
        }
        $copyInventoryPath = Join-Path $CardAExercise 'refusal-copy-inventory.json'
        if (Test-Path -LiteralPath $copyInventoryPath) { throw 'Refusal inventory output already exists.' }
        ConvertTo-Json $copyFilesAfter -Compress | Set-Content -LiteralPath $copyInventoryPath -Encoding utf8NoBOM
        "Original evidence unchanged. Refusal-copy inventory: $copyInventoryPath"
    } finally {
        $env:PYTHONPATH = $previousPythonPath
    }
}
```

Require exit `6` with an evidence-integrity refusal. When the complete final manifest line is removed, `result file is not listed in manifest.jsonl: results/...` is an expected diagnostic. The result bytes remain in `results/` after their manifest entry is removed. Retain the altered manifest hash, copy inventory, exit code, and refusal transcript. Rehash the original and compare it to its inventory. Stop for review on a different exit code, a diagnostic unrelated to the intended integrity failure, or a changed original. Preserve both roots. [Evidence-store integrity checks](../../src/adversarial_testing/evidence/store.py)

| M1 exit | Meaning |
| ---: | --- |
| 0 | Successful campaign completion or replay of a completed campaign |
| 2 | Command usage error |
| 3 | Input validation error or rejected campaign |
| 4 | Execution error or non-success terminal disposition other than rejection |
| 5 | Evidence-root or retention failure, including a reused run root |
| 6 | Replay failure, including invalid, missing, or truncated retained evidence |
| 7 | Unexpected internal fault |

[CLI exit handling](../../src/adversarial_testing/cli/main.py) · [Copied-evidence refusal test](../../tests/e2e/test_model_free_campaign.py)

## C. Offline review of archived runs

Use the archive verifier supplied with the approved evidence export. This exercise evaluates retained records and launches neither the fixture nor the bridge. Expect a verified disposition with the historical virtual-time result and receipt counts. On any identity or hash mismatch, stop and preserve the evidence and diagnostic. The repository-owned [historical archive verifier](../../studies/tci/virtual-time-r5/README.md) is the local review entry point; bind its immutable public URL only after release approval.

The earlier three-arm semantic-cache qualification (internal identifier `M4 v3`) binds [GatedSemanticCache](https://github.com/mariadb-JagsR/gated-semantic-cache) `0.1.0` at commit `06a8dc22358ab3aef35dbe41af18f6dac1890477`. The current Cached ATS candidate has a declared, locked, and clean-clone-qualified packaged integration. Its `studies/semantic-cache/README.md` gives the exact provider-free reanalysis command for the final trace-compatible study (internal identifier `M4g`) and expected report digest `a760ec4acc9e8744d90e985d180d054dc015d70a913f46f019de1a71678c359e`. Standard ATS and deterministic exact-cache operation do not require the Jags wheelhouse. A supplied but mismatched artifact, dependency closure, or module origin is a stop condition for gated-semantic mode, not a fallback. [Jags pin and packaging gate](REPOSITORY_AND_VERSION_MAP.md#required-upstream-identity-for-gated-semantic-cache) · Final trace-compatible study result in the separately released Cached ATS repository (immutable URL bound after release approval) · M4 v3 sealed runtime identity (canonical runtime identity SHA-256 `529bbe1f41467c47171679410ceb2490de1ae442e066178b893a1d8e7c53f3be`)

### Launch and delivery accounting

| Measure | Corrected campaign |
| --- | ---: |
| Planned slots | 158 |
| Attempted slots | 150 |
| Bridge starts | 149 |
| Accepted launches | 148 |
| Failed after launch | 1 |
| Refused before launch | 1 |
| Unattempted slots | 8 |
| Accepted warmups excluded | 24 |
| Verified deliveries / accepts / expected stale rejections | 3,514 / 3,454 / 60 |
| Measured launches | 124 |
| Measured deliveries / accepts / expected stale rejections | 2,980 / 2,932 / 48 |

The failed warmup's delivery count is unavailable. Its four synthetic aborted-step entries add no launches. TASK-060 corrected campaign evidence ledger (SHA-256 `bdb3e588962f1a827627c306891256760016639005aa8037d8373ef0d5f6bba9`)

### Two cleanup examples

- **TASK-050 r1:** The warmup started. The receipt reported `adapter_failure`, `cleanup_failure`, and one job process at the invalid pre-close check. It reported no profile or sandbox residual. Independent post-close process confirmation is unavailable. TASK-050 r2 closed the job and waited on the owned native child before admitting zero residuals. TASK-050 r1 failed warmup receipt set (SHA-256 `b12939bc9e238714c5c1a0fe2da94d2cada76bd6a702de9ef2f01d89a397b763`) · TASK-050 r2 post-fix receipt set (SHA-256 `2eed6a194e25af3ef74433849f9e4e8814a1ad34f85818311a06d4973aab200a`)
- **TASK-059 r1:** The quiescence gate refused with `processor_counter_invalid` before the bridge or worker started. The terminal record lists zero residual bridge processes, workers, profiles, sandboxes, and worker scratch directories. The host diagnostics support an unsupported contention disposition at the frozen cadence. No matched quiet/loaded or affinity effect is available. TASK-059 prelaunch refusal receipt set (SHA-256 `02e8e9f933ef12c01432e8cd779ec98f26c8109d53ccddbaa4e5d26e72c4bb9a`) · TASK-059 counter qualification unsupported finding (SHA-256 `84be53988f1f680b1a5e3c36b42fc20376d9ad08323e8b1e8b98c772d47e4ec3`)

### Four kinds of claims

| Kind | What to report |
| --- | --- |
| Demonstrated behavior | TASK-057's scheduled 0/2/4 adjacent swaps yielded 420 accepts and 60 expected stale rejections in 480 deliveries. All 30 runs ended `Running` without a fault. `Holding` is a TCI software state, including the endpoint state in the short sustained runs. |
| Descriptive performance | TASK-058's four measured short runs had p99 controller lateness from 0.5946 to 0.7367 ms. One run skipped two periods. The tested case used 100 messages/s and a 500 Hz controller with 1 or 2 seconds of sustained ingress plus observation windows. |
| Instrumentation and order | The fixed-order 300 messages/s TASK-051 signal failed to reproduce under the TASK-052 criterion in both orders. TASK-055's counterbalanced 120 ms recovery-latency direction was mixed. |
| Unsupported scope | Physical motion, certified stops, hard-real-time guarantees, conditional worst-case bounds, and a corrected quiet/loaded effect remain outside the retained evidence. |

[Corrected TCI findings](../whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md) · TASK-058 sustained probe-off observations (SHA-256 `76a18424e33993a166711147c2d2401d4d96cd66440700de778531ac51342895`) · TASK-052 counterbalanced 300 messages/s analysis (SHA-256 `e91e7da231acd850d652c9230e32a4bf24db7d5948695db32a8ffd0db5a9994f`) · TASK-055 counterbalanced 120 ms recovery analysis (SHA-256 `116284d50b936fe926171922d805d3cf4aba3d094ac2b12c7531408328f4ba9a`)
