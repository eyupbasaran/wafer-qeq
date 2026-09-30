# Dense-gather factor construction: bounded host experiment v1

Registered before candidate measurement on 2026-09-30. Authorization ends at
05:00 UTC (08:00 Istanbul). Root operates alone. No remote/native experiment.

## Question and fixed intervention

The retrospective cost diagnosis identified first-factor construction as the
largest offset to FSAI solve savings on exposed Water3000. Test ONE intervention:
replace repeated CSR submatrix slicing by a paid dense FP64 copy and indexed
gather. Keep the original mutual-top31 graph, ordering, FP64 SciPy Cholesky and
cho_solve, normalization, all local checks, CSR construction and FP32 cast.
Require byte equality of FP64/FP32 factors, sparse structure and local diagnostics.
No batched solve, different rounding, parameter tuning or graph change.

The dense temporary costs 8*N*N bytes (72,000,000 for water; 88,200 for CHO), in
addition to existing sparse matrices, factors, local arrays and runtime memory.
It is allocated and filled inside factor_build, with no persistent dense cache.
This is a conventional host implementation optimization, not a new FSAI method,
native fit claim or proof of publication novelty.

## Qualification before campaign

Synthetic SPD, singleton, disconnected, permuted and indefinite/asymmetric
negative tests. Then all 20 exposed water and 16 CHO matrices: compare the new
builder with the original builder, byte-for-byte, including FP64 coefficients,
FP32 coefficients, indices/indptr, transpose, local errors and normalization.
First-frame factors additionally match original frozen saved factors. Reference
charges are not loaded. Qualification timings are NOT performance measurements.
One 180-second supervised qualification; no uncertain retry. Failure prohibits
the timing campaign. Source/input hashes are frozen before launch.

## Matched campaign (conditional on complete qualification)

Three arms: jacobi-cubic, original-fixed-cubic, dense-fixed-cubic. Each processes
the complete original chronological sequence, owns its own last-four history,
starts with no history and reconstructs its first-frame factor each repetition.
Three repetitions with Latin rotation [J,O,D], [O,D,J], [D,J,O] per case. Water
then CHO. All 324 intended endpoints retained. No real-data warmup or tuning.
These are exposed replay cohorts, not holdout chemistry or closed-loop MD.

Frozen FP32 recurrence, ordinary Hp/Kahan Hq, two-pass projection, period16,
maxiter200, Hcap400, paid initial checkpoint, online residual5e-7/neutrality2^-24.
Independent original-H32 gates remain residual<=1e-6, charge error<=1e-6 and
scaled neutrality<=2^-24; authenticated reference gates<=1e-11. References only
after durable terminal evidence. A failed sequence stops, never substitutes q.

Same ten disjoint method components as E1/E2, including per-arm input integrity,
permutation, Jacobi reciprocal, dense allocation/fill/free, graph/factor creation,
operator setup, history and solve. Evidence serialization is separately charged;
unassigned work is orchestration. Whole-sequence instrumented-host method time
is primary, not solve-only time, native cycles or production CPU throughput.
No caching of factor across arms/repeats, no saved factor used during solving.
Matched original-fixed is the implementation comparator, Jacobi is the strongest
preserved same-recurrence accurate baseline; this is not an exhaustive CPU solver
comparison. Report every repeat and component, wall/CPU/RSS and byte equality.

Keep the original robust gate separately for D versus J and D versus O:
ALL paired sequence totals faster, max(candidate)<min(baseline), and reduction
of medians>=10%. All numerical gates must also pass. No changing the criterion,
dropping a repeat, independent-frame inference, or confidence interval from n=3.
CHO timings may be noise dominated. Gates are case-specific, not generalization.

## Complete admission and terminal bounds

Qualification envelope180s. Candidate outer600s, internal540s. Audit outer600s,
internal540s. Each wrapper reserves at least15s for known child termination.
Latest campaign launch04:05 UTC: 600+600+900 publication/review+300 closure=2400s
fits by04:45, leaving15min contingency before05:00. No launch after04:05.
Candidate/audit absolute cutoff04:30. Sampled RSS2GiB, evidence2GiB, free floor4GiB.
Stop at caps and retain partial evidence; no automatic repeat or reduced cohort.
An independent local saved-output audit verifies all hashes and compares every
trace array and arithmetic scalar/count/history with the previously full-replayed
accepted E1/E2 counterpart, AND recomputes original-H32 endpoint gates for all
324. This is transfer of a prior full recurrence audit plus endpoint recheck,
not a fresh independent recurrence implementation or external replication.

Release source/protocol, qualification, all candidate records/traces/factors,
audit and failed captures if any to the owned private repository/release. Preserve
all previous sources, branches, releases and evidence; no force push/deletion.
Positive host performance would not resolve native memory fit, unseen validation,
matched native strongest-control full solves, or method novelty.
