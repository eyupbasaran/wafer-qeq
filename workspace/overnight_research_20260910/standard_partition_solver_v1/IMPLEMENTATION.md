# Local, quality-matched standard partition solver screen

Status: implementation and tiny tests only. No canonical-source trajectory,
membership-dependent source traffic count or source preconditioner preparation
has been executed in this namespace. The parent must first supply and authenticate
the completed METIS capture, review this code, and approve local preparation and
the case batch. This implements the approved standard_baseline_gap_plan_v1 plan
and its execution-split addendum.

## Fixed comparison

Case order is Jacobi; saved identity-r3, atom-Morton-r3, native strength-greedy-r3;
then the six fixed METIS cases in their existing order, including only exact-three
eligible results. Ineligible labels and their objective evidence remain recorded.
They receive no repairs or solver calls. Jacobi uses identity-r3 ownership for its
communication diagnostic, with a diagonal preconditioner.

Every block family uses the same FP64 Cholesky construction and triangular solve
implementation. Dense objects are at most3x3 per block. Group members are sorted
by original row ID. Base inverse output is returned to canonical row order before
global sums/dots. The sparse operator always remains the original H64 CSR; it is
never permuted for numerical execution. Consequently ownership does not change
SpMV summation order in this screen.

Each case starts q=0 and r=-Pchi. The constrained inverse is
C(r)=B(r)-(B1)*sum(B(r))/sum(B1). Mean projections and constraint sums use
math.fsum; dot products and norms use FP64 NumPy with host threading fixed to1.
The projected operator is P(Hp). Record pHp and pPHp and require both positive,
plus positive rCr. Small-block Cholesky success and encountered positive curvature
are numerical checks, not a formal global-SPD certificate.

After every completed update compute canonical Hq+chi and project it for the true
stationarity metric. All three conditions must hold at each milestone:

| Milestone | True eta | Max error against same-H64 reference | Absolute sum(q) |
|---|---:|---:|---:|
| Primary | 1e-6 | 1e-6 elementary charge | 1e-10 elementary charge |
| Sensitivity | 1e-8 | 1e-8 elementary charge | 1e-10 elementary charge |

The first primary crossing is recorded and the same trajectory continues. Only
the sensitivity crossing terminates successfully; maximum500 updates remains.
Recursive residual crossings never stop a case. No restart, q/r/p reprojection,
residual replacement, precision switch or continuation past the fixed cap exists.
Reference-charge checking is an offline oracle and is not a deployment stopping
method or chemical-accuracy validation.

## Trace and operation accounting

The initial state and every attempted update receive exclusive NPZ/JSON files.
Each completed attempt includes q/r before and after, p,z,Hp,PHp, gradient and
true projected stationarity, plus next z/p when formed. Scalars, all counter
snapshots, milestones and failed steps are saved. A writer failure is never
retried against the same path. An external timeout retains every completed
checkpoint already on disk.

Krylov H and certificate H calls are separate. No H*0 is executed. The preparation
performs one additional source-reference H product and records it outside case
counts. Initial certificate norms reuse Pchi. The counter ledger separately
records base setup/action calls, constraint correction sums, projections, dot
products, norms, neutrality/error reductions, scalar divisions and logical axpy
operations. These are host operation counts, not network collective counts,
machine instruction counts or simulator-cycle estimates. Setup, checkpoint I/O
and full case wall time are separately visible.

## Common placement and limited structural diagnostics

Apply the same periodic-centroid Morton placement to every group family: unwrap
about the lowest original row ID, compute the centroid, wrap, quantize with10bits
per axis, and break Morton ties by minimum original row ID. Owner coordinates are
x+40*y. A tiny synthetic boundary test exposed np.mod rounding a tiny negative
centroid to exactlyL; mapping that periodic point explicitly to0 preserves the
old implementation's low10bit Morton key. No source outcome informed this fix.

Count exact full-row local/remote nnz, unique inbound halo values, source peers,
outbound deliveries/peers and bit-cut per-phase packet/value loads. Preserve all
per-owner quantities and maxima. Manhattan word-hops assume one independent
copy per remote value/destination; they do not model multicast or contention.
Partial CSR+two-RHS-halo+factor bytes are labeled partial. Compiled code, stack,
scratch, full solver vectors and protocol storage are unresolved; no fit or
full-resident byte total is invented. The Jacobi diagnostic explicitly labels
its12-byte factor separately from the generic24-byte block3 example.

## Source/capture gates and execution interface

`inputs.py` pins the original source H64, vectors, validation, KKT reference and
reference audit, plus all three saved native-r3 control files. The parent seals
a small adapter JSON from its authenticated retrieval, with schema
`standard-partition-capture-custody-v1`, status `PASS_AUTHENTICATED_RETRIEVAL`,
and `files` mapping relative paths to `{bytes,sha256}`. Its hash is an explicit
CLI argument. The code does not create or infer custody approval.

Required captured entries are `operation.json`, `graph-manifest.json`, `graph.npz`,
and every `case-output/CASE/result.json` and
`case-output/CASE/case/original_labels.npz`. Any other files included by the parent
are also authenticated. The adapter must derive from the complete retrieval
record; self-reported labels/results alone are insufficient. The fixed graph
helper is hash-pinned. Local acceptance recomputes every objective, cardinality,
halo-conservation count and the shared partition-time ledger before eligibility.

Parent-reviewed preparation command:

```text
python -B screen.py prepare --partition-root CAPTURE --custody CUSTODY.json --custody-sha256 SHA --output NEW_PREPARATION
```

After reviewing and sealing preparation.json, the single fixed batch command is:

```text
python -B screen.py batch --preparation NEW_PREPARATION/preparation.json --preparation-sha256 SHA --output NEW_BATCH
```

Each case runs in one local child with an external timeout of min(120, remaining
shared budget) seconds. A child creates no further processes. A callback also
checks its deadline, sampled process RSS and aggregate fresh batch bytes at each
iteration. Windows RSS uses the read-only GetProcessMemoryInfo API, avoiding a
new psutil dependency; Linux uses /proc/self/statm. Bounds are2GiB sampled RSS and
2GiB fresh batch output, not hard OS quotas. One shared900-second ledger includes
the already-spent partition subprocess time and full local solver subprocess
times. Preparation and tiny tests have separate reported costs. No retry occurs.

Completed cap cases retain their primary milestone or failure and the fixed next
case may proceed. Other returned errors, timeouts or resource failures stop the
batch and explicitly list unrun cases. Such missing evidence cannot favor an
overlap research claim. Actual source execution and independent trace review
remain pending.
