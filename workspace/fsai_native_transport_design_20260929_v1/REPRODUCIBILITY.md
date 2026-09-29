# Reading and reproducing E3a

Read TRANSPORT_DESIGN.md first, then MEMORY_CORRECTION_V2.md and
NEXT_QUALIFICATION_PLAN.md. SCHEDULE_SUMMARY.json retains the original v1 ledger;
**MEMORY_LEDGER_V2.json is the corrected memory authority**. Neither is native
fit/performance evidence. PROTOCOL_MODEL_TESTS.json lists the same-author test
scope. The capture directories retain invocation identities and exit statuses.

This incremental design is small enough to preserve directly as Git files,
including SCHEDULES.json (277,705 B), with no large new ZIP. The exact external
text/source inputs in SOURCE_BINDINGS.json are retained at their original
workspace-relative paths. They include private third-party SDK inspection
copies: their presence is not permission to redistribute a SDK or dataset.

## Optional local regeneration, not required to inspect the result

Use a **new scratch root**, not the preserved evidence directory. Preserve the
same workspace-relative paths for the eight external SOURCE_BINDINGS inputs
and the four design source files (PLAN.md, schedule.py, protocol_model.py,
test_design.py); copy run_bounded.py too. Python 3.11 and its standard library
are sufficient for these two scripts. No factor NPZ, NumPy, compiler, VM or
network is required for schedule/model regeneration.

From the copied design directory, run `python -B run_bounded.py schedule.py`
once, then `python -B run_bounded.py test_design.py` once. These write with
exclusive-create semantics; existing outputs intentionally cause failure.
Never remove old evidence to make a rerun fit. Compare schedule edge/table data
and test verdicts, not elapsed-time or timestamp bytes. Both children have 30 s
active bounds; the wrapper records owned termination and performs no retry.

The memory-ledger bookkeeping additionally verifies all 115 E2 FREEZE entries,
including binary inputs. Its standalone regeneration therefore needs the E2
release's named dependencies; the Git-readable subset alone is insufficient.
The completed MEMORY_LEDGER_V2.json records that those inputs were verified in
the original local workspace. This is hash integrity, not another numerical
audit or factor-construction replay.

## Custody

SHA256_MANIFEST.json binds all files in this E3a namespace except itself. Its
source also verifies SOURCE_BINDINGS and the prior successful bounded exits.
Publication-operation captures and the GitHub branch receipt live in the
separate `fsai_native_transport_publication_20260929_v1` local namespace to
avoid self-referential manifests/commits. No frozen E1/E2 file is modified.

The branch is a research design/evidence catalog, not a newly compilable native
implementation. Historical scripts anywhere in the repository are not fresh
permission to run remote commands. Reconstructing a full SDK build still needs
the licensed, exactly matched installation and separate qualification gates.
