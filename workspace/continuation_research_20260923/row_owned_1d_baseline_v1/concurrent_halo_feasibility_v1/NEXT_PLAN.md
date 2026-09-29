# Prospective fixed mapping and bitset feasibility screen

**Status: design only, awaiting root review. No new production ordering or schedule has been constructed.** One bounded host operation, maximum 120 s, exclusive output, no retries, no solver/H-product evaluation, no SDK. Source and tiny tests must be reviewed before that operation. Report every fixed case, including failures; no best-seed/periodic-seam tuning.

## Exactly four predetermined mappings

All refer to original coordinates of the SAME authenticated frame997 H32 and geometry identified in RESULT_REVIEW.md. In each, `p[new]=old`, `inverse[p]=arange(3000)`, `H_new=H_original[p,:][:,p]`, and each PE owns exactly three consecutive new rows. Physical placement is owner `(x,y)=(owner%40,owner//40)`.

1. **Current random control:** the exact stored PCG64 seed0 archive, not a newly selected random seed. Its saved action-table census is the reference; reproduce structural identities and also apply the proposed bitset census.
2. **Original atom order:** p=arange(3000), no assertion that consecutive IDs are spatial neighbors or complete molecules.
3. **RCM:** SciPy `reverse_cuthill_mckee` with `symmetric_mode=True` on the canonical boolean structure including its diagonal. Record SciPy version, exact permutation and inverse; no alternative start vertex, reversal choice or subsequent tuning.
4. **Fixed balanced geometric recursive bisection:** wrap the authenticated positions into the fixed source box; do not optimize the periodic seam. Recursively split the physical mesh rectangle along its longer PE dimension (x on a tie). Split the atom list along the largest current fractional-coordinate span (x, then y, then z on a tie), using coordinate then original atom ID as total sort key. Give the low child exactly three times its number of PEs; continue until every leaf has three atoms, ordered by atom ID. The wrapped geometry determines the partition, never measured communication, nnz balance or output quality. Keep periodic matrix edges; the mesh is NOT treated as a torus.

RCM/geometry can reduce local neighbor unions, but they can increase three-row CSR capacity or generate long periodic boundary routes. These are baseline orderings, not new partitioning algorithms.

## Matrix and arithmetic equivalence

Authenticate all original H32, geometry, validation, permutation, current candidate and compiled-memory identities prospectively. Require symmetry, canonical CSR, 3000 rows and 1,259,670 stored entries. For every mapping, invert the mapped row/column coordinates and compare all coefficient bits, column coordinates and row counts to the original represented matrix. Save raw hashes of CSR arrays, permutation/inverse and each padded per-PE initializer payload. No reassembly from distances or thresholding.

Compute `CAP=max(nnz for each owned three-row group)` independently for each mapping; **do not inherit 1310**. Explicit uniform CSR payload is `6*CAP + 16` B/PE (FP32 coefficients, u16 columns, four u32 row pointers), before alignment/extra code. Also report row/group nnz min/median/max and imbalance.

Sorting mapped CSR columns changes FP32 product accumulation order relative to current seed0. Algebraic equivalence is not bitwise product/solver equivalence. This screen evaluates structural feasibility only. Any later native candidate needs newly prospective independent product/endpoint checks; it may not inherit the seed0 bitwise oracle or accepted trajectory.

## One protocol, two encodings, honest memory accounting

Use exactly the current 39+24 local-stage neighbor schedule and its callback/DAG rules for all four mappings. Compare existing u16 action metadata with the bitset/rank design in RESULT_REVIEW.md; neither changes payload routing or adds global barriers. Test masks, counts, compact-rank/scatter equivalence and stale/empty/reset cases on tiny inputs first. Incoming union must equal local OR downstream, and outgoing masks must be subsets. Preserve header/count/epoch agreement and all four packet-buffer lifetimes.

Report for RHS1 and RHS2 separately:

- Actual compact slots, local and downstream union density, empty/full source-row packets, payload/header/total link words, message counts and unchanged 63 local stages.
- Per-PE persistent/transient masks, rank/count tables, values, arrival bitmap, row buffer, four packets and control-state budget; no hidden global-ID table or per-transit action table in the bitset variant.
- Counts of membership positions scanned, payload words packed/scattered and abstract DAG dependencies; none are cycles.
- Candidate CAP and complete padded CSR bytes. Retain the maximum known non-CSR/non-global-vector full3000 linked allocation as a conservative bookkeeping base, replace both CSR and vector/exchange payloads, and show per-PE headroom. Do not silently associate old per-owner code sizes with a newly permuted owner.
- Future code/DSR descriptors/tasks/alignment/stack delta remains unknown. Explicitly expose current linked text/task sizes and at least 4 KiB prospective reserve sensitivity, not only an optimistic payload fit. The one-RHS full3000 code cannot qualify the larger two-RHS auxiliary solver; its extra live vectors/control/text are separately unknown.

The baseline is qualified exact-allgather plus DSD zero fill, with the SAME represented matrix and same chosen mapping, not the old scalar-fill code. Do not compare new mapped structural counts to 2D kernel cycles or present a link-word fraction as whole-H speedup.

## Advance/stop rule proposed before outcomes

This screen is worth one bounded construction because the current random mapping demonstrably optimized a different problem. For a native follow-up, propose requiring at least one nonrandom case to cut total link words by **25% or more for both RHS widths**, to have no one-RHS PE exceed 48,128 B under the conservative CSR-inclusive proxy plus an additional 4 KiB code reserve, and to pass exact coordinate/mask/DAG checks. These are prospective engineering admission criteria, not a performance or publication threshold. Root may revise them before source/plan freeze, not after outcomes.

If all fixed cases remain union-saturated or the memory saving vanishes after CSR/code accounting, stop this particular halo design. If only memory improves, report memory feasibility only, not speed. If it passes, the next obligation is a small source/native protocol qualification and measured compiled fit, then matched full-operator timing—not another unrestricted ordering sweep.

No novelty is attributed to permutations, RCM, geometric bisection, bitset rank or communication-volume models. Relevant established baselines include the SDK hypersparse load-balancing example, Catalyurek/Aykanat's hypergraph formulation, medium-grain SpMV partitioning and nested-dissection approaches. The potentially research-level question remains whether an actually compiled, recurrent, resource-bounded selector improves accepted solves over strong existing mappings; this host screen cannot answer that.
