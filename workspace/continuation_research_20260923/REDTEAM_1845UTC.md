# Decision after the complete checked-packing result

23 September 2026. Saved-evidence and primary-source review only. No new
experiment, candidate, acceptance threshold or remote operation.

## Verdict

There is not yet a strong new algorithmic contribution. We have a useful,
auditable negative result and a plausible capacity-constrained systems question:
**can a sparse communication representation win after its code, metadata,
validation, buffers and changing-vector work are all paid?** The next result
must answer that question at a complete-operator boundary, not add another
processing-only ratio or known-future union demonstration.

The corrected CHO105 comparison remains a real implementation result:
projected 3,267,182 versus centered-paired 4,963,799 resident simulator cycles,
both independently accepted with unchanged nonclock parent state. Fewer
collectives did not win. One small development system and one run per arm do
not establish a formulation crossover, scaling, hardware throughput or novel CG.

The complete 14-case packing result is negative for the currently checked DSD
implementation. Processing improves, but every case's sum of measured segments
increases: 10.76–14.63% on geometric owners and 26.42–31.87% on random owners.
These sums exclude gaps/tails/network/solver work, so they are neither whole
entry latency nor solver speed. DSD's extra validation and 7,344-byte compute
image growth must not disappear from the narrative. Its 834-descriptor fixture
also does not represent the random mapping's all-owner worst case.

The independently audited all20-frame union is encouraging **offline
representability**, not online reuse: geometric CAP1330, maximum204 descriptors,
2,456-byte uniform metadata and 45,668-byte one-RHS conditional proxy. The
two-RHS proxy reaches50,384 bytes, with976 owners over48,128. All20 future
patterns were available when this union was built; all are from the same used
9.5fs trajectory. It neither predicts an unseen next pattern nor amortizes
changing CSR/value checks. It cannot support “two-RHS production fits.”

## Prior-art boundary

Residual updates that reduce projection work are explicit in Gould–Hribar–
Nocedal's Algorithm6.3. Paired S/T and a matrix-free memory trade-off are already
documented in LAMMPS. These are baselines, not our novelty. [Gould et al., §6.2](https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf),
[LAMMPS QEq](https://docs.lammps.org/fix_qeq_reaxff.html).

Inspecting sparsity once and reusing an executor is established, including in
production Sparse BLAS. The DDF paper goes beyond simple contiguity by mining
partially strided sparse codelets and explicitly discusses irregularity versus
code size. “Precompute descriptors, vectorize copies, amortize validation” is
not by itself a new contribution. [oneMKL inspector/executor](https://www.intel.com/content/www/us/en/docs/onemkl/developer-reference-c/2026-0/inspector-executor-sparse-blas-routines.html),
[DDF primary manuscript, §§I–III](https://www.cs.toronto.edu/~mmehride/papers_private/trace.pdf).

Wafer-scale performance models already include depth, distance and contention;
total link words alone are insufficient. Recent CS-3 sparse work already studies
replication, sparse formats, code/data capacity, buffering and communication,
although its streamed/wide-feature setting differs from our resident one/two-RHS
QEq. [Near-Optimal Wafer-Scale Reduce](https://arxiv.org/html/2404.15888v2),
[CS-3 sparse kernels, §§2.4 and3](https://arxiv.org/html/2604.27985v1).

## One decisive follow-on; do not start a sweep

Freeze **one complete frame997 geometric ownership, one RHS, and exactly two
changing vectors q55 then q48**. Compare a corrected exact-allgather complete
row operator with an integrated DSD-halo version on the same40×25 owners,
matrix, row term order and separately rounded accumulation. Do not compare a
packing microkernel against the historical dense gather subinterval. That old
interval excludes several checks and retains the identified implicit-UT risk.

Both arms must use the same prospective lifecycle: authenticate immutable
metadata at setup, retain equivalent current-vector finite/epoch/coverage checks,
pay required buffer reset/retirement, and prove exact all3000 output words and
unchanged matrix/metadata across the two calls. Freeze which checks are setup
versus per call before running; the distinction is a normal inspector/executor
contract, not a retrospective subtraction. The second vector prevents a cached
first-input result from passing. Expected products remain host-audit-only.

Admission first requires **actual all-owner linked code+metadata+matrix+buffers
within48,128 bytes**, with dynamic reserve unchanged; a proxy or isolated packing
ELF is insufficient. Record setup, each complete H interval and the full
setup-plus-two-H interval with consistent boundaries. Preserve every failure.
Support is a lower paid complete-operator cost with identical outputs and valid
lifecycle; a faster inner copy with a slower paid total rejects promotion for
this declared two-use workload. A longer-reuse crossover would need a separately
frozen experiment, not an after-the-fact extension of this one.

This is the smallest consequential native integration test, not a promised
launch before today's deadline: the complete3000-row halo operator is not yet
qualified. If it fails fit or paid cost, stop this encoding path rather than
changing thresholds or selecting another owner. If it passes, it supports a
component result only. An eventual paper still needs a complete independently
accepted3000-row solve, competent paired/matrix-free or split-row memory
comparators, method-owned warm starts, and predictive success on genuinely new
structure. A measured joint capacity/performance admission rule could become a
systems contribution; reordering, union formation and setup hoisting alone do
not. I would not spend the next session on more correlated union windows or
another CG variant before this integration falsifier.

Evidence: `row_owned_1d_baseline_v1/packing_tax_falsifier_v1/scalar_dsd_comparison_v1/{OUTCOME_1835UTC.md,STATIC_MEMORY.md,result-v1.json}`;
`packing_tax_falsifier_v1/CHECKED_WORKLOAD_SCOPE.md`;
`cho105_full_v1/rx_ut4_formulation_comparison_v1/result-v2.json`;
`temporal_union_halo_v1/saved-audit-v1.json`
(aeaf1b8d3d80221bd64a17753183fb24f23cb9a023a252ce7c06e0bf0e925689).
Paths in this evidence list are relative to the23September research directory
or its row-owned baseline directory, as indicated.
