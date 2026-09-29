# Experiment 001 results

Run date: 2026-07-19  
SDK: Cerebras SDK 2.10.0, build `sdk-202604101435-4586d3f0d8`  
Target: WSE-3 Fabric Simulator, one PE, f32  
Raw result set: `results/20260719T153003Z/`

## Result table

| Case | N | kappa(H) | RHS iterations | Status | Max charge error | Scaled KKT error | Cycles |
|---|---:|---:|---:|---|---:|---:|---:|
| Diatomic exact | 2 | 1.51 | 2, 2 | converged | 4.64e-8 | 1.07e-8 | 4,888 |
| Diagonal exact | 4 | 5.00 | 1, 1 | converged | 3.97e-8 | 2.10e-8 | 7,078 |
| Independent mask | 8 | 2.50 | 0, 1 | converged | 3.69e-9 | 5.31e-9 | 14,485 |
| Fixed chain | 8 | 1.23 | 3, 3 | converged | 3.45e-6 | 4.31e-7 | 27,087 |
| Fixed chain | 16 | 1.24 | 4, 4 | converged | 2.68e-7 | 3.49e-8 | 116,091 |
| Fixed chain | 32 | 1.24 | 4, 4 | converged | 4.42e-7 | 3.15e-8 | 373,167 |
| Spectral stress | 16 | 100.00 | 48, 55 | converged | 2.69e-6 | 2.10e-7 | 1,016,399 |
| Spectral stress | 16 | 10,000.12 | 1,024, 1,024 | expected max iterations | n/a | n/a | 18,730,142 |

All successful rows returned finite outputs, valid charge reconstruction, and
fresh host residuals below `atol + rtol * ||b||_2`. Charge errors are measured
against the independent FP64 KKT solution for the exact f32-rounded device
input.

## Findings

1. **The single-PE feasibility gate passes.** The same CSL source compiled for
   `N=2,4,8,16,32`; all ordinary and exact cases satisfied the host numerical
   gates.
2. **Independent RHS masking works.** In the zero-electronegativity fixture,
   the first RHS stopped at iteration 0 while the constraint RHS continued for
   one iteration.
3. **Conditioning, not local storage, is the first observed boundary.** The
   `kappa ~= 100` system converged in 48 and 55 iterations. At
   `kappa ~= 10^4`, neither RHS met tolerance after 1,024 iterations. The
   driver correctly withheld charge reconstruction and classified only the
   exact allowed max-iteration outcome.
4. **The failure is finite stagnation, not silent corruption.** The final fresh
   residuals at `kappa ~= 10^4` were `6.28e-5` and `2.34e-4`, above thresholds
   `3.21e-5` and `4.01e-5`; all returned values remained finite.
5. **Dense local work scales steeply.** With four synchronized iterations,
   fixed-chain cycles rose from 116,091 at `N=16` to 373,167 at `N=32`.
   This is compatible with a dense traversal becoming dominant, but three
   small simulator sizes are insufficient for a hardware-performance claim.

## Interpretation limits

- Cycle counts are Fabric Simulator counts, not measured WSE-3 latency or
  throughput.
- The matrices are deterministic synthetic fixtures. They establish numerical
  and mapping correctness, not chemical accuracy.
- The final residual-gap fields are zero because convergence and the 1,024th
  iteration force a fresh residual replacement. Future runs should retain the
  maximum pre-replacement gap.
- This experiment uses one PE and a dense matrix. The publishable systems claim
  still requires a matrix-free chemistry operator and rectangle-wide fused
  reductions.
