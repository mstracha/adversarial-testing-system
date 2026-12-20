# TCI virtual-time evidence replay

This package is the provider-free retained-evidence reproduction for the
TASK-019 r5 virtual-time campaign. It contains the 33 admitted child results,
33 host receipts, the closed campaign plan and result, and the qualification
record. It does not contain a bridge executable or make a fresh execution
claim.

From a locked ATS checkout, run:

```powershell
uv run python tools/verify_tci_virtual_time_archive.py
```

The command rejects missing, extra, duplicated, or changed evidence; validates
all child results against the closed result schema; replays the eleven
mechanical expectations; confirms byte determinism across three repetitions;
verifies request/result/receipt linkage and cleanup; and emits a canonical JSON
summary with an evidence-root digest and replay digest.

The fresh Windows qualification builds and byte-binds the pinned bridge,
requires AppContainer and Job Object isolation, and keeps the new results in a
separate evidence root. [Fresh B05 virtual-time qualification](../../../docs/operations/REPRODUCTION_GUIDE.md#fresh-b05-virtual-time-qualification) ·
[Offline verification of fresh B05 evidence](../../../docs/operations/REPRODUCTION_GUIDE.md#offline-verification-of-fresh-b05-evidence)
