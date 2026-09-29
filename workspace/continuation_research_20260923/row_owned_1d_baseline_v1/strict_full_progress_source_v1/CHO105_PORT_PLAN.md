# Optional complete-system regression port

This is a source plan, not a prepared or executed experiment. The 40x25 scalar
SUM calibration and instrumented3000-row progress experiment take priority.

Use the entire frame0 of
`wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1`, whose payload SHA is
`1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`.
Its original arrays contain FP64 `hessian`, `electronegativity` and total charge
for105 atoms, not a principal submatrix. Select frame0 before examining outcomes.
The prior `research_question_20260909/workload_pilot/README.md` records all16
frames passing symmetry/FP64 Cholesky and graph checks; frame0 has2067
undirected interaction edges. The16-frame sequence spans only3.75fs, so this is
a plumbing/numerical regression target, not an independent broad workload.
Redistribution remains local-only pending review.

Keep three complete rows per PE and the current mathematical recurrence. A
7x5 rectangle supplies35 owners. Required replacements in the exact strict
kernel are deliberately enumerated, not global numeral substitutions:

| Quantity | Current | CHO105 |
|---|---:|---:|
| Matrix/vector length and projection divisor |3000|105|
| Owners and collective census |1000|35|
| Rectangle |40x25|7x5|
| Root coordinate |39,24|6,4|
| Owner index |40*y+x|7*y+x|
| Horizontal row segment |120words|21words|
| Horizontal stages |39|6|
| Vertical stages |24|4|
| Local complete-row count |3|3|
| CSR capacity |1310|Freeze actual maximum over35 groups|

Affected code is `selective_exact_full_source_v1/candidate-v1/source/kernel.csl`:
dimension constants; all exact-gather offsets/DSD extents/stage limits/routes;
projection divisor in `pilot_project`; participant check in
`pilot_barrier_done`; and final coordinate assertions. Layout needs35 tile
initializers. PhaseIDs24/25, status length24 and ABI5 are unrelated constants
and must not change. The two SDK allreduce library files can remain identical.
The runtime/replay geometry changes to5x7 while per-PE pilot exports stay the
same. Exact-copy ownership tests and the reduction-order oracle must use the
new dimensions.

Before compilation, verify original dataset hashes, total charge compatible
with the current zero-charge solver, exact FP64-to-FP32 casting, and all
complete CSR row bits. The existing `source_tools/prepare.py` pack/decode
functions already express three-row ownership; derive new fixed parameters
without modifying the frozen3000-row source. Form an independent represented
H32 reference for the complete105 system and retain the original-H64 reference
separately. Inputs contain chi and constrained-Jacobi data only, no reference
charges. Preserve cold zero start, P2, online5e-7, offline residual/charge1e-6,
scaled neutrality2^-24, period16 and200-update cap.

Then require all35 initializer/ELF checks and one bounded native cold solve
with terminal protocol and independent numerical audit. Neither runtime nor
memory fit has been measured for this port. An accepted result would validate
a complete native QEq trajectory on a small genuine system; it would not
demonstrate3000-row scaling, a new solver, or publishable generality.
