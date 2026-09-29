# Experiment 017 Rectilinear Primary-Sham Theorem

Date: 2026-07-27  
Status: geometry theorem and disposition; not executable-device evidence

## Result

For every registered rectilinear member with positive integers
`(a,b,c)`, fix

- consumer `t = (0,0)`,
- role-0 source `s0 = (a,c)`,
- role-1 source `s1 = (a+b,c)`, and
- incumbent shortest paths
  `I0 = N^c W^a` and `I1 = N^c W^(a+b)`.

Among shortest monotone alternatives from the same sources to the same
consumer, a sham with directed edge-overlap signature

`(|I0∩I1|, |A0∩I1|, |I0∩A1|, |A0∩A1|) = (a,0,0,a)`

exists if and only if `c >= 2`.

Consequently:

- all112: 70 feasible and 42 infeasible;
- confirmatory core36: 24 feasible and 12 infeasible; and
- the infeasible members are exactly the members with `c = 1`.

This is an outcome-free finite-geometry result. No optimizer outcome is
used to select a sham.

## Canonical construction for `c >= 2`

Keep role 1 in its existing pruned-xy shape:

`A1 = W^(a+b) N^c`.

Define

`r = 0` when `a = 1`, otherwise `r = max(1, a-c+1)`,

and `k = a-r`. Select

`A0 = W^r N^(c-k) W^k N^k`.

For `c >= 2`, this gives `0 <= r <= a-1`, `1 <= k <= c-1`,
and `r+k=a`. The common `A0/A1` edges are exactly the first `r`
top-row west edges of `A0` and its final `k` north edges. Their count is
therefore `r+k=a`. The two mixed intersections are empty, while the
incumbent intersection has `a` edges.

The canonical selector is structural:

1. prefer preservation of the shared source-local/transit edge;
2. then preserve the terminal-as-transit relation;
3. then maximize matches to existing pruned-xy shapes;
4. then minimize total turns; and
5. finally use a deterministic step-word ordering.

It never reads optimizer scores, schedules, cycle counts, or scientific
outcomes.

## Why `c = 1` is impossible at fixed endpoints

Mixed-zero overlap forbids either alternative from using an incumbent
bottom-row west edge. With only two active rows, the alternatives are
therefore forced to be

`A0 = W^a N` and `A1 = W^(a+b) N`.

They share `a` top-row west edges and their final north edge, for forced
overlap `a+1`, not `a`. Thus no fixed-endpoint, shortest-monotone sham
with the target signature exists when `c=1`.

A same-mesh endpoint relocation can make 41 of the 42 `c=1` members
geometrically solvable, but changes role-1 direction counts from
`(a+b)W + N` to `(a+b-1)W + 2N`. Those cases are sensitivity controls,
not direction-matched primary shams. The smallest `(1,1,1)` member has
no solution even in an exhaustive 3-by-3 endpoint search under the
registered hop and source-distance constraints.

## Nuisance ledger

The canonical feasible shams preserve exactly:

- mesh dimensions `(a+b+1, 2c+1)`;
- source and consumer endpoints;
- source separation `b`;
- endpoint grid degrees `(2,4,3)` for consumer, role 0, and role 1;
- per-role hop totals `a+c` and `a+b+c`;
- per-role direction counts;
- `D = 2a+b+2c`, `R = a+b+c`, `H = pD`, and `T = p(D-2)`; and
- terminal-as-transit state labels.

They intentionally change the alternative/alternative overlap from
`a+c` to `a`. Accordingly, the alternative-pair union grows by `c`.
Turn counts and some role-0 boundary-edge counts also differ and must
remain explicit covariates. The construction is therefore an
overlap-preserving primary sham, not a claim that every nuisance is matched.

The shared source-local/transit outgoing edge is preserved for all
`a >= 2` feasible members: 40/70 in all112 and 16/24 in core36. It is
necessarily unmatched for `a=1`: both mixed-zero alternatives already
share the forced final north edge, so sharing a source edge would exceed
the target overlap of one.

## Production-family disposition

The selected `A1` has the current pruned-xy shape for all 70 feasible
members. The selected `A0` has the current static priced shape exactly
when `a=2`, covering 20/70 feasible all112 members and 8/24 feasible
core36 members. These are geometric shape annotations only; the outcome-free
search does not import the production candidate generator and explicitly
marks production presence as unverified.

Therefore the primary overlap-preserving control domain is `c >= 2`, with
the closed-form role-0 path above still requiring an explicit,
outcome-independent production geometry family. The `c=1` stratum should be
excluded from the fixed-endpoint primary-sham comparison and reported
separately as a prespecified sensitivity/negative-feasibility stratum. The
within-main capacity intervention can continue to use the full registered
family.

## Immediate gate

This theorem establishes a coherent geometry control, not an executable
control or a performance result. Before the sham can support an
experimental claim:

1. implement the closed-form role-0 family without outcome-dependent
   routing;
2. verify exact path words, overlaps, endpoints, and nuisance fields
   over all112 and core36;
3. lower and compile main and sham kernels on the same SDK/toolchain;
4. run paired, randomized Fabric Simulator measurements with isolation
   checks and identical measurement wrappers; and
5. treat physical WSE-3 behavior as unverified unless the same protocol
   is later run on hardware.
