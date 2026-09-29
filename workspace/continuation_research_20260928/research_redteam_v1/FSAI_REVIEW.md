# FSAI: GO for one fixed local falsifier, NO-GO for native promotion yet

28 September2026. Review only: no new factor construction, solver, compiler,
simulator or remote operation. Searches of retained September10--26 plans and
results found SAI/FSAI literature mentions but no executed SAI/FSAI candidate.
The tested nonoverlapping block-Jacobi and spectral corrections do not evaluate
this mechanism. This finding is limited to the searched project records.

## One concrete hypothesis

A fixed degree-bounded factorized approximate inverse can remove enough
short-range coupling to reduce accepted QEq work while keeping BOTH factor and
transpose applications within PE storage and communication limits. It is an
established preconditioner, not a proposed new numerical algorithm.

For a first inexpensive screen, use only the complete frame997 H32 matrix.
Choose the existing fixed geometric order; do not optimize the permutation.
For each row select its31strongest normalized off-diagonal couplings
`abs(Hij)/sqrt(Hii*Hjj)` among existing nonzeros, with atom-ID ties. Keep an
undirected edge only when selection is mutual. This is an algebraic-locality
pattern motivated by near interactions, not a claim of exact nearest distance.
Use this ONE fixed pattern; no adaptive fill or threshold search.

Mutual selection ensures degree<=31. For row i of a lower-triangular G, let
S_i contain i and its lower-ordered retained neighbors. Solve
`H[S_i,S_i] y_i = e_i` and set `G[i,S_i] = y_i/sqrt(y_i[i])`.
Reject local factorization failure, nonpositive normalization, nonfinite
values or nonpositive diagonal after casting. Do not shift the physical H or
silently change the pattern to rescue a failure. G is lower triangular with
nonzero diagonal; consequently `M=G^T G` is SPD as a real matrix. That fact
does not certify rounded native preconditioner applications or full H's SPD.

Generalize the current constrained inverse correctly:

`w=M*1`, `d=1^T*w`, `y=M*r`, `z=y-w*(1^T*y)/d`.

Pay TWO sparse products per preconditioner action, plus TWO to form w and the
associated sums/setup. This is not a diagonal B replacement compatible with
the current `B=w` upload assertion. Preserve the appropriate constrained-PCG
recurrence and independent original-H endpoint criteria.

## Capacity and cost are the real hypothesis

For three whole rows per PE, both G and G^T have at most32entries per row.
Separate uniform CSR arrays need at most1168B/PE:192value/index pairs at6B
each plus two four-entry u16row-pointer arrays. Better, their COMBINED count
per physical row is degree+2<=33, because each off-diagonal edge occurs in
only one factor direction at that row. One combined allocation therefore
needs at most99pairs plus8u16pointers, or610B/PE. These are exact prospective
array bounds, not linked memory measurements. Buffers, w, code, alignment,
dynamic stack and transport metadata are extra.

The retained dense resident maximum46000B leaves2128B below the48128B reserved
static limit. The610B layout would leave1518B before those extra costs. This
does not prove fit. The accurate SDK standalone bridge is46272B and its full
resident integration was not already qualified by that fact. Require all-PE
compiled fit; do not infer an SDK capacity disadvantage from failed old code.

In the retained dense operator, distribution alone costs185476root cycles per
H, versus192991row cycles. Two extra full distributions would already cost
about370952cycles per preconditioner action in that observed implementation,
before factor arithmetic. This is a cautionary scenario, not an FSAI timing
prediction. Reusing the H halo PLAN does not reuse its values: r and G*r are
different vectors. A factor-specific sparse exchange needs separate measured
admission. Lower factor NNZ cannot be treated as proportionally lower latency.

Charge `2*preconditioner_actions + 2` factor products, setup/local factorizations,
input conversion/upload and all checks. Count true-residual H diagnostics
separately if using an optimistic FP64 screen. An H-only<=12result is necessary
for the proposed short native regime, not sufficient after these extra costs.

## Fixed decision experiment, if root authorizes

First compare this one FSAI pattern against constrained Jacobi in an unchanged
cold FP64 projected screen, using H32/chi32 promoted exactly and withheld
reference charges. Keep true-residual online5e-7 and independent residual/charge
1e-6, neutrality2^-24. Also report a predeclared warm case only if its own-history
bootstrap is paid. A successful optimistic result still needs FP32/native work.

Reject this candidate if local factorization/endpoint fails, if it cannot
approach the small-H regime, or if even a favorable cost scenario cannot cover
two factor products per preconditioning action. Do not sweep31to63or127after
seeing a miss. A weaker but valid reduction can strengthen the baseline without
justifying native work tonight.

If it passes strongly, freeze the997factor and reuse it unchanged over the
real subsequent frames, with no future-matrix information and all construction
cost charged. Reuse preserves SPD of the fixed M but not its effectiveness.
Report the entire paid sequence, no free bootstrapping or amortization beyond
observed reuse. A final advantage must beat an equally optimized selective-
accuracy SDK-based solver, not our slower dense all-compensated arm alone.

## Novelty limits from primary work

- [Kolotilina and Yeremin](https://epubs.siam.org/doi/10.1137/0614004)
  already establish parallel FSAI construction. Sparse factors and two-product
  applications are established techniques.
- [O'Hearn et al., ICS2019](https://par.nsf.gov/servlets/purl/10110353)
  already combine QEq, pipelined CG and a sparse approximate-inverse scheme.
  The indexed primary-paper excerpt describes independent least-squares
  construction and an extra SpMV per SAI application. Direct PDF retrieval was
  unavailable in this check; do not claim a full reread. Their SISC paper also
  evaluates [construction plus solve cost](https://epubs.siam.org/doi/10.1137/18M1224684).
- [Laut et al., HPDC2024](https://upcommons.upc.edu/bitstream/2117/419540/1/GFSAI___HPDC24___Camera_Ready.pdf)
  already design GPU-aware FSAI patterns for locality/coalescence and evaluate
  full solver time across47matrices. Architecture-aware pattern selection alone
  is therefore not new. Our possible distinction would have to be demonstrated
  mesh communication and strict per-PE factor/transpose capacity, with accepted
  solve costs and reusable setup, not merely a Cerebras port.

Conclusion: this is scientifically credible enough for ONE cheap local screen.
There is presently no evidence it reduces40updates to below12H, fits natively,
beats the strong control, or provides a publishable result.
