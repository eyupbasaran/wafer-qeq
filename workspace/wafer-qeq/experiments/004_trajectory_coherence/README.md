# Experiment 004: trajectory-coherent QEq

## Research question

Can temporal coherence in a smooth QEq trajectory reduce total WSE-3 work
without changing the converged charges or weakening the residual contract?

This first controlled study compares three initial guesses for the two fused
auxiliary systems:

1. `cold`: zero on every frame;
2. `previous`: the preceding frame's device solution;
3. `extrapolated`: `2*x[t-1] - x[t-2]`, falling back to `previous` on frame 1.

Every arm starts frame 0 from zero and evolves only from its own prior f32
device results. The same generated 32-atom trajectory, matrix rounding,
tolerances, residual-replacement policy, and solver kernel are used in all
arms. No arm receives an oracle-derived initial guess.

## Measurement contract

The PE launches `prepare_initial` immediately before `solve`. Timestamps cover
both launches, so reported total device cycles include predictor work and the
solver's reliable residual safeguards. Host-to-device matrix/RHS transfers and
device-to-host validation transfers are excluded; they are identical or
measurement-only operations outside the kernel comparison.

Primary endpoints are complete-sequence and steady-state (frames 1 onward)
on-PE cycles. Synchronized fused-loop iterations are explanatory, not the sole
endpoint. Every completed frame must also pass:

- final fresh residuals within 1.25 times the mathematical threshold;
- maximum charge error versus an independent KKT solve of the f32-rounded
  input at most `1e-3`;
- charge-constraint residual at most `1e-4`;
- scaled KKT backward error at most `1e-4`;
- finite output and explicit success statuses for both right-hand sides.

The prior-frame arm is expected to beat cold starts in both steady-state
iterations and total device cycles. Extrapolation is not required to win: a
neutral or negative result is important because extrapolation can overshoot
when the solution changes are already below the stopping threshold.

## Run on SDK 2.10

From the repository root:

```bash
source /home/ubuntu/cerebras_env.sh
bash experiments/004_trajectory_coherence/commands.sh
```

Use unique `OUT_DIR` and `RESULT_DIR` values for repeat runs. Raw per-frame
JSONL and aggregate JSON/CSV are written under the ignored `results/` tree.
The durable, reviewed result belongs in `RESULTS.md` after replication.

## Scope boundary

The trajectory is deterministic and QEq-shaped but generated. It establishes
the WSE execution and measurement mechanism, not a chemistry-general claim.
The publishable follow-up must repeat the protocol on provenance-recorded
ReaxFF or fourth-generation-potential trajectories and sweep displacement
magnitude, system size, tolerance, and predictor order.
