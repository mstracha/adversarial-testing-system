# Sanitized public export

## Purpose

The public ATS repository contains the reviewed product source, tests,
examples, architecture, fixed TCI integration, bounded model programs, DSPy
optimization, non-authoritative LangGraph orchestration, operator package, and
publication documents. It does not publish private Workbench state, raw agent
transcripts, machine-specific dispatch records, or internal release-control
records.

The internal checkout remains the provenance-bearing development repository.
Publication uses a new repository history created from a verified export. It
does not push the internal Git history and does not modify or delete the
internal records.

## Excluded paths

Git archive attributes exclude:

- `docs/agent-work/`, which contains historical task, attempt, review, and
  machine-specific operational records;
- `docs/INTERNAL_RELEASE_REVIEW_CHECKLIST.md`; and
- `docs/RELEASE_CONTROL_MANIFEST.md`.
- the superseded ATS architecture overview, implementation checkpoint, original
  proposed design, and their historical generated editions.

These exclusions implement the approved publication boundary. The current
comprehensive ATS design remains included. The exclusions do not remove product
code, tests, public examples, fixed adapters, model programs, optimization
code, orchestration code, study results, or reproduction tools.

## Create and verify

Run from a clean, exact ATS release-candidate checkout. The destination must
not already exist and must be outside the checkout.

```powershell
python tools/create_public_export.py C:\path\to\ats-public-export
```

The tool uses `git archive` at `HEAD`, verifies that excluded paths are absent,
scans exported text for private host-path and credential patterns, checks every
local Markdown link, and writes `PUBLIC_EXPORT_MANIFEST.json`. The manifest
binds the source commit, source tree, exported path inventory, byte lengths,
SHA-256 digests, and checked-link count.

Five redaction and hostile-input tests intentionally contain synthetic API-key
or Windows-path literals. Their exceptions are bound to exact file hashes in
the exporter. Any edit to one of those fixtures closes the exception and fails
the export until it receives a new review.

The export is acceptable only when the command emits `status: verified`. CI
runs the same command on Windows and Linux. Public repository creation, push,
tagging, and release remain separate owner-authorized operations.
