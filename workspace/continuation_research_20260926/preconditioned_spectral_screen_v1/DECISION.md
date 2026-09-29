# Fixed spectral screens: do not promote today

All five preconditioned-spectrum FP64 endpoints passed the independent charge,
projected residual and neutrality checks. All started at zero; the reference
was read only after the trajectories finished. Five algebra tests passed first.

| Preconditioner | Accepted updates | Reduction vs Jacobi | Extra rank-vector reductions |
| --- | ---: | ---: | ---: |
| Constrained Jacobi | 45 | 0% | 0 |
| 32 lowest preconditioned modes | 45 | 0% | 90 |
| 8 highest preconditioned modes | 43 | 4.44% | 86 |
| 32 highest preconditioned modes | 36 | 20.00% | 72 |
| 16 low + 16 high modes | 41 | 8.89% | 82 |

The largest-mode candidate improves the iteration count, but none meets the
prospective 30% follow-up threshold. Retire these candidates for today's native
implementation work. Do not raise the basis rank adaptively to chase the target.

The two eigenbasis searches consumed 4,355 H products including residual
checks. This total is a screen cost, not the high32 candidate's isolated setup
cost: high32 used 143 eigensolver H products, 32 mode-residual checks and 32
additional AZ products during coarse construction. It also stores Z and AZ
(192,000 coefficients at rank32) and a 32-by-32 coarse matrix. Its 36 applications
add 72 rank32 reductions (2,304 global dot scalars), besides the ordinary CG
reductions. No native costs have been measured. Diagnostic true-residual Hq
products were performed every update in this FP64 screen; this is different
from the resident solver's periodic reliability checks.

The approximate preconditioned spectral extreme ratio is 51.35. Low modes are
clustered near 0.244-0.250; removing them scarcely helps this RHS. The high-mode
result shows that the first unpreconditioned-low-mode screen was too narrow to
reject all spectral corrections. Neither screen proves that a different basis,
changed frame, difficult matrix or warm-start/recycling workload cannot benefit.

No method novelty, FP32 correctness, linked fit, MD-frame reuse, native speedup
or publication readiness is established. The current main native dense/sparse
pair remains the priority. These files preserve a useful rejected direction,
not an experimental success to present as a Cerebras performance gain.
