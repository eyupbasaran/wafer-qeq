# Two-update cold projected-PCG pilot: mathematical contract

This is a prospective, checkpoint-deferred pilot. It does not implement the
accepted-endpoint gate or establish convergence. It follows the FP32 primitive
sequence in `linear_q_v1/candidate/core.py`, with the explicit pilot boundaries
below. It changes neither frozen source nor old evidence.

## Decisions that must appear in the implementation

- Use the qualified seed0 symmetric permutation, `new_to_old[new] = old`.
  Permute chi, B and w consistently; B and w must have identical positive FP32
  bits. Keep the represented matrix and coefficients unchanged.
- Set q to positive zero. Initialize r = -P(P(chi)) analytically. For a zero
  charge and finite H, the omitted initial Hq is zero mathematically. This is
  an explicit deferred-checkpoint initialization, not execution of the original
  paid Kahan checkpoint, and does not imply signed-zero trajectory equivalence.
- Run at most two completed q/r updates and exactly two ordinary H calls only
  on the successful non-candidate path. Form beta and the next search candidate
  after update 1 only. Do not compute an unused third direction after update 2.
- An early recursive eta <= FP32(5e-7) requests a real checkpoint. Return a
  controlled `NEEDS_CHECKPOINT` pilot status instead of declaring acceptance or
  silently continuing across the sealed first-accept decision. The same reason
  can accompany update-2 completion. A zero initial residual is diagnostic;
  it is not a paid-checkpoint pass.
- Preserve both p^T Hp > 0 and p^T P(Hp) > 0 tests. The latter is the alpha
  denominator. Positive curvature in two observed directions is not an SPD
  proof for the whole matrix.

## Primitive definitions and recurrence

All vector multiplications, additions and subtractions below are separate FP32
operations; do not contract an update into FMA. Let S be the authenticated native
reduction, D native FP32 division and Q native FP32 square root. For N=3000,
N is exactly representable. A projection pass is

`P(v) = sub32(v, D(S(v), FP32(N)))`.

Each PE contributes `add32(add32(t[0], t[1]), t[2])`; a dot forms its three
products with `mul32` first. The inter-PE association is the actual SDK ADD
collective on the 40x25 rectangle. A host `np.sum` is not that association.
Capture the collective's scalar bits; qualify/replay its association separately.

Initialization:

1. `r0 = neg32(P(P(chi)))`; `den2 = S(mul32(r0,r0))`; `den = Q(den2)`.
2. `d = S(w)`.
3. `y0 = mul32(B,r0)`; `c0 = D(S(y0),d)`;
   `z0 = sub32(y0,mul32(w,c0))`; `rho0 = S(mul32(r0,z0))`.
4. `p_candidate = z0`, `rho = rho0`, `q = +0`, `r = r0`.

For update k=1,2:

1. `p = P(P(p_candidate))`; retain this actual p before the H launch.
2. `hp = H_ordinary(p)`; retain hp paired to this p and H nonce.
3. `php = S(mul32(p,hp))`; check finite and strictly positive.
4. `v = P(hp)`; `pv = S(mul32(p,v))`; check finite and strictly positive.
5. `alpha = D(rho,pv)`;
   `q = add32(q,mul32(alpha,p))`;
   `r = P(P(sub32(r,mul32(alpha,v))))`.
6. Retain the completed q/r; `norm2 = S(mul32(r,r))`;
   `norm = Q(norm2)`; `eta = D(norm,den)`.
7. If a real checkpoint is requested, terminate as described above. If k=2,
   terminate at the pilot boundary. Otherwise:
   `y = mul32(B,r)`; `c = D(S(y),d)`;
   `z = sub32(y,mul32(w,c))`; `newrho = S(mul32(r,z))`;
   `beta = D(newrho,rho)`;
   `p_candidate = add32(z,mul32(beta,p))`; `rho = newrho`.

## Fixed non-error scalar schedule

The following are SUM results, not additional diagnostic/guard collectives.

| Slot | SUM operands | Consumer |
| --- | --- | --- |
| 0, 1 | chi, first projected chi | initial two projection means |
| 2 | r0*r0 | initial square root / denominator |
| 3 | w | constrained-Jacobi denominator d |
| 4 | B*r0 | c0 |
| 5 | r0*z0 | rho0 |
| 6, 7 | first search candidate, first projected candidate | p1 means |
| 8 | p1*Hp1 | first unprojected curvature guard |
| 9 | Hp1 | v1 mean |
| 10 | p1*v1 | alpha1 denominator |
| 11, 12 | updated r1, first projected r1 | r1 means |
| 13 | r1*r1 | norm1, eta1 |
| 14 | B*r1 | c1 |
| 15 | r1*z1 | rho1, beta1 |
| 16, 17 | second search candidate, first projected candidate | p2 means |
| 18 | p2*Hp2 | second unprojected curvature guard |
| 19 | Hp2 | v2 mean |
| 20 | p2*v2 | alpha2 denominator |
| 21, 22 | updated r2, first projected r2 | r2 means |
| 23 | r2*r2 | norm2, eta2 |

Successful counts: **24 mathematical SUM calls, 19 divisions, 3 square roots,
2 constrained-Jacobi actions, 2 ordinary H calls, 2 q/r updates, 1 beta**.
Division result order is `mean_chi_1, mean_chi_2, c0, mean_p1_1,
mean_p1_2, mean_hp1, alpha1, mean_r1_1, mean_r1_2, eta1, c1, beta1,
mean_p2_1, mean_p2_2, mean_hp2, alpha2, mean_r2_1, mean_r2_2, eta2`.
Control, finite-error and H-wrapper collectives are additional paid work.

## Branches and common error handling

- Validate finite source H/chi/B/w, positive B and exact w=B bits before launch.
- Setup requires finite d>0, finite nonnegative den2 and finite den. If den=0,
  distinguish an all-zero r0 from a nonzero residual whose norm underflowed.
  Neither branch executes a division by den or returns solver acceptance.
- Every preconditioner requires finite y/c/z and finite rho>0. Every H requires
  finite input and output; both curvature quantities must be finite and >0.
- The square-root operand must be finite and >=0. Every recorded division has
  finite inputs, a valid nonzero denominator and finite output. Preserve the
  core's strict rho/curvature guards; do not replace them with an epsilon.
- q/r/p candidate and projected vectors require a global finite check. A finite
  global scalar does not prove all vector entries are finite. No PE may exit
  locally while other PEs wait in a collective or H protocol.
- One implementation option is a second SUM lane carrying a local 0/1 failure
  count: replace a failed local numeric contribution with zero, then sum the
  failure lane. Counts <=1000 are exact FP32 integers. This requires an explicit
  common terminal branch after callback, and a guard after each second p
  projection before H. It does not remove the need to retain error provenance.
- Termination commits only completed snapshots. There must be one globally
  synchronized terminal disposition and no error state reported as success.

## What the independent audit can prove

Retain the two actual p/Hp pairs and two completed q/r pairs, with their epochs.
With chi/B/w and all scalar results, r0, z0/z1, v1/v2 and projection intermediates
can be reconstructed; they need not all occupy separate full-vector histories.
Retain raw division/sqrt operand and result bits (or lossless references to
already retained operands), reduction-result bits, and the phase IDs. Keep
local/vector finite flags and the global terminal status.

1. Authenticate input coefficients, permutation, compiled source, ownership,
   source vector bits, complete transfers, epoch counts and common termination.
2. Inverse-permute each captured p and Hp to original coordinates. For each p,
   recompute exact dyadic row sums and exact absolute-product sums. The old chi
   oracle cannot be reused. Reject nonfinite/nonzero-subnormal inputs or outputs,
   an input common quantum below 2^-126, a product grid below 2^-126, or failure
   of the strict enlarged absolute-sum overflow bound. Only then apply unchanged
   `|Hp-exact(Hp)| <= 117/(2^24-117) * sum_j |Hij*pj|`. Gamma117 also depends on
   preserving the qualified ordinary accumulation path. `dynamic_hp_audit.py`
   supplies a local-only numerical checker, not custody/protocol authentication.
3. Replay FP32 vector arithmetic using the observed native scalar results, and
   verify every scalar input comes from the prescribed state/previous scalar.
   Check the native reduction association or provide a separately justified
   reduction bound. Using observed sums alone does not establish their accuracy.
4. SDK div/sqrt may differ from NumPy. Retain and report equation-error diagnostics;
   do not invent a universal ULP threshold or claim correct rounding. Until a
   reviewed scalar accuracy contract or accepted endpoint exists, a successful
   pilot establishes H reentry and trace-consistent native recurrence execution,
   not a full numerical solver qualification.
5. Report true projected residual and neutrality diagnostically using the prior
   represented-system definitions. Do not use a two-update quality improvement
   as a stopping certificate or compare iteration count to host first crossing.

## Focused local tests before a VM launch

Test phase/count ordering, zero RHS, nonzero r with a zero norm, nonfinite local
input and arithmetic, nonpositive d/rho/curvatures, early checkpoint request,
scalar operand tampering, FMA-vs-separate-update cases, one corrupted output bit,
wrong permutation direction, duplicate H epoch and incomplete snapshot commit.
Dynamic-Hp tests must cover exact zero rows, cancellation, signed zero, invalid
CSR, nonzero subnormals, unsupported product grids and strict overflow rejection.
No test should modify a threshold after observing the real pilot output.
