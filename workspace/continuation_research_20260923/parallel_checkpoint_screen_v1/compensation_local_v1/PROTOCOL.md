# Frozen local compensation feasibility protocol

This is a bounded host model, not a native emulator or solver qualification.
The protocol is written before its numerical experiment. There is one candidate
and two controls. No result-dependent selection, tuning, or threshold change is
allowed within this operation.

## Frozen inputs and geometry

Use exactly the CPU-control checkpoint charges at updates 48, 54 and 55 from
`output/vectors.npz`, SHA256
`d0f9f158bb4e3c338fbb9847b2cbb48dd13a567b5dc817d2efefcef1c21886b3`.
The charges remain unchanged and use the authenticated permutation. Reuse the
original represented H32, chi and independent KKT reference through unchanged
`numerics/screen_numerics.py`, SHA256
`6d249a375ea4e5d49df224c3c662076baf434d345e1d8cf525167a65f087add6`.
The source identities retained by that loader are part of each result.

Use the same 40-by-25 partition: 75 columns per column block, 120 rows per row
band, 3 vector entries per PE. Decode the authenticated packed matrix once and
verify all coefficient bits and coordinates through the unchanged loader.
Each row is represented by its 40 local-block partials; the host owner merge
is a mathematical grouping, not a reproduction of native train operations.

## Arithmetic fixed before execution

Each coefficient-times-charge product is separately rounded to FP32. All
candidate and control sums, corrections, additions and subtractions use
explicit FP32 arithmetic. Intermediate values must be finite normal numbers
or zero. FP64 is used only by the independent reference and metrics.

Candidate: Neumaier at both local-block and owner-merge stages. For accumulator
sum s, correction c and input x, let t = fl32(s+x). If |s| >= |x|, increment c
by fl32(fl32(s-t)+x); otherwise increment c by fl32(fl32(x-t)+s). The correction
addition is also rounded to FP32. Assign s=t. At the end of a local block,
return fl32(s+c) as one FP32 partial. Merge those 40 rounded partials using the
same Neumaier update and return fl32(s+c). No correction sideband is retained
between the local and merge stages.

Controls: naive FP32 addition at both stages; standard Kahan at both stages.
The Kahan control uses y=fl32(x-c), t=fl32(s+y),
c=fl32(fl32(t-s)-y), s=t, and returns s. Its correction sign is the standard
subtract-from-next-input convention; it does not return s+c.

Run exactly these four association combinations for each arm and checkpoint:

1. Increasing within-block column order, increasing block-merge order.
2. Increasing within-block column order, decreasing block-merge order.
3. Decreasing within-block column order, increasing block-merge order.
4. Decreasing within-block column order, decreasing block-merge order.

There are 3 arms × 4 associations × 3 fixed charges = 36 modeled products.
Zero-contribution blocks participate in the 40-partial merge as FP32 zeros.
Every matrix term is visited once. Original/permuted coordinate conventions,
per-block term counts and their totals are checked.

## Unchanged decision and limitations

Apply unchanged `audit_arrays` and its existing host-FP64 proxy logic to each
modeled product. Endpoint thresholds remain residual 1e-6, maximum charge error
1e-6 and scaled neutrality 2^-24. The proxy online residual remains 5e-7, and
the projected-product screening budget remains 5e-7. Retain all individual
metrics, margins, unprojected error norms and maximum absolute errors.

Report whether the fixed candidate passes all frozen charges and association
combinations. A pass is local feasibility only. It does not predict native
accuracy or acceptance: native north/south input splitting, task interleaving,
compiler fusion and train reduction order are not reproduced. It does not
establish 50-by-30 qualification, a complete solver, speedup or novelty.

## Evidence preservation

Use fresh exclusive output directories. Retain protocol, model, test and input
hashes; all 36 output products and their archive/per-array hashes; the full
unchanged numerical audit metrics; and bounded-runner captures. Run offline
adversarial/unit tests before the experiment, including cancellation, signs,
zero blocks, no lost terms and coordinate/partition mapping. Both tests and
experiment use the existing `local_once.py` with a 120-second cap. No network,
SDK, compiler, native runtime or CSL source modification is permitted.
