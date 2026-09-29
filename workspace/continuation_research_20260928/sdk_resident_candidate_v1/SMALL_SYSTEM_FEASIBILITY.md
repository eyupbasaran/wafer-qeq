# Smaller complete chemistry systems: local inventory and feasibility

Read-only inventory, 28 September 2026, 14:51 UTC. No new data, chemistry run,
compiler, simulator, or network operation was performed.

## Decision

There is no ready, exact-exported intermediate-size water dataset in the
inspected workspace. Seven non-retrieval `data.water` files were found; every
header says 3000 atoms. A 192-row principal slice is not a smaller physical
water system. Creating a trustworthy new 384/768-water configuration and its
native mapping is substantially more work than running the exporter.

The easiest scientifically interpretable complete endpoint is the existing
exact CHO105 system. It is a chemistry/controller regression at an already
studied size, not new scaling or equivalent to solving water3000. If a genuinely
new size is essential tonight, a freshly evolved, source-engine-generated
CHO105 supercell is a more controlled starting point than cutting the water
box. It is still one chemistry family and needs new exact operator exports.

## Two existing data roots

1. **Exact CHO105:** `wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1`.
   Sixteen frames, H60/C25/O20, periodic 25-A cube. The original exact exporter
   and independent KKT/Cholesky checks are documented in
   `waferqeq-lammps-export/experiments/001_cho105_export/RESULTS.md`.
   Payload SHA-256 is
   `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`.
   Both exact data and reusable original input are local. No additional
   source-engine run is needed for a single existing frame.
2. **Official water3000:**
   `research_question_20260909/workload_pilot/acquisition_candidates/water3000-c4fe7a5b/`.
   `data.water`, `in.water.qeq`, and `qeq_ff.water` are pinned to the existing
   LAMMPS source. The exact run-0 source qualification is retained under
   `water3000_source_qualification_20260909/v1`. These are 1000 O and 2000 H
   atoms in a 31.0430456-A periodic cube. This root supplies force-field and
   exporter provenance, not a prepared smaller water geometry.

The CHO17 reconstructed trajectory is not preferred over the stronger exact
CHO105 provenance. No HNS or other unqualified acquisition metadata is treated
as installed usable chemistry data.

## The exact exporter is already available, but current existence needs rechecking

Preserved executable identities on the pinned VM:

- `/home/ubuntu/waferqeq-tools/lammps-c4fe7a5b/src/lmp_serial`, SHA-256
  `b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b`.
- `/home/ubuntu/waferqeq-tools/lammps-export-c4fe/src/lmp_serial`, SHA-256
  `3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e`.

The existing stock/exporter water3000 run-0 pair took approximately 0.467 and
1.069 seconds respectively, from the actual UTC process records in
`water3000_source_qualification_20260909/v1/retrieved/run-result.json`. This is
resource-planning evidence, not a simulation or chemistry speedup claim. A
fresh matched pair can reasonably have a minutes-scale operation budget after
input preparation and binary identity checks. The old launcher cannot be
reused unchanged: it hardcodes an old namespace and hostname. Root must retain
single-job ownership and use fresh bounded input/output custody.

## Why 384/768 water is not a one-line size change

At the preserved density, scaling the cube would give approximately 15.64 A
for 384 atoms and 19.72 A for 768 atoms. Both are below twice the 10-A QEq
cutoff. Cutting atoms or rescaling their positions does not preserve complete
water molecules, density, short-range separation, or the original operator.
It requires a genuinely new geometry with documented molecule construction,
periodic wrapping and overlap checks, followed by source-engine relaxation or
an explicitly disclosed unequilibrated starting snapshot.

The exact export format does support multiple images: it retains every
tag-pair/displacement record and self-image edges contribute twice their value
to H's diagonal (`waferqeq-lammps-export/FORMAT.md`). The sparse assembler also
sums duplicates correctly. However the current water3000 qualification gate
hardcodes 3000 rows, 628433 half edges, no repeated/self-image records, and
1259866 CSR entries. A new-size validator must preserve the general algebra
while replacing those case-specific expectations prospectively. Where self
images occur, native LAMMPS preconditioning uses exported eta rather than the
assembled H diagonal. This must be documented rather than silently confused
with the new solver's Jacobi definition.

Therefore source export is fast; valid new geometry, fixed-case qualification,
and native generalization are the real time costs. No credible fresh-water
end-to-end delivery time is established by the current evidence.

## Controlled alternative if a new size is needed

The existing CHO source could be replicated 2x2x1 inside LAMMPS to form a
420-atom, 50x50x25-A periodic supercell, then evolved under a freshly specified
common seed/settings and exported. Do not tile a Hessian or claim independent
chemistry. Exact replication initially preserves symmetry, so a copied
configuration alone is a weak scaling workload; new dynamics and documented
sampling are needed if the purpose is a less artificial structural case.
Stock/export nonperturbation and independent residual/KKT checks remain.

A natural 420-row mapping is 20x7 PEs with three entries per PE; a 105-row
mapping is 5x7 PEs with three entries per PE. These are prospective geometry
choices, not verified code or fit. The present ABI28's hardcoded 3000, 40x25,
75-column, 120-row and transpose phase data cannot be reused unchanged. Both
need regenerated sparse packing, ownership/transpose scheduling, capacities,
all-owner initializer validation and the unchanged charge constraint over
exactly the real atom count. Padding with active dummy charges changes QEq.

## Credible planning boundary

Observed small-native anchor: the old 192-row/64-PE compensated diagnostic
compiled in 34.98 s and completed eight H plus two wrapper calls in 301.77 s.
This establishes that small diagnostics can be inexpensive. Linear 50-H
extrapolation is about 31 minutes of orchestration, but it is not a forecast
for new geometry, changed controller or a convergence guarantee.

For CHO105, reserve roughly 1-2 hours for source generalization, input and
endpoint tests, then one bounded compile/runtime operation with at least
60-90 minutes reserved for simulator and readback. These are engineering
planning allowances, not measured turnaround. An informative full endpoint
can plausibly fit tonight if source review is clean; a strong result cannot
be promised. A new 420-atom system also adds source generation/qualification
and a larger unmeasured runtime, so it should have a firm early readiness gate.

Recommendation: do not launch a rushed new-water construction to satisfy a
size label. Prefer exact CHO105 if the next objective is qualifying the new
resident controller end-to-end; prefer a carefully declared supercell only if
there is time to qualify new chemistry and mapping. Neither is a replacement
for the outstanding accepted water3000 solve or a publication contribution.
