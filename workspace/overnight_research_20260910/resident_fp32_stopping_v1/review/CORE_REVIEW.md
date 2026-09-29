# Independent resident-FP32 review

The frozen core `588df1bcf1d6f60b4be1baaa8d92432cfe79660b4a12cdb48d7e0e9799021ffe` has no identified prelaunch numerical/control blocker. This is an implementation review and a synthetic audit qualification, not a source-matrix result.

The reviewer read the complete approved plan, core, and current input/child-process harness. The initial cap-status and broad-ValueError classification mismatch was reported to the parent and corrected before source preparation. NumericalBreakdown/FloatingPointError now have explicit adverse dispositions; schema/status ValueErrors remain infrastructure failures. Source execution remains parent-owned.

## Independent checks

`audit_trace.py` does not import the solver. It checks saved FP32 bits for every completed update, both curvature tests, constrained Jacobi actions, ordinary beta linkage, P2(p), P(Hp), P2(r), P2(q) at checkpoints, checkpoint products and residuals, the first online predicate, restart versus terminal-cap behavior, and exact event-by-event primitive-cost dictionaries. Pairwise products use a separate row-by-row implementation instead of the production width-grouping code. High-precision represented-matrix quality, when explicitly supplied after termination, is audit-only and cannot change a checkpoint or the selected output.

Five synthetic test groups passed once in `trace-tests-v1/result.json`: 40-row complete/restarted traces for both arms; terminal cap and exact-zero projected RHS; a rounding-order/padding example; 13 trace/decision/counter corruptions; and a no-reference/no-loader AST check. No source bundle was read and no source trajectory was run. Whole-process CPU was 0.375 s and outer process wall was 0.570363 s. The parent was asked to charge 1 s to both aggregate budgets.

The complete-trace checker intentionally rejects numerical-breakdown partials as successful traces. An actual partial result would need a bounded adverse-evidence audit of only observed events, with no invented missing state.

## Interpretation limits

- An online candidate is not a validated charge result. The independent H32-as-FP64 stationarity, charge-reference error and scaled-neutrality gates decide that after termination.
- The old absolute-neutrality threshold is reported separately. These FP32 arms do not inherit the old FP64 quality contract.
- The pairwise checkpoint forms a complete CSR row locally. The preferred native 2-D SpMV has partial-row contributions and a different summation association. Whole-row scratch size and unchanged halo requirements are not a demonstrated drop-in native integration or free collective.
- The two source cases, if executed, test a single frozen starting frame. Pairwise summation and residual replacement are established methods. No speedup, device fit, trajectory generality or new-method novelty follows from these host controls.

Auditor SHA-256: `81a6b088ee5f59428685993c5a09af23f8a483805e30d372e4e662444bbfc745`.
Synthetic test SHA-256: `8da3892a7e46821314022bc536dc266a6f17e242c9637f2a1ab0594c78c15f8f`.
