# Blocked-checkpoint trajectory: passed numerical feasibility

10 September 2026. Exactly one new local CPU source trajectory and one
independent saved-trace audit completed. Neither historical control was rerun.
No SSH, VM, compiler or simulator operation was performed.

## Result

The frozen40-block FP32 checkpoint policy returned its first online candidate
at58completed updates, after7checkpoints and6restarts. It used58Krylov H actions,
7checkpoint H actions and633logical FP32 global scalar reductions. The independent
checker reconstructed every saved update, all block partials and all counters,
and confirmed the unchanged prefix through update16 before the first changed
checkpoint product. Its72H-equivalents were audit work, not solver work; it ran
no solver and performed no new reference factorization.

At the actual returned charge:
- True projected stationarity:3.596211739234066e-7; target<=1e-6.
- Maximum error against the qualified represented-H32 reference:
  3.723668466903973e-7 e; target<=1e-6 e.
- True scaled neutrality:3.8026378447984606e-9; target<=2^-24.
- Total charge:-5.5730342864990234e-6 e. This fails the older1e-10 e absolute
  neutrality threshold, which is not equivalent to the scaled criterion.

## What changed relative to the previous evidence

The earlier block-association study evaluated seven unchanged saved charge
vectors. This experiment starts from zero and lets the blocked fresh residual
change subsequent restarts and search directions. It therefore closes the
specific missing changed-trajectory feasibility test on the development frame.

The historical full-row pairwise policy also returned at58updates with7checks,
6restarts and633logical scalar reductions. Its charge error was3.566657228448733e-7 e
and absolute total charge1.4007091522216797e-6 e. The blocked case does not reduce
these work counts. Its maximum charge error is slightly higher and its absolute
total-charge error is higher; both pass the current numerical contract. Blocked
checkpoints also perform12,722,430tree additions (11,399,430local and1,323,000global)
versus10,731,000for the full-row control. These are arithmetic counts, not native
instruction counts or measured timing. The blocked residual norm is slightly
lower, which does not establish an overall quality improvement.

The historical CSR-checkpoint policy capped at200 and failed its charge-error
gate. It remains an unsuccessful control, not a latency denominator. Do not
report200/58 or any host elapsed-time ratio as a speedup.

## Limits and next decision

This is one initial water3000 frame, an FP32 CPU model, and a prescribed
deterministic block association. Ordinary Krylov SpMV and global sums still use
SciPy/NumPy. Native SDK accumulation order, full distributed communication,
compiled residency, accepted-solve simulator cycles and chemical force/trajectory
accuracy remain unqualified. No algorithmic novelty or publication-ready gain
has been established.

Proceed to a prospectively frozen held-out-input protocol before further tuning
this frame or porting the complete solver. Existing source files specify the
same-model chemistry, but onlyrun0has been qualified. Freeze three replica
velocity seeds, sampling steps and an equilibration assessment before looking
at solver outcomes; retain all six cases and treat replica as the sampling
cluster. Initial coordinates shared across replicas do not make them independent
chemical systems. A standard stable control and eventual complete accepted-solve
cost comparison are still needed. Any false online acceptance blocks a declared
reliability claim; a simpler successful lower-cost control may remove the reason
to use the tree checkpoint policy.

## Evidence and operation closure

- Source outer receipt:`run-v1/result.json`, SHA256
  `2268bbf46d49626581a40fcfaccdd1cb548d75e40c6a94f5b11109c42c9d155e`.
- Independent audit:`audit-v1/evidence/result.json`, SHA256
  `67e181fa3fa805fd8acfbc140414c0a8bfb59556b97036f76037f9be977f11e2`.
- Final bounded receipt:`audit-v1/result.json`.
- Conservatively charged aggregate32.46318750000502active-wall and32.359375CPU
  seconds, including preparation/tests and both final-record charges, below180.
  These are execution-accounting values, not accelerator performance metrics.
- Runtime:Python3.11.7, NumPy2.4.4, SciPy1.17.1, localWindowsCPU. Full metadata,
  source pins, failures and raw traces are preserved in this namespace.

Operation complete. No additional source cases or unattended campaign are active.
