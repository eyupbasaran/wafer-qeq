# Research state, 23 September 2026, approximately 14:28 UTC

The autonomous research window ends at 19:00 UTC (22:00 Istanbul). Keep the VM running before then. The guard is explicitly unarmed after every receipt acknowledgement. No publication-ready claim is established.

## Native queue

- Full uncentered two-RHS auxiliary solver is accepted: 5,868,365 resident root cycles, 113 useful H products, 60 physical H traversals, 327 collective calls. Receipt `f2e52eb60e5b57adb04b9abf8a1e6841a72995f6210f4de2e5dc18a35ffb1f10`. All full-CSR initial/final checks pass. This is one simulator result.
- Centered auxiliary full solve launched once, PID 35397, job `qeq-cho105-centered-auxiliary-runtime-v1-20260923`. Its runtime-control directory is `row_owned_1d_baseline_v1/cho105_full_v1/centered_auxiliary_source_v1/runtime_control_v1`. No outcome yet.
- Print-free projected ABI6 compiled successfully in 21.886 orchestration seconds. Receipt `138d60653f92a098bc189bb8b6c29040dc4618edbe2a37fdfcf4239258f25be7`; 114 files retrieved, acknowledged, timer cancelled. Its runtime is locally prepared, actual-ELF/CSR integration passed; root launch is queued after centered custody closes.
- Compare the newly accepted print-free solves. Do not headline old instrumented ABI6 against print-free ABI8 as a matched uninstrumented benchmark.

## Closed hypotheses

- Vector DSD fill preserved all 3,000 output bits in one profiled H invocation and reduced the fixed baseline slowest-PE local interval by 19.9845%. It narrowly missed the prospective 20% criterion. No full-solver or novel-algorithm claim.
- Outlining `aux_launch_h` produced identical executable text, data, BSS and task-table contents on all 35 compute PEs. Only debug-line sections differed. The preset 25% text reduction failed at 0%; no runtime is warranted.
- First concurrent sparse-gather construction passed abstract dependency and exact-value tests, but saved only 11.81% link words for one RHS and 12.21% for two. Its routing metadata/storage makes the current form unattractive: proxy footprint exceeds the static gate on 550/1,000 and 1,000/1,000 owners respectively. This proxy is not a compiled-fit proof.

## Important mapping issue under investigation

The current 3,000-row mapping inherited a seed-0 random atom permutation originally chosen for 2D nonzero balance. It is not a geometric or row-locality-oriented permutation. The large local demand union and transit-only metadata may therefore reflect an unsuitable mapping for the new complete-row algorithm. A bounded prospective comparison of fixed standard orderings is being prepared. No new permutation result has been produced yet.

The tested schedule result is `row_owned_1d_baseline_v1/concurrent_halo_feasibility_v1/result-v1/result.json`, SHA256 `9b848fe1a4d5fc7e67d5cc8d2306f8fdb8ca508420c6c6ef2a4d7119a8e36e75`. Model correctness is not native finite-queue liveness, performance, or solver accuracy.

## Research standard

Standard reordering, sparse halo exchange, residual updates, centering, and vector fills are established methods. Their implementation may materially improve this code but is not by itself a paper contribution. A stronger result needs a defensible resource/accuracy trade-off, competent baselines, full accepted solves, and validation beyond a single development configuration.
