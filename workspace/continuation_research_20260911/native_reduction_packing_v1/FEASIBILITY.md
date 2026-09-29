# Native cost preparation: reduction packing gate

**Status update, 11 September 2026:** the disk blocker was resolved by the user's
explicitly approved removal of two archived remote stream copies. The new
primitive was subsequently implemented, compiled and simulated once. Independent
saved-output replay passed: scalar10,654 versus packed7,665 instrumented cycles,
28.0552% lower, with exact output equality. See RESULT.md for evidence and limits.
The following sections preserve the earlier preparation findings; their
not-implemented/disk-blocked statements describe that earlier state.

11 September 2026. Source review and one read-only VM inventory are complete. No new compiler, simulator, scientific-array operation, remote write, cleanup or shutdown occurred. This directory does not contain an implemented/qualified native candidate yet.

## What the existing native path actually implements

The preserved native192 compensated implementation uses an 8-by-8 PE grid. PE (x,y) stores matrix rows 24y through 24y+23 and columns 24x through 24x+23. Native input ownership starts at global entry 24x+3y, whereas final row-output ownership starts at 24y+3x. Its wrapper therefore pays a transpose between PE (x,y) and PE (y,x).

Products enter separate north/south streams. Neumaier compensation covers each directional sum, the ordered local merge [sumN, correctionN, sumS, correctionS], and the owner's observed arrival-order accumulation. The merged partial is rounded to one FP32 word before horizontal transport. This is not canonical complete-row Kahan. The observed Neumaier cycles cannot substitute for the Kahan checkpoint cost in the qualified host solver.

The square transpose and fixed capacities are explicitly specialized to 192 rows and 8-by-8 PEs. They do not implement the general row-to-input permutation for the full-water 40-by-25 layout. Neither the static-image address ends nor the timing intervals establish full-water fit or latency. The previous 192-row source and evidence remain unchanged.

## Logical sums and actual synchronization

Source inspection identifies the following dependency-preserving packing candidates. They still require a native floating-point association qualification.

| Source operation | Potential common packet | Dependency that must remain |
|---|---|---|
| Auxiliary initialization | sum(b*b), r^T B r | Both local terms must exist before this packet |
| Auxiliary update | No packing of its two sequential dot products | d^T H d precedes the residual update and new r^T B r |
| Charge reconstruction | sum(s), sum(t) | Both auxiliary endpoints must have returned |
| Projected curvature | p^T H p, sum(Hp) | Form PHp only after its mean; p^T PHp then determines alpha |
| Constrained preconditioner | No packing of its two sequential sums | sum(Br) precedes z and r^T z |
| Final checkpoint statistics | sum(fresh*fresh), sum(q), sum(abs(q)) | The fresh projected residual must already exist |

The code uses p^T PHp in alpha. p^T Hp is the additional positivity guard. Removing p^T PHp or replacing it by p^T Hp would change the FP32 recurrence. Removing p^T Hp might save no collective phase if it shares a packet with sum(Hp).

An isolated checkpoint preserving the explicit two-pass projections has five possible reduction phases: first and second charge means; after Hq, first and second gradient means; then the final three-lane statistics packet. Hq is an intervening operator, not one of those five reductions. This excludes the SpMV transport, protocol barriers and error aggregation. The two mean passes cannot be collapsed because the second pass sums the rounded first-pass vector.

A straightforward ordinary projected iteration has nine dependency phases from available p/r/rho to the next direction. Combining the recursive residual norm with sum(Br) before knowing whether a checkpoint replaces r could reduce that depth, but adds speculative work and needs separate failure semantics. It is not a free relabeling of the current algorithm.

Thus the previously reported logical-sum reduction is not already a measured decrease in native collective calls. Both solver controls require the same competent packing treatment in a future fair comparison.

## Proposed smallest fresh simulator gate

Compare three scalar SUM calls with one three-lane SUM call in one 8-by-8 binary and the existing native resource context. Use identical resident, prospectively frozen per-PE residual-square, charge and absolute-charge contributions. Preserve the source/ownership contract and require exact per-lane results on all PEs, independent native reduction-order replay, poison/reset checks and repeated-mode checks.

Measure a matched same-root READY-to-DONE interval with a separately reported wrapper control. Do not subtract the wrapper to manufacture a pure kernel time. Requalify compiler resource allocation and the static image inventory; treat generated auxiliary ELFs through their separate structural-inventory rules, without claiming unverified loader semantics.

Before launch, freeze the source, fixture provenance, exact call order, output/clock semantics, package and current deadline. Prepare one bounded compile and one conditional simulator session in a fresh namespace. Correct and test the old launcher's unbounded timeout-reap branch rather than invoking the old launcher. Preserve all unsuccessful attempts.

This primitive gate can demonstrate legal packing and its cost on the small fixture. It cannot establish a complete accurate checkpoint, a 3000-atom accepted-solve latency, a new algorithm or a publication result. A complete native checkpoint and a reliable pure auxiliary competing solver remain separate requirements.

## Actual VM preflight and blocking condition

The one SSH process to ubuntu@13.48.56.68 returned normally in 1.125 seconds, exit 0, with no retry. The remote read-only inventory was captured at 2026-09-11T14:07:52.475062+00:00. UID 1000, hostname ip-172-31-47-234 and the preserved cs_python helper hash matched. The prospective namespace /home/ubuntu/qeq-reduction-packing-20260911-v1 was absent.

Available RAM was 15,594,868,736 bytes. Free disk was 1,017,683,968 bytes, below the retained minimum of 1,073,741,824 bytes (1 GiB). This is a failed disk-headroom check, not a connection failure or proof that a compile would consume that exact amount. The safety threshold was not lowered to permit a run. The large SDK image was inspected by type/size only; a later actual operation must still verify its full pinned hash.

The VM needs additional free space before the compile/simulator gate. Do not delete existing evidence or resize storage without user direction. Once space is available, complete the local implementation/tests/review and obtain a fresh read-only headroom measurement before launching. The current gate is not implemented or launched. No process from this preflight remains active.

Evidence: preflight-v1/{intent.json,stdout.txt,stderr.txt,inventory.json,result.json}. Reference source: continuation_research_20260910/native192_compensated_v1 and its independently audited RESULT.md; algorithm dependencies: linear_q_v1/candidate/core.py and source_dual_history_v1/kernel.py. These files were read, not modified.
