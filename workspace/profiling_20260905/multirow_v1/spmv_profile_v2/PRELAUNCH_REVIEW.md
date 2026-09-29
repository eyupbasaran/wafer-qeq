# Matched raw-SpMV source review

Source review: passed. Offline source review is separate from actual build fit,
runtime correctness, repetitions and measured instrumentation gates.

The independent integration reviewer checked run_spmv_profile.py,
run_campaign.py, manage.py, analyze.py, qualify_offline.py, PLAN.md and the
associated tests. The R1/R3 anchors, physical-PE shapes, support ELF identities,
unchanged full numerical gates, 22-field parity, four-build/eight-capture ledger,
both-OFF-before-ON guard, raw preservation and no-retry behavior are consistent.

An initial review found that optimized local Python could remove the mandatory
macro-result assertions in deploy(). Explicit optimization-mode rejection was
added to package/deploy and the local analyzer/qualifier before freezing. The
independent 12-case mocked launch suite covers this defect and the prerequisite,
receipt, no-clobber, one-transport and failure-preservation paths. No transport
was used by these tests.

The root reviewer read the pure analyzer and generator in full. R1 uses the
15x7 corrected clock origin and 105 physical PE records; R3 uses 7x5 and 35.
Both require the fixed 55-call census, raw U48 chronology, original P-gather
bounds and local-loop/remainder reconciliation. Comparison gates use exact
integer/rational boundary checks and strict normalized repeated profiles.

Generated CSL equals the accepted v1 images' source bytes:

- pe_spmv_profile.csl: 1cb8a756f7bada0163e26b4ae11a011bcfa6795091345c7e9ae59aeaa616afb1
- layout_spmv_profile.csl: 34b77b75db8d89542422f832878f1d62e2f21d538a42ca0dd0b4db79df87e736

All four historical R3 NPZ captures also pass the generalized analyzer. Whole
cycles, per-PE integer times, interval records and aggregate cycle totals
reproduce the accepted records. A first ad-hoc whole-dictionary equality check
was too strict for the last bits of derived FP64 percentages: changing scalar
calculation order changes a summary from 28.77808839546742 to
28.778088395467417. The read-only historical regression was therefore checked
with exact integers and 1e-12 presentation-float tolerance. No runtime gate or
scientific tolerance changed. New same-analyzer repeated captures still require
exact normalized dictionary equality.

The new deployment remains conditional on a complete locally validated macro
campaign and its matching independent check, with all predeclared macro
instrumentation gates passed. The remote process census also rejects overlap.
The 48-hour research effort is outside this operation.

The exclusive OFFLINE_QUALIFICATION.json records the final source hashes and
test logs. Physical execution, larger systems, SDK baseline benchmarking and
unrolled-candidate profiling are excluded.
