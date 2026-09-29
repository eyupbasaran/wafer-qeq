# Post-Hq native checkpoint arithmetic qualification

11 September 2026. This fresh unit follows the qualified reliable auxiliary
control. Preserve all existing versions, evidence, reports and presentations.

## Question and scope

Can the native three-lane SUM implementation and FP32 scalar instructions
reproduce a specified post-Hq charge-checkpoint calculation on full 3000-entry
saved states? This is a component qualification, not a complete checkpoint,
matrix mapping, solver trajectory, or accepted-solve performance comparison.

Read all 267 existing checkpoints, including rejected ones: linear-q 120,
hybrid 87, reliable auxiliary 60; steps 997–1016. Follow their independently
accepted audit custody maps. No H application, new solve, trajectory, or reference
generation is allowed in this unit. Keep each saved post-projection q paired
with its exact saved canonical Kahan Hq. The device never receives expected
outputs or reference charges.

## Fixed scalar-test layout and association

Use 8x8 PEs, each with 47 contiguous slots, global index 47*(8*y+x)+j. Indices
below 3000 are valid. Only the final PE has 39 valid entries; eight padding slots
are positive zero and excluded from every local arithmetic/reduction operation.
This scalar-test ownership does not claim full-system matrix fit or its final
production geometry. Means divide by 3000, never 3008.

Local sums are explicitly separately rounded FP32 left folds from positive zero.
Use the unchanged common three-lane allreduce: each row seeds with x=7 then adds
x=0..6; the final root seeds with row 7 then adds rows 0..6. Preserve the actual
allreduce source, intermediate callback lifetimes, and packed lane order.

1. g0=RN32(Hq+chi). First SUM3 lanes are sum(g0), sum(chi), sum(q).
2. Divide the first two sums by FP32(3000), subtract separately to form g1,c1.
   Second SUM3 lanes are sum(g1), sum(c1), sum(abs(q)).
3. Divide/subtract again to form g2,c2. Third SUM3 lanes are sum(RN32(g2*g2)),
   sum(RN32(c2*c2)), positive zero.
4. num=sqrt(Sg2), den=sqrt(Sc2). eta=num/den, or num if den=0.
   xi=abs(sum(q))/sum(abs(q)), or zero for an exactly zero charge vector.
   Accept only finite/error-free eta<=FP32(5e-7) and xi<=FP32(2^-24).

Denominator setup is deliberately included in this isolated test. A real solver
can retain it per frame; do not count this test's repetition as intrinsic solver
cost. PRECHECK/READY/DONE protocol collectives remain separate from three math
collectives. Native division and sqrt syntax is established by local SDK examples;
their rounding is an open qualification question. Initially require exact bits
against independently correctly rounded operations. Preserve mismatches and stop
qualification, without silently adding ULP tolerances or reciprocal substitutions.

## Local preparation and conditional native operation

First reproduce all saved original scalar vectors, statistics and decisions
using their original NumPy association. Then compute the proposed association
while holding saved q/Hq fixed. Record each decision and first changes on the
stored schedule. Separately project saved q_before/qraw with the proposed SUM;
if its q bits differ, report requires-new-Hq. Never feed that changed q to saved
Hq, and do not claim a new dependent solver sequence from checkpoint replay.

One bounded host preparation (180 seconds outer, 170 inner) and one independent
saved arithmetic audit (same bounds) precede remote execution. Tiny synthetic
tests may precede these operations. Sampled RSS/output limits are at most 2 GiB;
no prescribed-data retry, tolerance sweep, or policy adjustment follows outcomes.

Prospectively select two native stress cases from the original saved metadata:
A is the accepted checkpoint minimizing abs(eta32-FP32(5e-7)); B is the rejected
checkpoint minimizing the same distance, evaluated as the exact FP64 difference
of these stored FP32 values. Ties use arm order linear, hybrid,
reliable, then frame and checkpoint index. Selection tests a decision boundary,
not average performance or representative workload frequency. The sole native
session calls A,B,A to test distinct inputs and a repeated reset. This sample
cannot establish native arithmetic on all 267 states.

Native dispatch requires original-adapter agreement, independent host arithmetic
agreement, unchanged shadow acceptance decisions, tiny tests, final source/ABI/
package review, and exclusive namespaces. One SSH to the existing authorized VM,
one compile, one conditional simulator session: compile180, runtime480, runner780,
transport1020, evidence90 seconds, using the reviewed bounded termination path.
Headroom and source identities are checked within that operation before compile.
No preliminary connection, automatic retry, cleanup, shutdown, or physical WSE run.
The root owns dispatch; agents perform local bounded implementation/review only.

Save all input echoes, masked projections, local/global packets, scalar inputs and
outputs, protocol counters, poison/reset observations and same-root timestamps.
Fresh ELF/resource checks replace any old fit claim. Compare exact native bits
independently and preserve failures. Component timing does not establish complete
checkpoint or full-QEq latency. If successful, integrate the remaining charge
projection/Hq boundary and requalify complete native solver paths before speed claims.
