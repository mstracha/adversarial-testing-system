# PDF Release Link Binding

The reader-facing PDFs use `docs/PDF_LINK_BINDING_MANIFEST.json` as their only
release-link authority. The generated Markdown section between
`PDF_RELEASE_LINKS:START` and `PDF_RELEASE_LINKS:END` must not be edited by hand.
The website URL remains outside this binding until Gate C.

## Authoritative Reservation-First Sequence

1. Freeze and review the repository owner, repository, tag, asset filenames,
   release bodies, and product-to-asset matrix. These are reserved release
   coordinates. Confirm that no conflicting tag or release exists.
2. Populate the manifest with the HTTPS tag and direct-asset URLs derived only
   from those reviewed coordinates. Run `python -B -m tools.pdf_release bind`.
   The binder requires each URL to equal its declared owner, repository, tag,
   and asset reservation; production binding fails while any URL is unbound.
3. Render the four PDFs once from the bound Markdown. Run the passive-content
   verifier, `python -B -m tools.pdf_release verify-annotations`, the privacy
   tests, and visual review. Run `python -B -m tools.pdf_release provenance`
   only after the reviewed PDF bytes are final, then verify it with `--check`.
   Provenance v2 records every source and PDF size/hash, the renderer and its
   configuration identity, the manifest hash, and every reserved release
   binding. The tracked provenance file does not claim the Git commit that
   contains itself; the external release ledger binds the final commit and tree
   after the provenance update is committed.
4. Commit the link-bound sources, PDFs, manifest, and provenance as one reviewed
   descendant, regenerate the sanitized export, and repeat clean qualification.
   Push that exact descendant only under the separately authorized release gate.
5. Create the annotated tag at that exact final descendant, create the GitHub
   release as a draft, and read back the tag and release identities. Every
   observed repository and direct-asset URL must equal the reserved URL.
6. Upload each final PDF exactly once to its draft release under the frozen
   filename. Verify the uploaded SHA-256 against the reviewed asset matrix. If
   an uploaded asset must be deleted or replaced, stop: it is not immutable,
   the candidate is invalid, and a new release candidate and audit trail are
   required.
7. Complete the clean published-install and operator gates. Publish the draft
   releases only after every Gate B check passes and owner authorization still
   applies. Gate C separately controls the website URL and deployment.

The generated PDFs link to their own reserved direct-asset URLs. A reserved URL
is not represented as observed or live: the later tag, draft-release, upload,
API readback, and byte-for-byte download provide that evidence. This order
keeps the link-bound sources and PDFs inside the exact tagged descendant and
avoids moving a tag or replacing an uploaded asset. A tag URL alone is not a
direct PDF-asset URL.

## Fixture Mode

Tests may use a separate, noncanonical manifest with `fixture_mode: true`,
fixture-only HTTPS patterns, and unbound entries. `--allow-unbound-fixture` is
hard-rejected when the selected manifest is the canonical production path,
even if that file were edited to request fixture mode. It never weakens URL
checks for bound fixture values. Fixture URLs and placeholder sections are not
release artifacts.
