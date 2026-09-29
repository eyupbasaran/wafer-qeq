# Fixed-grid CG versus BiCGStab SPD scaling results

## Bottom line

All eight fresh SDK 2.10.0 WSE-3 simulator runs passed the strict validator.
On every matched SPD case, CG used fewer device cycles than BiCGStab. The CG
savings were 23.25% and 23.36% at local `z=4` and `z=8`, then 15.70% and
15.86% at `z=16` and `z=32`.

The apparent paradox is important: BiCGStab finished in only 6 iterations in
every case, while CG needed 9 or 10. Nevertheless, one BiCGStab iteration does
substantially more work. Across these runs, CG still executed fewer SpMVs,
fewer listed solver-region full-rectangle reductions, and fewer vector-update
passes, so its total device region was shorter.

These are fixed-grid problem-size results from one deterministic simulator
observation per solver/case. They are not physical-wafer measurements,
run-to-run variance estimates, or PE-count scaling results.

## Exact paired results

Every row compares the same matrix `A`, right-hand side `b`, zero initial
guess, tolerance, 4x6 PE rectangle, and runtime configuration. The pair
validator required the independently pinned problem fingerprint to match for
both solvers.

| Local z | N | Condition kappa2 | Iterations CG/BiCG | SpMVs CG/BiCG | Solver-region reductions CG/BiCG | Vector passes CG/BiCG | Cycles CG/BiCG | Device us CG/BiCG | CG cycle savings |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 4 | 96 | 7.425 | 9 / 6 | 10 / 13 | 19 / 31 | 27 / 36 | 47,561 / 61,970 | 55.9541 / 72.9059 | 23.2516% |
| 8 | 192 | 8.679 | 9 / 6 | 10 / 13 | 19 / 31 | 27 / 36 | 59,180 / 77,222 | 69.6235 / 90.8494 | 23.3638% |
| 16 | 384 | 9.181 | 10 / 6 | 11 / 13 | 21 / 31 | 30 / 36 | 90,811 / 107,723 | 106.8365 / 126.7329 | 15.6995% |
| 32 | 768 | 9.335 | 10 / 6 | 11 / 13 | 21 / 31 | 30 / 36 | 141,961 / 168,726 | 167.0129 / 198.5012 | 15.8630% |

`N=24z` because the fixed grid contains 24 PEs and each PE owns `z` vector
entries. Device microseconds are `cycles / 850 MHz`; they are a convenient
unit conversion, not a second independent timing measurement.

## Numerical validity

The SDK stopping test uses its recursively updated residual. The validator
also reconstructed `A`, `b`, and the returned solution on the host and
computed a fresh residual `b-Ax`. This guards against trusting a recurrence
that may have drifted away from the true residual in finite precision.

| Local z | Fresh relative L2, CG | Fresh relative L2, BiCGStab | Backward error, CG | Backward error, BiCGStab |
|---:|---:|---:|---:|---:|
| 4 | 4.376076e-4 | 3.121454e-4 | 1.047592e-4 | 8.663175e-5 |
| 8 | 9.343924e-4 | 6.886966e-4 | 2.870290e-4 | 2.344178e-4 |
| 16 | 7.579593e-4 | 9.753460e-4 | 2.673626e-4 | 2.681040e-4 |
| 32 | 7.021413e-4 | 8.729518e-4 | 3.217214e-4 | 2.459253e-4 |

All fresh relative L2 residuals are at most `1e-3`. The largest was
`9.753460397875303e-4` for BiCGStab at `z=16`. The largest host/WSE solution
discrepancy was `6.103515625e-5` in L-infinity norm. Every matrix was exactly
symmetric in the reconstructed representation, passed Cholesky, and had a
positive minimum eigenvalue. Both solvers emitted `SUCCESS!`, exited with code
zero, and converged before the 20-iteration cap.

## Why six BiCGStab iterations did not beat nine or ten CG iterations

For `k` completed iterations, the instrumented SDK drivers represent this
work:

| Solver | Total SpMVs | Solver-region dot-product reductions | Vector-update passes |
|---|---:|---:|---:|
| CG | `1+k` | `1+2k` | `3k` |
| BiCGStab | `1+2k` | `1+5k` | `6k` |

The initial `1` in the SpMV and reduction formulas accounts for constructing
and measuring the initial residual. A BiCGStab iteration has two matrix-vector
products and five global dot/reduction sequences; a CG iteration has one
matrix-vector product and two global dot/reduction sequences.

Both drivers also execute one rectangle-wide `f_sync` allreduce immediately
before `f_tic`. That synchronization is outside the measured device region and
is intentionally excluded from `total_global_reductions`, the formulas above,
`device_cycles`, and `device_runtime_us`.

At `z=4` and `z=8`, CG therefore used 10 SpMVs, 19 listed solver-region
reductions, and 27 vector passes. BiCGStab used 13, 31, and 36. When CG rose
from 9 to 10 iterations at `z=16`, its totals rose to 11, 21, and 30,
narrowing its advantage but not eliminating it.

Every logical reduction here is an allreduce across the complete 4x6 PE
rectangle. The implementation performs row reduction, last-column reduction,
upward broadcast, and westward broadcast as phases of one rectangle-wide
collective. They are not independent row-only or column-only collectives, and
the topology is not restricted to a square PE grid.

## What changed as z grew

The PE count, PE arrangement, collective route, solver sources, precision,
and runtime configuration stayed fixed. Only the local vector length changed.
This increased matrix order from 96 to 768 and nonzeros from 544 to 4,688.
The matrix family also became modestly more ill-conditioned: condition number
rose from 7.425 to 9.335. CG's iteration count stepped from 9 to 10 at `z=16`;
BiCGStab stayed at 6.

Across the endpoints, an eightfold increase in `N` produced a 2.984x increase
in CG cycles and a 2.723x increase in BiCGStab cycles. This does **not** mean
the algorithms have sublinear asymptotic complexity. It says that, over these
four small fixed-grid simulator cells, fixed launch, synchronization, and
communication costs are being amortized as more local arithmetic is added.

For BiCGStab, whose iteration count remained fixed, the added cycles for each
successive doubling of `z` were 15,252, 30,501, and 61,003. Their near doubling
is consistent with a fixed cost plus a local-work term over this narrow range.
Four observations are not enough to fit or claim a general performance law.

## Timing interpretation

The primary performance metric is the device cycle count for the SDK's timed
solver region. The timer begins after `f_sync` and includes post-`f_tic`
solver initialization/initial-residual work, the iterative schedule, launches,
and per-iteration scalar transfers. Compile time and host wall time are
preserved in the evidence but are not used to rank the solvers. The Python
drivers perform dense host diagnostics outside the device timer, including
eigenvalue and reference-solve work whose cost grows rapidly with `N`.

The result therefore supports this narrow conclusion: on the tested SPD
family, configuration, precision, and fixed 24-PE rectangle, CG completed the
device region in fewer cycles. It does not establish that CG is universally
faster, especially for nonsymmetric matrices where ordinary CG is not
applicable.

## Validation and provenance

The strict validator reconstructed the summaries from the raw records and
required exactly eight successful solver records and four valid pairs. Its
checks cover source hashes, generated-driver hashes, pinned `A/b/x0`
fingerprints, paired identity, SPD diagnostics, stopping state, fresh
residuals, backward error, host/WSE agreement, operation-count formulas,
timing arithmetic, exit codes, and `SUCCESS!` markers.

Important evidence:

- [portable technical report](report/Fixed_Grid_CG_BiCGStab_Scaling_report.html)
- [report verification receipt](report/verification_receipt.json)
- [persisted local validation record](report/VALIDATION_RECORD.md)
- [solver-level CSV](final-scaling-results-13.60.206.210-20260720/results/solver_summary.csv)
- [paired CSV](final-scaling-results-13.60.206.210-20260720/results/paired_summary.csv)
- [strict validator](validate_results.py)
- [input contract](input_contract.json)
- [case matrix](cases.tsv)
- [compact evidence archive](009-cg-bicgstab-spd-scaling-evidence-20260720T135025Z.tar.gz)

Compact archive SHA-256:

```text
81d3578dbf6f93e7241c74d4c22d2c160456afa02f15ca8141a2303624c8972a
```

The compact archive excludes only the multi-GiB raw simulator `stream0`
traces and duplicate worktree artifact namespaces. The raw trace streams
remain intact on the remote host.

## Limitations and next experiments

- There is one simulator observation per solver/case, so there is no variance
  or confidence interval.
- This is WSE-3 simulator evidence, not a physical-wafer benchmark.
- PE count and the 4x6 aspect ratio were held fixed; no strong- or weak-scaling
  claim across PE grids is supported.
- The four matrices belong to one related SPD stencil family. Different
  conditioning, sparsity, or nonsymmetry can change iteration counts and the
  solver choice.
- No preconditioner was tested.

The most useful follow-ups are repeated run-only measurements for variability,
then separate controlled sweeps of PE count, rectangle aspect ratio, matrix
conditioning, and preconditioning. Those factors should not be mixed into one
sweep because each answers a different performance question.
