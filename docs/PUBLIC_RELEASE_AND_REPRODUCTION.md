# Public Release and Reproduction Plan

The private release-control manifest and internal review checklist govern the
release candidate but are intentionally absent from the sanitized public
export. Complete that review before creating permanent artifact URLs or
release tags.

## Purpose

This document is the release gate for publishing the vanilla Adversarial Testing System (ATS) and reproducing the bounded TCI study described in `docs/whitepapers/ATS_TCI_WHITEPAPER.md` and the measured operating profile in `docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md`.

Publication is not complete merely because the source tree is public. A release is complete only when a clean clone can verify the software, reconstruct the pinned target, run the documented software-only campaign, and compare its results with a reviewed evidence manifest.

## Intended repositories

1. **Teleoperation Command Interpolator (TCI)** publishes the reviewed target source, architecture, build instructions, native tests, and corrected `v1.0.1` release.
2. **Base ATS** is this repository. It owns the deterministic kernel, typed model boundary, LangGraph and DSPy integration, TCI adapters, mechanical oracles, replay, and the TCI case study.
3. **Cached ATS** is a separate repository derived from the same history. It defaults to caching disabled, adds exact and gated-semantic model-call reuse around the advisory model boundary, and owns the sanitized semantic-cache study and reproduction evidence.

Release in that order. The repositories must use explicit version and commit references, keep evidence roots separate, and never imply that caching is required by Base ATS. The standalone cache-study checkout remains an internal research workspace; its reviewed, sanitized study package is published beneath `studies/semantic-cache/` in Cached ATS.

## Qualification already completed locally

Earlier frozen candidates completed the major local gates recorded in the
private release-control manifest:

- the TCI `v1.0.1` candidate passed a clean MSVC Release build and 11/11 CTest
  suites, and its publishable tree and MIT license were reviewed;
- the ATS candidate passed frozen-lock reconstruction, tests, Ruff, strict mypy,
  sanitized-export verification, retained-evidence verification, documentation
  link checks, and the repository-owned B05 virtual-time qualification;
- the Cached ATS candidate passed frozen-lock reconstruction, its full product
  suite, real-wheel integration checks, sanitized-export verification, and
  deterministic reanalysis of the packaged semantic-cache study; and
- a fresh-context operator completed the model-free fixture, replay, controlled
  evidence refusal, semantic-cache reanalysis, and cleanup interpretation on
  the same host.

These records remain evidence for the reviewed checkpoints. They do not qualify
the final edited trees automatically. Any source, documentation, generated
artifact, dependency, or release-identity change creates a new candidate and
requires the affected final gates to run again.

## Remaining final release gates

1. **Freeze exact candidates.** Finish the reader-facing edits; commit the TCI,
   ATS, and Cached ATS candidates; record their full commits, trees, package
   versions, dependency locks, generated-artifact hashes, and evidence bindings
   in the private release-control manifest.
2. **Complete owner review.** Close the internal review checklist and record
   Mark Strachan's explicit approval of the final frozen candidates. Completing
   a human read-through does not by itself authorize a push, tag, release, or
   website deployment.
3. **Create final sanitized exports.** Run each exporter from its clean exact
   candidate. Recheck secrets, private paths, ignored state, history, local
   links, excluded internal records, redistribution rights, licenses, notices,
   and the public evidence inventory. ATS and Cached ATS must be created from
   their verified sanitized exports rather than by pushing the internal
   operational histories.
4. **Establish the release repositories and CI.** TCI remains MIT. ATS and
   Cached ATS use GPL-3.0-only with alternative commercial licensing available
   from Mark Strachan through <https://www.mark-strachan.com>. Configure Python
   3.12 tests, Ruff, strict mypy, lock validation, documentation-link checks,
   public-export verification, and the applicable C++ build and CTest jobs.
5. **Bind public links and regenerate publications.** Once repository names,
   release versions, and immutable artifact locations are fixed, replace the
   approved URL placeholders, rebuild every reader-facing PDF, verify source
   provenance and passive content, and check every final link against the
   published location.
6. **Verify the exact public layouts.** Clone the final public candidates into
   clean environments and rerun the documented build, test, export, evidence,
   and reproduction commands. Record exact pass, skip, tool-version, commit,
   tree, and artifact counts in the release notes.
7. **Complete the independent operator gate.** Repeat the operator workflow on
   the final public layout in required CI or a clean second-machine Windows
   environment. Retain the guide, fixture and replay receipts, controlled
   refusal, cleanup interpretation, and owner disposition.
8. **Stage the evidence and publication artifacts.** Attach the scrubbed frozen
   plans, manifests, per-scenario results, evidence digests, whitepapers, design
   PDFs, and reproduction summaries required by the claim crosswalks. Verify
   every attachment against the final release manifest.
9. **Authorize and publish in order.** Obtain explicit owner authorization for
   each public push and release action. Publish TCI `v1.0.1`, then ATS `v1.0.0`,
   then Cached ATS `v1.0.0`; verify the live repositories and release assets;
   only then deploy the central website entry point.

No private credentials, provider keys, host-specific access-control state, absolute local paths, or unreviewed model transcripts belong in the public repository or evidence bundle.

## Clean-clone verification

From the repository root, with Python 3.12 and `uv` installed:

```powershell
$ErrorActionPreference = 'Stop'
uv sync --locked --all-groups
if ($LASTEXITCODE -ne 0) { throw 'Locked dependency sync failed' }
uv run --no-sync python -m pytest -q -p no:cacheprovider
if ($LASTEXITCODE -ne 0) { throw 'Python tests failed' }
uv run --no-sync ruff check .
if ($LASTEXITCODE -ne 0) { throw 'Ruff failed' }
uv run --no-sync mypy --strict src
if ($LASTEXITCODE -ne 0) { throw 'mypy failed' }
uv lock --check
if ($LASTEXITCODE -ne 0) { throw 'Lock verification failed' }
git diff --check
if ($LASTEXITCODE -ne 0) { throw 'Git diff check failed' }
```

The release notes must record the exact pass, skip, and tool-version counts observed for the tagged release. Expected Windows symlink-permission skips must be identified rather than silently included in a generic pass count.

## TCI study reproduction

The [fresh B05 procedure](operations/REPRODUCTION_GUIDE.md#fresh-b05-virtual-time-qualification) covers steps 1–7 and 9 with the repository-owned entry point and pinned build recipe. Step 8 has separate offline verifiers for the [fresh B05 evidence](operations/REPRODUCTION_GUIDE.md#offline-verification-of-fresh-b05-evidence) and the [historical archive](../studies/tci/virtual-time-r5/README.md).

1. Verify the ATS tag and the pinned TCI source commit.
2. Build the virtual-time bridge with the documented compiler configuration.
3. Verify the bridge SHA-256 before execution.
4. Execute the eleven-scenario corpus three times in a fresh evidence root.
5. Validate every result against the closed schema and mechanical expectations.
6. Verify byte determinism within each scenario.
7. Verify empty standard error, zero retries, no harness errors, and complete process/profile/sandbox cleanup.
8. Replay retained evidence without executing the target again.
9. Emit a machine-readable summary and evidence-root digest.

For the earlier TASK-019 r5 virtual-time candidate reported in the paper, the expected bounded summary is 33 clean production launches, 11 deterministic scenarios, 11 exact expectation passes, and zero harness errors, retries, nonempty standard-error streams, residual processes, residual profiles, or nonempty sandboxes.

The bundle must also retain the original v1.0.0 characterization and its corpus defects. Reproduction must not rewrite that history to make the later corrected campaign appear to have been the first result.

The performance bundle must regenerate every table in the characterization report from immutable
probe-off observations, preserve probe-on calibration evidence separately, and emit both a
machine-readable summary and a human-readable report. Successful behavior is a deliverable: a
campaign that finds no defect must still report its tested envelope, sample count, observed tails,
cleanup result, and limits on generalization.

## Evidence verification

The whitepaper appendix records the authoritative source identities and evidence hashes. A public release must include a small verifier that:

- canonicalizes every manifest using the repository's canonical JSON rules;
- recomputes every listed SHA-256;
- rejects missing, extra, duplicate, or unbound evidence files;
- verifies that result and replay identities match the frozen requests; and
- emits a single success or bounded diagnostic result.

## GitHub rollout sequence

The detailed PDF sequence is authoritative in the
[PDF release link-binding procedure](operations/PDF_RELEASE_BINDING.md). Reviewed
owner, repository, tag, and asset coordinates reserve the final URLs before
link binding. The link-bound sources and PDFs are committed and qualified before
that exact descendant is tagged. Draft-release readback must then match every
reservation, and each final asset is uploaded once. Replacing an uploaded asset
invalidates the candidate rather than preserving an immutability claim.

1. Freeze and commit each exact release candidate.
2. Generate and verify the sanitized ATS and Cached ATS exports; verify the TCI
   publishable history independently.
3. Create or configure the release repositories without private branches,
   ignored state, credentials, internal task records, or operational history.
4. With explicit owner authorization, push the reviewed candidates and let CI
   verify the exact remote commits.
5. Reserve the reviewed release coordinates, bind the deterministic public
   links, rebuild the PDFs, and push the reviewed final descendant under the
   same explicit release scope.
6. Rerun CI and the clean-clone/second-machine operator gates against the final
   remote commits.
7. Review the generated evidence, human-readable summaries, machine-readable
   summaries, licenses, notices, security policy, contribution guide, and
   disclosure boundary.
8. With explicit owner authorization, tag the exact final descendants, create
   and verify draft releases, upload each hash-bound asset once, then publish in
   TCI, ATS, and Cached ATS order without replacing release assets.
9. Verify the live release pages and immutable assets, then deploy and test the
   central website entry point.

Mark Strachan has approved staged publication preparation and verification and
completed the documentation read-through on December 20, 2026. This does not
authorize publication. Before publication, complete the
[fresh-context operator teach-back](operator/TEACH_BACK_VALIDATION.md) against
the final public layout and retain the independent guide, safe fixture and replay
record, cleanup interpretation, and owner acceptance. Public pushes, final tags,
releases, and website deployment remain explicit owner-authorized actions.
