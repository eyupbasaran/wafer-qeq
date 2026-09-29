# Baseline quality and the full-solver gap

26 September 2026. Bounded local review of retained artifacts; no new execution.

## Decision

The current dense/halo pair is a useful controlled implementation comparison.
The dense arm is our own row-owned exact-gather control. It is **not the existing
SDK-derived 2D hypersparse SpMV baseline**. A win against it would support an
engineering choice for this matrix and two inputs, not a competitive full-QEq
performance or publication claim. The stronger SDK comparator already exists
and should be brought back into the evaluation.

For the paths below, `F` means
`continuation_research_20260912/full3000_operator_v1/`; `P` means
`continuation_research_20260926/prevalidated_executor_v1/`.

## The closest established comparator we actually tested

The strongest directly relevant retained case is the **ordinary SDK-derived
hypersparse 2D matrix-block operator on all 3,000 rows**, frame 997, with 1,259,670
nonzeros and a 40-by-25 compute grid. Its seed-0 symmetric permutation passed
all 3,000 outputs for one `H32 * chi32` application. The acceptance rule was
exact dyadic error bounded by `117/(2^24-117)` times the exact row absolute
product sum. Its instrumented READY-to-DONE interval was **249,380 cycles**;
the original ordering's single observation was 276,282 cycles.

Primary evidence: `F/permutation_known_answer_v1/final-audit-v1/result.json`,
lines 2, 10–21, 33–46; SHA-256
`4e2579aa084ad2cb9b3915fb6939429e41e97cd146d7627529485d4ed8d5cbd2`.
The result explicitly leaves arbitrary-input correctness, repeated calls and
full-solver execution unqualified. `F/PERMUTATION_RESULT.md` records the
9.737% one-observation reduction and static endpoint decrease from 48,320 to
43,616 bytes. This is useful engineering evidence; ordinary permutation is
not a novel algorithm, and variability was not measured.

Exact reuse targets:

- Source: `F/partition_candidate_v1/source/{kernel.csl,layout.csl,hypersparse_spmv/pe.csl}`;
  ancestry: `F/source-v1/source-manifest.json`.
- Build: `F/permutation-compile-v1/retrieved/build`; fixture:
  `F/partition_candidate_v1/input-v1`; mapping:
  `F/partition_candidate_v1/permutation.npz`.
- Driver: `F/permutation_known_answer_v1/driver.py`; returned driver:
  `F/permutation-ordinary-runtime-v1/retrieved/simulator_driver.py`.
- Controls: `F/permutation_ordinary_runtime_once.py` and
  `F/permutation_ordinary_runtime_remote.py`; audits:
  `F/permutation_known_answer_v1/{audit.py,audit_attempt.py,protocol_validation.py,GATE.md}`.
- Returned evidence: `F/permutation-ordinary-runtime-v1/retrieved`; runtime
  receipt `cdba0505d2d871ce56c0506b1f01a4d3513989b8ea252245bd5f2679d97b6ccf`.

The retained SDK README describes 2D matrix/vector distribution and recommends
reordering for imbalance:
`continuation_research_20260910/native192_compensated_v1/source/benchmarks/spmv-hypersparse/README.rst:23–27`.
`F/source-v1/hypersparse_spmv/pe.csl:22` selects ordinary association or Kahan;
the ordinary north/south updates at lines 637 and 670 accumulate local matrix
block products, followed by inter-PE partial-sum combination. This is an
**SDK-derived implementation with reviewed changes and instrumentation**,
not an untouched stock benchmark or an established best-performing baseline.

The 249,380-cycle figure cannot be divided into today's root bracket to claim
a speedup: inputs, ordering, accumulation, one-versus-two calls and timed scope
all differ. The earlier fixed-chi driver does not qualify today's q55/q48 pair.

## Existing integration progress and its limit

The earlier 192-row case is a 192-by-192 principal matrix with 7,180 terms on
8-by-8 PEs. Ordinary and Neumaier modes evaluated s, t, q and repeated q with
stage replay (`continuation_research_20260910/native192_compensated_v1/RESULT.md:20–40`).
It is useful arithmetic/transport qualification, not a complete 192-atom solve.

There is also a later full-3,000-row **two-update resident pilot** on 50-by-30
PEs. Its independently checked Hp, reductions and recurrence trace passed:
`continuation_research_20260916/clock_fix_v1/runtime-numerical-audit-v1/result.json:2,19–20,124,217`.
Status is `PASS_RESIDENT_PILOT_HP_REDUCTIONS_AND_TRACE_ONLY`, with
`full_solver_qualified: false`. Thus integration need not start from zero;
converged, independently accepted solver execution remains missing. Its
different geometry and timing scopes cannot be spliced into today's pair.

## Retained checking overhead in both current arms

The new prevalidated policy removes static semantic scans, while preserving
the row arithmetic and its checks. In both kernels, `regular`/`checked` and
`fp_add/sub/mul` are at lines 44–63. Dense `complete_rows` is at lines 94–107;
sparse is at 301–314 (`P/candidate-v1/{dense,sparse}/source/kernel.csl`).
Each nonzero performs one multiply, four add/subtract operations, five
primitive-result regular checks, one Neumaier comparison/branch and one
`status[10]` increment. Each row adds a final checked correction.

For two applications per arm, the retained source-level counts are:

- 2,519,340 matrix terms and term-counter increments;
- 12,602,700 primitive-result regular checks, including 6,000 final row checks;
- 2,519,340 Neumaier branch decisions.

These reproduce `continuation_research_20260926/operator_harness_v2/MEASUREMENT_CRITIQUE.md:7`.
They are **not emitted instruction, memory-store or cycle counts**. Common
instrumentation may dominate or dilute transport differences; the observed
row/distribution phases are needed. Removing static validation does not make
this a minimal production row kernel. Source arithmetic equality also does
not prove identical emitted instructions; see `MEM_AND_CODE_REVIEW.md`.

## Minimum useful path to an apples-to-apples full solve

1. Establish the immediate operator bridge using the retained ordinary SDK
   algorithm: authenticated q55/q48 under the correct permutations, all 6,000
   outputs, repeated-state/reset validation and comparable setup-plus-two-H
   accounting. Preserve its ordinary accumulation and adopt a prospective
   common accuracy requirement with an association-appropriate oracle. Do not
   force Neumaier bitwise agreement onto the SDK algorithm or silently relax
   the existing pair's oracle. Charge required layout conversions. Distinguish
   a same-ordering control from an independently well-mapped SDK comparator.
2. Connect both operators to the same complete resident projected-PCG/QEq
   workflow, reusing the pilot and checkpoint work: same represented H/chi,
   charge constraint, preconditioner, start state, stopping limits and
   checkpoint/restart policy. Exercise actual evolving directions, independent
   residual recomputation, projection and any restarts. Prove complete-solver
   memory fit, not just operator fit.
3. Compare total cost to an independently accepted endpoint, including setup,
   H applications, reductions, vector updates, conversions and checkpoints.
   Existing endpoint targets are projected residual <=1e-6, maximum charge
   error <=1e-6 and neutrality <=2^-24
   (`continuation_research_20260922/checkpoint_trace_v2/NEXT_DECISION.md:23–25`).
   Passing two fixed products or a recursive residual is insufficient.
   Ordinary SDK arithmetic is a valid competitor if it reaches the same
   accepted quality; it need not reproduce Neumaier's association.
4. After one correct complete solve, establish repeats and additional
   frames/sizes before broad performance or publication claims. A component
   improvement alone does not settle whether the full solver benefits.

Recommendation: finish and audit the current paired observation, then use it
to choose an implementation. Do not promote it as a publishable full-QEq
result. The decisive research test is whether the proposed communication and
numerical policy lowers **accepted full-solve cost against the SDK-derived 2D
baseline**, at comparable resources and numerical quality. Current evidence
does not yet answer that question.
