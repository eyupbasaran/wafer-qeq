# Research checkpoint, 23 September 2026, 11:30 UTC

The filename reflects a planning estimate; the clock-verified record time is
11:30 UTC.

The authorized window ends at 19:00 UTC (22:00 Istanbul). Keep the VM on;
every result ACK must immediately cancel the installed shutdown countdown.
Root alone owns remote operations. Do not overlap VM compute.

## Verified complete CHO solve

`row_owned_1d_baseline_v1/cho105_full_v1/abi5-native-final-audit-v3/result.json`
is `PASS_NATIVE_CHO105_ABI5_SOLVE`, SHA-256
`e8045b3af1c39b478263adc51dcd539b09e18a897d548af7cccacf2eaba1eaaf`.
Its 121 runtime files have been retrieved and exactly acknowledged. Guard
shutdown was cancelled. This is SDK Fabric Simulator evidence, not hardware.

- Complete CHO105 frame0, 7x5 PEs, three full rows/PE.
- 49 updates, four accurate checkpoints, 53 H products, 580 actual pilot SUMs.
- Independently audited projected relative residual 4.5727726675e-7,
  max charge error 6.1774187543e-7, scaled neutrality 9.7856125883e-10.
- Raw root resident interval: 3,742,514 cycles. Includes startup collectives,
  excludes earlier local initialization and host load/transfers. Instrumented.
- No complete native gather or full runtime matrix-persistence proof is claimed.
- The online acceptance flag is checked with an independent FP64 endpoint;
  the native online gate arithmetic is not independently fully replayed.

## Active matched run

ABI6 compilation passed and all114 files were retrieved/ACKed. Receipt:
`3761a879c012e42b6c69374d1a580e0be4a54383f1c9d78109f8172acae63813`.
ABI6 input-only fixture manifest:
`9bcaa790830ca06a491cc6797c8e94eb7810fc76a00a58e27f37a2eb14b50a7b`.
`runtime_control_abi6_v3` was reviewed and dispatched once. Runtime namespace:
`/home/ubuntu/qeq-cho105-abi6-full-20260923-runtime-v3`.
SDK bound1200s, runner1380s, outer1440s, publication margin180s.
Do not launch again. Observe, retrieve, exact ACK/cancel, independently finalize.

Matched timing auditor reviewed at `cho105_full_v1/matched_timing_v1/audit.py`.
It requires both canonical accepted v3 audits by exact hash, rechecks raw clocks,
all35 PE counters, source boundaries, all27 readback files and exact custody.
One pair yields a descriptive simulator ratio, not statistical/hardware proof.

## Stronger conventional comparator

The complete reliable auxiliary host solve independently passed a full saved
arithmetic replay: 106 updates, seven accurate products, 113 total H products,
258 mathematical SUM values. Same endpoint gates, different disclosed budgets.
It is a reliable auxiliary implementation, not a stock LAMMPS performance run.

The authenticated saved-trace batched schedule preserves all113 useful H
products but needs only60 matrix traversals and145 mathematical SUM phases.
It has53 two-vector traversals and seven one-vector traversals. This is a
dependency schedule, not a native batched solver. Four-word guarded SUM and
paired-H runtime are still unqualified. Comparing53 against113 alone would
overstate the likely performance advantage.

## Parallel work and next decisions

- Runtime agent: bounded approximately-one-hour source milestone for true
  two-RHS CHO H and four-word SUM. No full auxiliary state machine yet.
- Control agent: additive, fixed nine-case host plan for complete CHO frames
  1,7,15 and three policies. These are development frames, not held-out data.
- Screen agent: final additive v3 large-H profile adapters, bound to actual
  closed ABI6-v3 predecessor; mocked generated-preflight integration tests.
- Root: finish matched solve, then profile the large3000-row ordinary H path.
  Avoid another expensive full3000 run until the H bottleneck is understood.

No publishable result is established. Accepted full-solve evidence is substantive
implementation progress. Publication still needs a credible strong comparator,
broader complete systems and a result attributable to a defensible mechanism.

## Literature implication

Iterative/constrained QEq and paired auxiliary CG are prior art. The 2015 ALCF
operational report describes dual-CG communication bundling, and current LAMMPS
documents parallel S/T QEq. The iQEq paper below compares iterative and direct
4G-HDNNP charge solving, including size/accuracy dependence; its Gaussian/Ewald
operator differs from our cutoff ReaxFF matrix. It does not establish novelty
for our recurrence or a directly comparable performance number.

- https://docs.lammps.org/fix_qeq_reaxff.html
- https://www.alcf.anl.gov/sites/default/files/2020-08/CY2015_ALCF_OAR.pdf
- https://arxiv.org/html/2502.07907v2
- https://www.numerical.rl.ac.uk/media/people/nick-gould/GoulHribNoce01_sisc.pdf

The plausible question remains accepted-solve cost under per-PE memory and
finite-precision constraints, including a genuinely batched auxiliary baseline.
Do not call generic batching, projection, selective precision or vectorization
new. A performance gain from repairing a weak scalar implementation is useful
engineering, but is not sufficient publication evidence by itself.
