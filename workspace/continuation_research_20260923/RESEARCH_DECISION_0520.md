# Research decision at approximately 05:20 Istanbul, 23 September

The full-row 1D operator compiled successfully on all 1,000 compute PEs. Its largest compute low-memory end is 31,744 bytes, leaving 16,384 bytes below the 48,128-byte reserve ceiling. The full resident solver has not compiled or run yet.

The sole live remote operation is the saved-q55 one-product test, local exec session 83882. It has not returned an outcome. Do not launch it again or start another remote operation concurrently. The VM remains on.

## Next native experiment

After an accepted q55 audit, compile the complete ABI5 P2 solver, not the preserved three-product diagnostic. The full candidate restores period-16/recursive/cap checkpoints and the beta recurrence. It uses complete-row Neumaier products for both Hp and Hq, with one external start, at most 200 updates and 400 products. Its strict online residual threshold is 5e-7. An online candidate still requires the unchanged independent endpoint gates.

Root read the complete proposed kernel and ABI4-to-ABI5 diff. The independent runtime reviewer found no source-semantic blocker. Source-policy tests passed. Candidate generation and terminal-auditor development are local preparation, not numerical evidence.

Choose a bounded full-solve runtime only after separating the current test's simulator execution from fixed loading/readback overhead. One saved product's total host wall time is not a valid full-solve time prediction. Retain a timeout as failure rather than extending a running operation.

## What the controls actually establish

At online threshold 5e-7, host complete-row checkpoint compensation accepted after 52 updates/57 products; ordinary checkpoint accumulation reached the 200-update cap. These are P1-inner host controls with ordinary CSR search products, not the prospective native P2/all-compensated solver.

The separate four-case stopping-policy sensitivity is important counterevidence. With online threshold 1e-6 and unchanged independent gates, ordinary directional owner-first arithmetic accepted after 58 or 63 updates, while compensation accepted after 47. Thus compensation is not necessary for the represented-problem accuracy requirements on this frame. The possible advantage is reduced work at an added per-product cost; accepted native time-to-solution has not been measured.

The current 1D transport implements replication through a zero-filled 3,000-word SDK SUM collective. This is a correctness baseline, not an optimized allgather. A victory over it alone would not establish superiority over strong 1D communication.

## Claim limits

No new compensation algorithm, accepted native full solve, native solver speedup, physical wafer result, molecular-dynamics improvement or publishable contribution is established. Current evidence is one native saved-input accuracy/cost pair, host convergence controls and a complete-row memory-feasibility result. Correlated frames and a cold start do not establish chemistry or warm-start generality.
