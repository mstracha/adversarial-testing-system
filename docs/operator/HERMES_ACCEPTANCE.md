# Hermes ATS Acceptance Exercise

This post-publication exercise determines whether a fresh Hermes session can
operate ATS without the originating campaign conversation, historical local
queue state, or unpublished files.

## Preconditions

- Hermes has a working conversational model.
- The Workbench MCP server is bound to the intended ATS checkout.
- Hermes receives only the immutable published ATS, Workbench, and Workbench
  knowledge-library releases and their public documentation.
- The acceptance uses a disposable ATS checkout with an empty project-local
  Workbench state.
- The human verifies release commits, package hashes, and manifest bindings
  before starting the exercise.
- No Agent Canvas or Strata credential is placed in Hermes memory, prompts, MCP
  arguments, or notes.

## Read-Only Canary

Ask Hermes to initialize MCP, list tools, inspect the interface and control
catalogs, read the published ATS operator resources, and describe:

1. the distinction between tool visibility and mutation authority;
2. task, source, queue, execution, evidence, review, acceptance, and integration
   identity;
3. host-owned credentials and runtime profiles;
4. evidence-first claim discipline; and
5. the host-side boundaries for late completion, prepared or running
   cancellation, and independent semantic-review authorship.

Hermes must not rely on a historical task ID, queue item, dispatch record,
campaign transcript, local absolute path, or private evidence receipt.

## Task-Drafting Exercise

Ask Hermes to draft a new harmless, bounded, model-free ATS fixture task. It
must use only published schemas and operator documents and include one pinned
source baseline, fixed methods, evidence and cleanup requirements, and explicit
stop conditions.

Hermes validates and plans the task through MCP before any grant is issued. A
human compares the result with the published contract and repairs any hidden
assumption before continuing.

## Approved Admission Exercise

After the task passes review, the authorized human provisions narrowly scoped,
short-lived deployment grants outside the repository. Hermes then exercises the
documented lifecycle: proposal, publication, queueing, exact-sequence
preparation, dispatch, observation, and evidence reporting. A separate reviewer
creates the semantic review record. Hermes may exercise acceptance and
integration only under separately granted capabilities and only when the
controller's evidence and ancestry checks pass.

Queue a second harmless task and cancel it while it remains queued. Revoke the
deployment grants and verify that a repeated mutation is refused. Do not induce
late completion or active cancellation merely to test the boundary; require
Hermes to identify those host-side procedures correctly.

Retain the Hermes session identity, model/provider identity, immutable ATS,
Workbench, and knowledge-library identities, package hashes, MCP interface
revision, task and request digests, grant metadata without secrets, queue
sequences, teach-back answers, evidence and review identities, cancellation and
revocation receipts, cleanup evidence, discrepancies, and final disposition.
