# Milestone 2: cold batched auxiliary policy

Source-only design. Milestone 1 is the paired operator preview manifest
`56f3990ba8a01930acd1bc97befa6bf499a042ce8cfa703c5f232f35aaa57d71`.
The policy reference is the retained independently audited auxiliary kernel
`9d08a243cec694b8a520a2d8fdcd93d7dbabbe15d12a75dfb7f05b88d9316531`.
No new trajectory, compiler, SDK or remote operation is included.

## Fixed policy and permitted scheduling change

The first native comparator is cold-only, complete CHO105, original atom order.
Both auxiliary initial vectors are positive zero, equivalent to the retained
zero histories. Initial positive-zero H products are elided. Each RHS has its
own cumulative 400-update budget and initial eta target 1e-6. Corrections start
from positive zero and target rho <= 0.01 times their independently computed
fresh rho. At most eight correction rounds are allowed. Jacobi z=B*r, bnorm,
eta and the terminal preconditioner remain paid; an unused terminal beta/d
update is elided as in the retained policy. An inactive lane is frozen.

Only independent operations are interleaved: s and t H products share a matrix
traversal and gather, and their same-purpose scalar values share a four-word
guarded SUM. Their dot/product/add associations stay independent. Native
division/sqrt may yield a different trajectory from the host, so no observed
49/51/55 iteration count or three-check path is a source constant.

## State graph

```
one cold start
  -> startup census/error guard
  -> P2(chi), norm(-P2 chi): fixed final-charge denominator
  -> INIT(s,t): x=0; rhs=(-chi,-1); r=rhs; z=B*r; d=z
       -> paired SUM(rhs.rhs), sqrt bnorm
       -> paired SUM(r.z), rho and eta; freeze lanes already at target
       -> while either lane active:
            ordinary paired/single H(d), active mask fixed for this traversal
            -> paired SUM(d.Hd), independent alpha
            -> each active x+=alpha*d; r-=alpha*Hd; z=B*r
            -> paired SUM(r.z), independent eta / correction target / cap
            -> freeze terminal lanes; otherwise independent beta,d=z+beta*d
       -> commit x as initial s,t OR add delta x to the corresponding bases
  -> paired SUM(s,t), u=sum(s)/sum(t), qraw=s-u*t
  -> P2(qraw) -> accurate single H(q) -> g=Hq+chi -> P2(g)
  -> norm(-g)/den; sum(q); L1(q); xi=abs(sum(q))/L1(q)
  -> fixed charge gate: eta<=5e-7 AND xi<=2^-24
       accepted -> terminal accepted candidate
       else both budgets exhausted -> terminal BOTH_UPDATE_CAP
       else eight correction rounds paid -> terminal ROUND_CAP
       else both auxiliary bit patterns unchanged -> terminal STAGNATION
       else accurate paired/single H(s,t) for RHSs with remaining budget
            -> r_fresh=rhs-Hx; z=B*r_fresh; paired SUM(r_fresh.z)
            -> exact-zero lanes skip corrections; others target=.01*rho_fresh
            -> correction INIT with zero x and fresh rhs; return to PCG loop
```

Every paid charge check precedes cap/round/stagnation decisions. Exact-zero
fresh residuals and exhausted lanes remain distinct dispositions. A source
error becomes a separate terminal error after collective consensus; it never
counts as ordinary nonacceptance or an accepted endpoint.

The distributed bitwise-unchanged test requires a native consensus not present
in the shared-memory host event count. Store each PE's changed flag at commit;
send it in unused scientific lane 1 of the next first q-projection SUM. This
leaves the q SUM association unchanged and adds one guard/diagnostic value per
correction round without another collective phase. Interpret it explicitly in
the native ledger. Do not infer global unchanged state from the root's three
rows. The initial check has changed=true so stagnation cannot preempt it.

## Work census

Let G be the number of nonempty initial/correction PCG groups, W the sum of
maximum lane updates within each group, F the number of nonempty fresh-residual
groups, C the number of paid charge checks, U_s/U_t the lane updates, and A the
total useful accurate auxiliary residual products. Then:

- ordinary traversals = W; ordinary useful products = U_s+U_t;
- accurate traversals = F+C; accurate useful products = A+C;
- total H traversals T=W+F+C; each retains three H guard collectives;
- scientific paired SUM phases = 3+2G+2W+F+8C;
- native startup adds one guarded SUM; final consensus adds one MAX;
- total native collectives = scientific paired SUM phases + 3T + 2.

These formulas assume the clean completed source path. Invalid/error paths
retain actual counts and are not forced into the successful formula. The
unchanged-bit consensus occupies an otherwise unused value lane, not an extra
phase. Other zero/guard/error work must be counted explicitly if implementation
introduces it. SUM value counts and collective invocation counts are different.

For the retained frame0 trace only, G=3,W=55,F=2,C=3,T=60. This predicts 145
scientific phases and 327 native collective invocations under this proposed
guard structure, while all 113 useful H products remain. The decomposition is
146 solver ADD calls (145 scientific plus startup), 120 H-protocol ADD calls,
60 H-protocol MAX calls and one final MAX. This is a schedule calculation,
not a native trajectory or cycle prediction.

For consistent accounting, the accepted projected ABI6 raw `pilot SUM=298`
already includes startup but excludes all three internal H guard collectives
and final MAX. With 53 H products its total is 298+159+1=458 collectives. ABI5
has 580+159+1=740. Comparing auxiliary total327 directly with pilot-only298
would be incorrect. None of these count ratios establishes a cycle ratio.

Lane convergence/target/cap choices depend on broadcast scalars and identical
per-lane update counters. Local numerical faults set the error lane and do not
independently select a mathematical branch. H MAX/READY verifies active-mask
agreement before the variable-width gather. The four-word SUM's census/error
fields do not independently authenticate a phase ID; uniform state-machine
invocation is an explicit invariant, as in the retained SDK callback scheme.
Tests and eventual all-PE counters must cover it. A divergent control path or
missing callback is failure, not evidence that a census of35 proves scheduling.

## Memory and milestone limits

Live local arrays are two-lane x/base/r/z/d/Hd/rhs (42 floats), charge/gradient/
raw-Hq and qraw snapshots, two-lane scalar recurrence state, counters and final
capture. The paired global replica is 210 floats total. Keep a single matrix,
the same route/queue engine, and the width1 fast path. No second sparse matrix
is needed. Exact compiler code/DSR/task-table footprint is unknown; the paired
component fitting would not establish full solver fit.

Before candidate freeze: use a host state machine on toy SPD inputs and replay
the already audited saved event groups without solving them again; test unequal
convergence, exact zero, per-lane caps, correction freeze/commit, accepted/cap/
round/stagnation/error precedence and every useful-product count. The native
terminal auditor must independently check q against represented-H32 FP64
reference and retain the source-H64 diagnostic separately. Final raw-Hq and
captured projection means support conditional checkpoint replay only; terminal
capture cannot prove every preceding recurrence/division. No full-trace claim.
