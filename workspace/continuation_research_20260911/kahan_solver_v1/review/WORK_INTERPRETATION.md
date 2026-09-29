# Kahan checkpoint control: logical-work interpretation

11 September 2026. Saved-result review only: no solver, matrix application, SSH or device run was performed for this note. The new run returned its first online candidate; its independent trace/true-quality audit is pending at the time of writing. The previous pairwise and blocked endpoints were independently accepted. The comparison below is therefore conditional on the new candidate passing the same offline gates.

## Counts from the exact result records

All three use the same R1_1000 H32 with 1,259,602 stored coefficients, zero start, unchanged Krylov recurrence and checkpoint trigger. Only checkpoint Hq accumulation changes.

| Logical quantity | New Kahan | Accepted full-row pairwise | Accepted 40-block pairwise |
|---|---:|---:|---:|
| Completed updates / CSR Krylov H products | 55 | 59 | 58 |
| Checkpoint H products | 6 | 7 | 7 |
| All H products | 61 | 66 | 65 |
| Restarts | 5 | 6 | 6 |
| FP32 scalar reductions | 596 | 643 | 633 |
| Krylov coefficient products / logical CSR accumulated entries | 69,278,110 | 74,316,518 | 73,056,916 |
| Checkpoint coefficient products | 7,557,612 | 8,817,214 | 8,817,214 |
| Total coefficient products | 76,835,722 | 83,133,732 | 81,874,130 |
| Checkpoint add/subtract operations | 30,230,448 | 10,731,000 | 12,698,938 |

Kahan's last row is exactly 6 x 4 x 1,259,602. Pairwise counts its padded tree additions. Blocked counts 11,375,938 local-tree plus 1,323,000 global-tree additions. Coefficient products are counted once; these totals do not include vector dot-product multiplications. Logical CSR accumulated entries are not a claim about inspected CPU or device instructions.

Relative to full-row pairwise, Kahan uses four fewer Krylov products, one fewer checkpoint, one fewer restart and 47 fewer scalar reductions. It saves 6,298,010 coefficient products but adds 19,499,448 checkpoint add/subtract operations. Relative to blocked, it uses three fewer Krylov products, one fewer checkpoint/restart and 37 fewer reductions; it saves 5,038,408 coefficient products but adds 17,531,510 checkpoint add/subtract operations.

Neither method dominates every work category. Kahan also has a serial dependency chain within each row; a pairwise tree has different storage, scheduling and communication requirements. Neither equal weighting of operations nor host NumPy time establishes a Cerebras winner. Candidate bookkeeping, preprocessing, projections, preconditioning, vector operations and setup remain paid work, not free exclusions.

## A conditional break-even equation, not a timing prediction

Let K be the cost of one ordinary Krylov matrix product, P one full-row pairwise checkpoint Hq, C one Kahan checkpoint Hq, and R a hypothetical common cost per scalar reduction. Let V_a include all remaining non-matrix/non-reduction arithmetic and protocol costs, and S_a setup, for arm a. This simplified non-overlap model gives:

- Kahan: 55K + 6C + 596R + V_K + S_K.
- Pairwise: 59K + 7P + 643R + V_P + S_P.

Kahan is faster in this model only when
`6C - 7P < 4K + 47R + (V_P - V_K) + (S_P - S_K)`.

Replacing P by blocked-checkpoint cost B gives the corresponding right side `3K + 37R + (V_B - V_K) + (S_B - S_K)`. These symbols must be measured for the complete chosen implementation; reductions may not have one constant cost, and overlap may invalidate additive pricing. Under the deliberately artificial assumptions K=P, R=0 and equal V/S, the pairwise comparison requires C/P < 11/6. This is an illustration of why fewer H calls alone is insufficient, not a measured threshold for the current backend.

Do not insert the earlier native192 Neumaier/ordinary 1.9457 timing ratio into this equation. That experiment used a different compensated algorithm, directional/native ownership, a 192-row principal matrix and paid observer instrumentation, not these full-row Kahan and pairwise checkpoints on water3000.

## Decision

If independent quality and trace checks pass, this is a useful standard control: a modest reduction in expensive recurrence/checkpoint events purchased with substantially more checkpoint arithmetic. It weakens an argument that the particular blocked tree is necessary for the observed cold-start progress, but establishes neither a cheapest accepted solve nor a native speedup. The capped CSR endpoint is not an accepted-solve speedup denominator. One evolved geometry does not establish reliability, warm-history benefit or novelty.

The next performance-relevant question is whether the saved recurrence/checkpoint/reduction work pays for an implementable accurate checkpoint on a fixed ownership and memory budget. That requires accepted-solve evidence and matched paid costs, not choosing a winner from these counts alone.

## Exact controlling records

- New `../evidence-v1/result.json`: SHA256 `79af910cf8d0afac2fea11495dbe305e01f97d066f4f908729d10a381fa17b93`.
- Prior `../../../continuation_research_20260910/r1_1000_policy_v1/case-pairwise-v1/result.json`: SHA256 `4a9c07f31500b60d5e18fbdee24a945f2f96fe56b6b262b06a2cdb57621a2d8f`.
- Prior `../../../continuation_research_20260910/r1_1000_policy_v1/case-blocked-v1/result.json`: SHA256 `00d6720deb5ad465a4fd0d38bf592d13839e1828b671e9d7c781832094c2a8b6`.
- Prior accepted-quality scope: `../../../continuation_research_20260910/r1_1000_policy_v1/RESULT.md` and its pinned independent audits.

The first read-only JSON display used PowerShell's case-insensitive object conversion, which rejected distinct trace keys `step_pHp` and `step_PHp`. No result was inferred from that failed display. Re-reading with case-sensitive hashtables preserved both keys and supplied the counters above. No evidence was modified.
