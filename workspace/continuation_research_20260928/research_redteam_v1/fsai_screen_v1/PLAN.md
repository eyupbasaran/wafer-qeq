# One fixed FSAI host falsifier

Prospective screen, 28 September 2026. Exactly one operation; no retries,
parameter sweeps, remote execution, compiler or native performance claim.
Internal allowance 150 seconds, outer local_once allowance 180 seconds, single
BLAS thread, at most 200 updates and 400 total H applications per arm.

Use the complete represented water3000 frame997 H32 and chi32, promoted exactly
to FP64. Load only the two permutation arrays from the frozen geometric input.
The geometric new-to-old row indices are the original atom-ID order (zero-based
identifiers; adding one does not change ties). No reference or saved solution is
read until BOTH arms terminate and their charges/traces are saved.

Compare cold projected PCG with (1) FP64 inverse-diagonal Jacobi and (2) ONE fixed
FSAI. In each row choose the 31 strongest normalized existing off-diagonal
couplings |Hij|/sqrt(Hii Hjj), with original atom-ID ties. Retain only mutual
choices. Orient the resulting graph using the existing geometric order; each
lower row pattern consists of its diagonal and retained lower neighbors.
Cholesky-solve H[Si,Si] yi=ei and set gi=yi/sqrt(yi[i]). Reject any local failure,
nonpositive normalization, nonfinite factor, or nonpositive FP32 cast diagonal.
No shift, ridge, changed ordering or rescue pattern. Save the graph, G and its
FP32 cast, both CSR counts, local-equation errors and setup wall time.

For M=G^T G, form w=M1 and d=1^T w. Apply C r=M r−w(1^T M r)/d. Both arms use the
same neutral-subspace PCG recurrence: r0=−P(Hq0+chi), z=C r, p=z; Hp=P H p;
alpha=(r^Tz)/(p^THp); q=P(q+alpha p); r=P(r−alpha Hp); z=C r;
beta=(rnew^Tznew)/(rold^Tzold); p=P(z+beta p). P subtracts the FP64 mean.
There are no periodic restarts, so this is an optimistic FP64 screen, not a
prediction of existing FP32/native recurrence. Reject nonpositive curvature or
rho and nonfinite values. Local principal Cholesky success and observed positive
curvatures DO NOT constitute a global or projected SPD certificate for H.

Compute a true projected Hq residual at initialization and every update. Stop
only when its norm / ||P chi|| <=5e-7. These H products are charged and recorded
separately from Hp; none is silently removed from the total. The necessary short-
native feasibility gate is <=12 TOTAL H applications, including these checks.
Also report Hp count for an explicitly optimistic future checkpoint-policy
discussion; it is not the gate or a performance result. Every actual FSAI
preconditioner action requires two factor products; startup w requires two more.
Record N_G = 2P+2, factor multiply counts, reduction calls and all setup wall time.

After both candidates terminate, load the pinned reference and audit original-
order endpoints: eta<=1e-6, max charge error<=1e-6, scaled neutrality<=2^-24.
Reference quality is independently rechecked. Failed/capped arms are preserved.
Save complete q/r/p/z/Hp histories and scalar recurrence traces. References
cannot seed the initial state, the pattern, the factor or stopping decisions.

Small deterministic tests precede real candidates in the SAME operation:
full-pattern FSAI normalization, symmetric constrained action and neutrality,
mutual-degree/tie behavior, and a small projected solve checked against its KKT
solution. These synthetic tests do not inspect the water reference. Sources,
plan and exact input identities are frozen before the single operation starts.

Rejection: bad factors, failed endpoints, missing <=12H regime or clearly
unfavorable extra-product cost means no native promotion tonight. Even a large
numerical win needs FP32 stability, compiled per-PE fit, charged transport/setup,
observed reuse and an equally optimized selective-accuracy SDK baseline.

Storage bound only: degree<=31 implies nnz(G)<=49,500 and two applications <=99,000
coefficient products. Combined G/G^T CSR for three whole rows/PE is <=610 bytes
for f32 values/u16 indices/pointers, before code, scratch, w and transport. Dense
full-vector distribution alone was185,476 cycles/H; two such distributions per
preconditioner action could already cost370,952 cycles. Do not infer cycles from
the low factor NNZ. FSAI, QEq+SAI and architecture-aware FSAI are established prior
art; this host screen does not establish novelty.
