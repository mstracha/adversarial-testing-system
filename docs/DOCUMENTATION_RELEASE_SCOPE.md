# ATS Documentation Release Scope

This manifest separates current reader-facing ATS documentation from internal
engineering provenance and superseded design history. Presence in the internal
checkout does not imply inclusion in the sanitized public export.

## Current Design Authority

The reader-facing ATS architecture and implementation specification is:

- `docs/design/AdversarialTestingSystemDesign.md`
- `docs/design/exports/AdversarialTestingSystemDesign.html`
- `docs/design/exports/AdversarialTestingSystemDesign.pdf`

The versioned schemas, catalogs, source, tests, and retained campaign evidence
remain authoritative within their respective claim boundaries.

## Superseded Design History

The following documents are preserved in the internal checkout and Git history
for provenance, but are excluded mechanically from the sanitized public source
export:

- `docs/ATS_ARCHITECTURE_V1.md`
- `docs/ImplementationCheckpoint.md`
- `docs/design/IntelligentAdversarialTestingDesign.md`
- `docs/design/exports/IntelligentAdversarialTestingDesign.html`
- `docs/design/exports/IntelligentAdversarialTestingDesign.pdf`

Copies are also retained under the ignored local documentation quarantine for
the December 20, 2026 review. These documents must not appear in the public
reading order, website navigation, public PDF set, or public source export.

## Publication Gate

The release operator must create the public repository from the verified
sanitized export rather than pushing the internal checkout or its history. The
export must fail if any excluded historical design survives, if a reader-facing
link points to one, or if the current design PDF is missing or lacks verified
provenance.

No entry in this manifest authorizes repository creation, push, tagging,
publication, deployment, or release.
