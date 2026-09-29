# Source-conditioned collective phase ledger

Both qualified host controls receive the same dependency-preserving packing. These are prospective SUM phases, not observed native calls or a latency estimate.

| Cohort | Control | Saved logical scalar sums | Prospective packed SUM phases | Saved H products |
|---|---|---:|---:|---:|
| bootstrap (997–1000) | linear_q_v1 | 1974 | 1743 | 203 |
| bootstrap (997–1000) | aux_seeded_projection_v1 | 1414 | 1290 | 362 |
| evaluation (1001–1016) | linear_q_v1 | 7226 | 6369 | 745 |
| evaluation (1001–1016) | aux_seeded_projection_v1 | 4133 | 3653 | 734 |
| all (997–1016) | linear_q_v1 | 9200 | 8112 | 948 |
| all (997–1016) | aux_seeded_projection_v1 | 5547 | 4943 | 1096 |

For one projected invocation, C is the number of checkpoints, U completed updates and P actually executed preconditioners. Logical sums = 4 + 7C + 8U + 2P; packed phases = 3 + 5C + 7U + 2P. An ordinary continuation has seven pre-branch phases plus two preconditioner phases. A checkpoint-terminal update has seven plus five; a checkpoint-restart update adds another two. Initial paid checkpoint and initial preconditioning are counted separately.

Each auxiliary solve has 2 + 2U logical sums and 1 + 2U packed phases. The s and t solves remain sequential source invocations. Reconstruction has two logical sums and one packed phase after both endpoints. This is the auxiliary-seeded projected control, not a pure auxiliary competitor.

## Explicit phase dependencies

### projected_setup: 4 logical sums → 3 phases

1. [sum(chi)] — Resident chi and w; first chi projection.
2. [sum(rounded first-pass Pchi)] — First mean subtracted in FP32.
3. [sum((-P2chi)^2); sum(w)] — Second projection rounded; both local norm and w terms available. Setup guard precedes checkpoint.

### projected_checkpoint: 7 logical sums → 5 phases

1. [sum(q_before)] — Checkpoint branch has been taken.
2. [sum(rounded first-pass Pq)] — First charge projection rounded.
3. [sum(H(P2q)+chi)] — Second charge projection rounded, then complete Hq and gradient addition.
4. [sum(rounded first-pass Pg)] — First gradient projection rounded.
5. [sum(fresh^2); sum(q_after); sum(abs(q_after))] — Second gradient projection/negation rounded; all final statistic terms available.

### projected_update_before_branch: 8 logical sums → 7 phases

1. [sum(p_candidate)] — Existing r, p and rho.
2. [sum(rounded first-pass Pp)] — First search projection rounded.
3. [dot(p,Hp); sum(Hp)] — Second search projection and H product complete. Preserve pHp guard before consuming mean to form PHp.
4. [dot(p,PHp)] — Rounded PHp formed from previous mean; alpha uses this value, not pHp.
5. [sum(r-alpha*PHp)] — Alpha known; rounded residual update.
6. [sum(rounded first-pass Pr)] — First residual projection rounded.
7. [sum(r_after^2)] — Second residual projection rounded; norm/eta must precede checkpoint decision.

### constrained_preconditioner: 2 logical sums → 2 phases

1. [sum(B*r)] — Chosen residual known after checkpoint/no-checkpoint branch; local B*r formed.
2. [dot(r,z)] — Constraint scalar known and z=B*r-w*sum(B*r)/d rounded.

### auxiliary_initialization: 2 logical sums → 1 phases

1. [sum(b*b); dot(r,B*r)] — Initial Hx, r=b-Hx and z=B*r exist before reduction. Preserve bnorm and rho validation before eta.

### auxiliary_update: 2 logical sums → 2 phases

1. [dot(d,Hd)] — Current d and H product available.
2. [dot(r_new,B*r_new)] — Curvature determined alpha, then rounded x/r/z updates. Not packable with old curvature.

### charge_reconstruction: 2 logical sums → 1 phases

1. [sum(s); sum(t)] — Both separately invoked auxiliary solves returned SOURCE_TARGET; denominator check precedes q=s-(sum(s)/sum(t))*t.

## Limits

- Prospective source-conditioned packing schedule, not observed native allreduce calls or latency.
- Preserves source macro-operation and algorithmic checkpoint/return boundaries; not a globally optimal schedule or a lower bound.
- Same competent within-operation packing is applied to both host controls, without speculative branch work or batching the separately invoked s/t solves.
- A packed phase corresponds to one prospective vector SUM only if ownership, FP32 association, synchronization and failure semantics are qualified natively.
- Counts exclude SpMV transport, wrapper/entrypoint barriers, finite/positivity/error aggregation, copies, local vector work, and reference/audit operations.
- Scalar pHp remains a positivity guard; pPHp remains the alpha denominator. Both two-pass projections are retained.
- No multiplication by native192 cycle measurements: full-water mapping, complete Kahan checkpoint implementation and end-to-end cost remain unqualified.
- Saved accepted branch trajectories are conditioned on the existing host arithmetic; native reassociation could change branches and counts.
- Packing pHp with sum(Hp), or auxiliary bnorm with rho, moves available reductions across intermediate numeric guard checks. Guard order can be retained before consuming results, but failed-path work and failure-status precedence need separate qualification; this ledger covers saved successful paths only.

Every saved per-frame logical counter, checkpoint delta, restart preconditioner delta and cohort aggregate is reconciled. Source hashes, input hashes, source-function line locations and every frame are retained in result.json. Existing independent audit receipts bind the saved sequences; this ledger does not repeat their scientific computations.
