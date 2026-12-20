# TCI performance evidence

This directory contains the compact, provider-free evidence inputs selected for
the TCI performance and reliability report. It retains plans, schedules,
matrices, execution records, launch ledgers, analyses, and summaries for the
historical characterization and corrected-build follow-up. Private dispatch
scripts, machine paths, credentials, raw model output, and Workbench state are
not included.

Verify the closed file set and every byte hash with:

```powershell
uv run python tools/verify_tci_performance_evidence.py
```

The output binds the 200-file evidence-root digest, campaign-index digest, byte
count, and 24 campaign summaries. Recompute and compare all 16 published tables
with:

```powershell
uv run python tools/render_tci_performance_tables.py
```

The renderer writes `generated-tables.md` and refuses any cell-level difference
from the reviewed report. The quantitative interpretation and limitations remain
in
[`docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md`](../../../docs/whitepapers/TCI_PERFORMANCE_AND_RELIABILITY_REPORT.md).
