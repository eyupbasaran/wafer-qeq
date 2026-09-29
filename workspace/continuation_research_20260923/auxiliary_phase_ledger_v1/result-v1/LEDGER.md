# Reliable auxiliary packed SUM-phase ledger

Saved successful host paths only. These are prospective dependency-preserving phases, not observed native calls or timings.

| Window | Method | Ordinary H | Accurate H | Logical sums | Packed phases |
|---|---|---:|---:|---:|---:|
| bootstrap | reliable_auxiliary | 454 | 28 | 1044 | 984 |
| bootstrap | linear_q | 179 | 24 | 1974 | 1743 |
| bootstrap | hybrid | 344 | 18 | 1414 | 1290 |
| evaluation | reliable_auxiliary | 1078 | 112 | 2700 | 2460 |
| evaluation | linear_q | 649 | 96 | 7226 | 6369 |
| evaluation | hybrid | 665 | 69 | 4133 | 3653 |
| all | reliable_auxiliary | 1532 | 140 | 3744 | 3444 |
| all | linear_q | 828 | 120 | 9200 | 8112 |
| all | hybrid | 1009 | 87 | 5547 | 4943 |

## Auxiliary dependencies

### auxiliary_initialization

1. sum(b*b), dot(r,B*r). Initial Hx, r=b-Hx and z=B*r exist before reduction. Preserve bnorm and rho validation before eta.

### auxiliary_update

1. dot(d,Hd). Current d and H product available.
2. dot(r_new,B*r_new). Curvature determined alpha, then rounded x/r/z updates. Not packable with old curvature.

### charge_reconstruction

1. sum(s), sum(t). Both separately invoked auxiliary solves returned SOURCE_TARGET; denominator check precedes q=s-(sum(s)/sum(t))*t.

### projected_checkpoint

1. sum(q_before). Checkpoint branch has been taken.
2. sum(rounded first-pass Pq). First charge projection rounded.
3. sum(H(P2q)+chi). Second charge projection rounded, then complete Hq and gradient addition.
4. sum(rounded first-pass Pg). First gradient projection rounded.
5. sum(fresh^2), sum(q_after), sum(abs(q_after)). Second gradient projection/negation rounded; all final statistic terms available.

### auxiliary_charge_setup

1. sum(chi). Resident chi and w; first chi projection.
2. sum(rounded first-pass Pchi). First mean subtracted in FP32.
3. sum((-P2chi)^2). Both chi projections complete; norm defines common checkpoint denominator. No sum(w) is executed by this auxiliary source.

### fresh_auxiliary_residual

1. dot(r,B*r). Fresh accurate Hx completed, r=b-Hx and B*r exist; rho0 defines the subsequent correction target. Preserve residual/solve boundary.

## Counts and symbolic frontier

The complete auxiliary schedule has {1: 3204, 2: 180, 3: 60} phases by payload width. There are 120 initialization packs, 60 reconstruction packs, and 60 three-lane checkpoint-statistic packs. Each fresh auxiliary residual retains its own scalar phase. All 40 rejected checks are paid. Commit summaries overlap nested work and add no second charge.

T_method = Hordinary*Ch + Haccurate*Caccurate + Nphase*Csum + V_method. V contains unpriced vector/history work, barriers, guards, residency and other omitted costs. Csum assumes equal phase cost; the width-resolved auxiliary reduction cost is N1*Csum1 + N2*Csum2 + N3*Csum3.

The following expressions are T_left - T_right, before adding V_left - V_right. A negative total favors the left method. They are not measured speedups.

- bootstrap, hybrid_minus_linear_q: 165*Ch + -6*Caccurate + -453*Csum.
- bootstrap, reliable_auxiliary_minus_linear_q: 275*Ch + 4*Caccurate + -759*Csum.
- bootstrap, reliable_auxiliary_minus_hybrid: 110*Ch + 10*Caccurate + -306*Csum.
- evaluation, hybrid_minus_linear_q: 16*Ch + -27*Caccurate + -2716*Csum.
- evaluation, reliable_auxiliary_minus_linear_q: 429*Ch + 16*Caccurate + -3909*Csum.
- evaluation, reliable_auxiliary_minus_hybrid: 413*Ch + 43*Caccurate + -1193*Csum.
- all, hybrid_minus_linear_q: 181*Ch + -33*Caccurate + -3169*Csum.
- all, reliable_auxiliary_minus_linear_q: 704*Ch + 20*Caccurate + -4668*Csum.
- all, reliable_auxiliary_minus_hybrid: 523*Ch + 53*Caccurate + -1499*Csum.

## Limits

- Prospective successful-path SUM schedule; no observed native collective count or time.
- Same macro-operation packing as old ledger; no cross-solve/residual/branch batching or global optimality claim.
- Guard order must be retained before using packed results; distributed failure/finite/positivity consensus is unqualified and unpriced.
- SpMV communication, barriers, vector operations, history traffic and dynamic memory costs are outside the phase count.
- Native reassociation can alter accepted trajectories, so these saved host counts cannot transfer automatically to a native solver.
- No 192-row timing extrapolation, solver rerun, endpoint requalification or speedup claim.
- Csum is a simplifying equal-cost-per-packed-phase symbol. Width-resolved costs are provided; no physical calibration is assumed.

The reliable auxiliary method trades more H products for fewer phases. No overall winner follows without matched costs and native endpoint qualification. Existing linear/hybrid ledger outputs were read, not rerun. No scientific arrays or solver operations were read or executed.
