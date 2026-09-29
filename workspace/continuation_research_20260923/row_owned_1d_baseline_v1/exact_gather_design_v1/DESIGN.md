# Exact-copy gather for the full-row 1D solver: source design only

This is an additive design, not a generated candidate, compiled program, execution, or performance result. The frozen ABI5 baseline is unchanged. The intended intervention replaces only `allreduce(3000, &global_q, ADD)` with the existing CHO batched row/column copy schedule. Full-row Neumaier arithmetic, matrix placement, scalar collectives, solver recurrence, stop rules, zero fill, validation and timing boundaries remain fixed.

## Source basis

The baseline is `full_source_v1/candidate-v1`, manifest SHA-256 `e2c84f93a717e5cc4bc9387668dee0431119504046d317900c2f2aa10947bdca`. Its kernel is `27a2293de455b5f502927634ae516ecf531663f13f7d119caa3d2c1b717d4734`; layout is `28df808f9fa738066ba59761d686c138e27941ae13116218af6294ed0d3160d1`.

The transport ancestor is `wafer-qeq/experiments/006_cho105_sparse_wse/pe_m3_dual_rhs_batching.csl` (`9b4340bcfec1b0a8721bdc814ca5153dc9528533d914c2e54e4579eef205a8d8`): stream retirement at lines 542–556, resident rejoin at 558–580, batched send/receive branches at 605/686, and stage progression at 748. Its routes come from `layout_m3_geometry_batching.csl` (`fe80227221b48834de01b39826a441c0ed5c00ae506f5d03f070d006e0a8af8c`) and the kernel's static configuration at 1801–1881. These sources are ancestors, not evidence that the new size/resource allocation works. The previous multirow port removed this exact path.

## Addressing and stage sequence

Owner `o=40*y+x` has three contiguous words at `global_q[3*o:3*o+3]`. Keep the existing 3,000-word zero fill and owner seeding, including canonicalization of both signed zeros to positive zero. Keep the existing final finite/normal checks and exact owner echo.

At horizontal stage `k=0..38`, the send stream sends east before west; the receive stream receives west before east. Each move contains three words:

| Move | Eligibility | Source/destination owner |
|---|---|---|
| Send east | `x<39` and `k<=x` | `40*y+x-k` |
| Send west | `x>0` and `x+k<40` | `40*y+x+k` |
| Receive west | `x>k` | `40*y+x-k-1` |
| Receive east | `x+k+1<40` | `40*y+x+k+1` |

After 39 local stages, every PE holds its physical row's 120 words. At vertical stage `k=0..23`, send south before north and receive north before south. Substitute `y/25` for `x/40` in the corresponding eligibility rules. Send south row `y-k`, send north row `y+k`, receive north row `y-k-1`, receive south row `y+k+1`. Each move contains the contiguous 120 words starting at `120*owner_row`.

Use plain `mem1d_dsd` descriptors with extents 3 and 120, rebound directly to the existing `global_q` buffer. Do not copy the ancestor's planar two-RHS stride, `mem4d`, XDSRs, scalar registers, or full-size dummy array. Address maxima and extents fit its signed 16-bit address arithmetic. This does not establish compiled fit.

The two streams may overlap. Within one stream, its completion callback launches its next direction. Only after both streams finish may the stage task advance. A PE may change axes before another PE; the inherited one-hop schedule and queue backpressure must be retained, without adding assumptions of a global per-stage barrier. The final DONE collective supplies the inter-call global ordering already used by the baseline.

## Resource allocation proposal

All assignments below are proposed, not compiler-qualified. Preserve the existing scalar collective's color 7, input queue 3, output queue 6, local tasks 8/9/22/23, and DSR index 1. A direct copy of the CHO numeric assignments conflicts with those queues and color.

| Resource | Proposed exact-copy allocation | Required exclusion/lifetime rule |
|---|---|---|
| Eight parity colors | Old `C0..C7` maps to `0,1,2,3,4,5,6,8` | Color 7 remains solely scalar collective |
| Input queues, west/east/south/north | `2,4,5,6` | Never initialize collective input queue 3 |
| Output queues, east/west/north/south | `2,3,4,5` | Never initialize collective output queue 6 |
| Send/receive/stage local tasks | `14,15,16` | Distinct from visible collective tasks |
| Asynchronous send | destination/src1 DSR 2; UT 2 | Retire before row-dot or pilot arithmetic |
| Asynchronous receive | destination/src1 DSR 3 | Retire before pilot arithmetic |
| Additional XDSR/SR | None | Contiguous descriptors only |

Preserve the ancestor's parity matching and boundary routes; only rename its eighth color from 7 to 8. The current row arithmetic uses destination/src0/src1 DSR 2. The pilot uses destination 2, src0 1, src1 3. These are real overlaps, resolved only by the existing phase ordering: completed READY collective, exact exchange, both streams retired, row arithmetic, DONE collective, then pilot callback. No arithmetic helper may run inside a live exchange stream. Do not reuse DSRs merely because the first direction finished.

The frozen kernel/layout expose no other user allocation of these proposed tasks/queues/colors. Their imported SDK memcpy reservations are not included as source files in the saved build (`out.json` has an empty color map). Old CHO comments saying memcpy owns queues 0/1 or tasks 21–23 are not proof for the current SDK; in particular the current working scalar collective already uses tasks 22/23. A candidate must confirm current SDK resource availability and compile-time route/task checks before any runtime. This is an unresolved resource-admission check, not a known collision.

## Minimal additive patch plan

1. Derive a fresh kernel/layout from the frozen ABI5 candidate. Preserve all 1,000 matrix modules and both scalar-collective sources byte-for-byte. Add only exchange parameters/routes/tasks/descriptors and its small state block.
2. In the READY callback, retain existing validation/zero fill/seeding. Set `phase=GATHER`, reset axis/stage/send/receive/retirement state, then start the exchange instead of the 3,000-word ADD.
3. Move the existing GATHER validation/row-dot/DONE body into a shared completion function without changing arithmetic. Invoke it exactly once after the final column stage; do not invoke the host unblock. Preserve `status[8]`, row/term/owner-echo counts, PRECHECK/READY/DONE and `operator_lifecycle` meanings.
4. Reject stale/duplicate exchange entry/completion. Keep per-stream retired flags so a duplicate stream callback cannot count as the second stream. Reset all state on every H epoch. Completion requires 39 row and 24 column stages and both streams retired; stage count is not a cycle count.
5. Preserve full-source ABI5 and its counter formulas only where semantics remain identical, but give the transport a new manifest/source identity and independent source/audit qualification. Existing pinned-source acceptance cannot be reused by changing only an expected hash without reviewing the new callback paths.

Before implementation admission, review a source-derived transfer model for all owners, boundaries, two successive distinct inputs, and both signs of zero. Before a performance claim, verify actual compiled resource/initializer/memory gates and a native result under the same cold input, numerical gates and measurement envelope. Full output accuracy plus selected replicas supports an output claim; it does not prove all three million replicated words. A complete-gather claim requires a corresponding complete-copy check. No full solver should be labelled faster from payload counts or simulator wall time alone.

## Expected decision value and limits

This keeps the 12 KB replicated vector and complete-row storage unchanged, so it addresses communication overhead rather than memory scaling. The exact-copy payload model is 2,997,000 word-hops; the source-reviewed SDK SUM model is 97,497,000, including column reduction in all 40 columns. These are payload counts, not a latency ratio. The old CHO exact path was slower than its SUM control despite fewer word-hops, so reduced traffic is a reason to test this stronger baseline, not a speed prediction or a new algorithm claim.

No source candidate, compile controls, network connection, scientific run, or alteration of the active experiment was made for this design.
