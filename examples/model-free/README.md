# Model-Free M1 Campaign

This fixture composes the ATS Core schemas, deterministic campaign kernel,
append-only evidence store, fake target, and mechanical oracle. It performs no
model calls, network access, subprocess execution, live target access, or
hardware I/O.

The sole executable procedure is
[Operator Fixture Card A](../../docs/operator/FIXTURE_CARDS.md#a-model-free-m1-run-and-replay).
Run that complete block from the approved repository root. It uses the locked
`.venv\Scripts\python.exe`, verifies the fixture hash, initializes `PYTHONPATH`,
creates a fresh evidence root outside the checkout, stops before replay if the
run fails, and compares exact inventories before and after replay.

Do not substitute a PATH-selected interpreter, place evidence under the
checkout, reuse a terminal campaign root, or replay after a failed run.
