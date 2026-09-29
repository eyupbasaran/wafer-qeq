# Independent audit of the two resident-FP32 controls

The pairwise-checkpoint arm returned a charge vector that passes the prespecified represented-matrix accuracy gate. The CSR-checkpoint arm exhausted its 200-update allowance and failed the charge-error gate. These are CPU-only, single-frame numerical results; neither is an on-device solver result.

The independent audit ran once after both source processes had ended. It imported no solver, started no trajectory, and authenticated the exact preparation, solver-only bundle, frozen source, batch, per-case capture, saved arrays and preserved input closure. All 258 completed updates and 52 checkpoints passed bitwise FP32 recurrence and decision checks, including the first online stopping point, all restart links and the complete primitive-cost ledger.

## Returned endpoints

The common offline gate is true projected stationarity at most 1e-6, maximum charge error against the qualified H32 KKT reference at most 1e-6 e, and scaled neutrality at most 2^-24. It is evaluated using represented H32/chi32 in FP64 after solver termination.

| Observation | CSR checkpoint | Pairwise checkpoint |
|---|---:|---:|
| Solver disposition | Cap at 200 updates | First online return at 58 updates |
| Checkpoints / restarts | 45 / 44 | 7 / 6 |
| True projected stationarity | 8.6485864e-7 | 3.7107879e-7 |
| Maximum charge error, e | 2.3741856e-6 | 3.5666572e-7 |
| Scaled neutrality | 1.5800265e-8 | 9.5574319e-10 |
| Absolute charge sum, e | 2.3156404e-5 | 1.4007092e-6 |
| Joint offline gate | Fail: charge error | Pass |
| Old absolute-neutrality gate, 1e-10 e | Fail | Fail |

No CSR checkpoint passed all three offline gates. Some earlier pairwise checkpoints passed the offline gate, beginning at update 48; none met the frozen online predicate until update 58. The reported output is the first online return at 58. Earlier vectors were not selected or fed back into the solver.

The pairwise arm used the same FP32 Krylov products and all other recurrence operations as the CSR arm. Only its checkpoint Hq accumulation used separately rounded canonical products, power-of-two positive-zero padding and adjacent-pair FP32 sums. Each nonterminal checkpoint supplied its own fresh FP32 residual for a full restart. No FP64 reference, reference residual or reference charge entered either source process.

## Cost accounting

| Logical operation | CSR checkpoint | Pairwise checkpoint |
|---|---:|---:|
| Krylov H products | 200 | 58 |
| Additional checkpoint H products | 45 | 7 |
| Constrained Jacobi inverse actions | 200 | 58 |
| Logical global scalar reductions | 2,319 | 633 |
| Checkpoint active coefficient multiplications | 56,693,970 | 8,819,062 |
| Explicit checkpoint tree additions, including padding | Not this arm | 10,731,000 |
| Explicit zero-padding lanes across checkpoints | Not this arm | 1,932,938 |

These reductions include diagnostic curvature checks and stopping/maintenance work. They are logical host-operation counts, not a scheduled device collective count. The pairwise checkpoint has an explicit accumulation workload; it is not a free replacement for an ordinary SpMV. This unsuccessful-cap-versus-success comparison is not a measured speedup.

The additional independent audit performed 364 H applications against saved vectors or qualified references. They are audit-only and excluded from solver costs. Source cases consumed 2.7989219 s of subprocess wall time and 2.6875 s of full child CPU. The original shared source allowance has 754.2032206 s remaining. This audit used 1.375 s full process CPU and 1.615481 s outer process wall; a conservative 2 s charge was reported to the parent, separate from the earlier 1 s synthetic-audit-test charge.

## Limits on the conclusion

This result supports a feasible FP32 stopping-and-replacement policy for this one frozen matrix under the stated scaled-neutrality gate. It does not establish the old absolute-neutrality contract, a general chemical accuracy tolerance, robustness on trajectories, or a new iterative method. Pairwise summation and residual replacement are established techniques.

The checkpoint tree accumulates a complete CSR row locally. The qualified native Cerebras baseline distributes row partial sums across a 2-D layout. Its arithmetic association, additional resource needs and the integration of this checkpoint policy remain unqualified. The whole-row scratch estimate cannot be presented as a drop-in native memory cost. No native timing or full-solver speedup is inferred.

## Evidence identity

- Audit result: `c1d3484010d25e7fccba2630f8765ef13edd7bd561f1e235e925aca7c54094fe`.
- Actual-evidence auditor: `797ceda15d25b0bb0775a9ba9c918c059d871d9a3826a8e5fa2ef43c0eca28ed`.
- Independent trace auditor: `81a6b088ee5f59428685993c5a09af23f8a483805e30d372e4e662444bbfc745`.
- Frozen core: `588df1bcf1d6f60b4be1baaa8d92432cfe79660b4a12cdb48d7e0e9799021ffe`.
- Source batch: `b644e1de8ca857af2448fb0e2fa18bcf0727cbfed0b0269fa688542a8a15dbcf`.
- Solver-only bundle: `8322ff51aefb96e3954974320bad668c263baa3adf277a0b17d6d37e3f321ed3`.

All earlier source, tests and evidence were preserved. No additional source cases were requested or run by this reviewer.
