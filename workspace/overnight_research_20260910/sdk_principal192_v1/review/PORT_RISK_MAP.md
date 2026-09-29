# Native SpMV port: control and lifetime risk map

## Conclusion

The tested binary is a locally adapted WSE-3 port of pinned public source. Its timeout cannot be attributed to the official SDK implementation. The adaptation materially changes queue/microthread assignments and strengthens the phase-completion predicate; it also removes the stock timing/synchronization wrapper. The matrix distribution, vertical train routing, horizontal forwarding algorithm and core completion state machines are otherwise preserved.

The upcoming diagnostic should determine which phase is reached before any behavioral correction. No frozen source or diagnostic file was changed for this review; no SSH, compilation or runtime was performed.

## Exact comparison basis

Compared all eleven files with the authenticated vendor copy at `profiling_20260905/sdk_spmv_baseline_v1/vendor-v1`, upstream commit `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`. Only `src/kernel.csl`, `src/layout.csl` and `src/hypersparse_spmv/pe.csl` differ. The tested PE is SHA-256 `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472`; its vendor counterpart is `f9a78343009e8056303fd05fde65002b7400b69408b17d1959c87fde0d9f7491`. The diagnostic-only derivative has its own source pin and event ledger in `sdk_principal192_diagnostic_v1`; it is not the timed-out binary.

## Port changes and risks

| Area | Official-to-port change | Assessment and observable discriminator |
|---|---|---|
| Vertical receive | RX-south input queue 1 becomes 5; explicit source DSR remains 1 | Queue IDs and DSR IDs are independent. Avoids current memcpy queue 1. Expected receive microthreads become 4/5. No concurrent alias is apparent; absence of RX completion would still require route/queue observation. |
| Horizontal send | Output queues 2/3, dynamically colored through DSDs, become fixed-color queues 4/5 | Required adaptation to the selected WSE-3 output-queue API. Queue-color bindings now remain fixed. The original horizontal route/color assignment is unchanged. |
| Send microthreads | Eighteen horizontal fabric-DSR loads explicitly select UT2/UT3 | Preserves the original send execution resources despite moving output queues. Without this override, default UT4/UT5 could overlap vertical receives during an unsafe handoff. Current code's override and completion guard are coherent. Do not remove either based only on the timeout. |
| Reset completion | Adds two completion flags and `reduction_started` latch | Original `is_tx_*_done` flags become true before reset send completes. The port waits for the existing second callback before horizontal reuse of send DSRs/UTs. This adds a real dependency and can expose a missing/stalled reset callback. Events 7/8 without 9/10 isolate this dependency, not its cause. |
| Descending cursor | Replaces unsigned index/decrement loop with a one-past count and `i>0` | Prevents wrap when consuming column-index slot zero. It does not reorder valid descending columns. A separate selected-cursor ordering assumption remains unchanged; see below. |
| Stock synchronization/timing | Removes imported `allreduce2R1E`, `f_sync`, reference-clock buffers and related exports | Stock `run.py` executes blocking `f_sync` before `f_tic`/`f_spmv`. The custom host protocol instead completes all input readbacks before launching SpMV. This is materially different launch/timing context, so the stock benchmark's runtime qualification cannot be assumed. No source dependency was found from SpMV routing colors 1–6 onto removed allreduce colors 7/8. A start-skew defect remains possible, not established. |

Current resource lifetime, assuming documented completion semantics:

| Phase | TX output queues / UTs | RX input queues / UTs | Shared explicit send DSRs |
|---|---|---|---|
| Vertical data, switch advance and reset | 2/3 / 2/3 | 4/5 / 4/5 | dest 2/3; source 3/2 |
| Horizontal sparse coaches | 4/5 / explicit 2/3 | 6/7 / 6/7 | same dest 2/3; source 3/2 |
| Memcpy, before or after SpMV | 0/1 / corresponding system resources | 0/1 / corresponding system resources | system allocation |

The strengthened guard prevents the second row of this table from starting before the first row's send-completion callbacks. It also waits for completed vertical computations before reusing their partial-result buffers. A callback is a local completion observation; it does not independently verify remote switch configuration.

## Inherited ordering concern

Both source versions schedule local computation when a receive chain finishes. The selected north/south cursor belongs to a separate compute task and is not explicitly required to have finished consuming its last buffered remote segment. The unchanged selection is based on `is_rx_south_done`, not the selected compute-done flag. The public task model establishes eligibility, not the stronger ordering needed to dismiss this case.

Diagnostic event 11 supplies selected direction, selected remaining compute count and cursor. A positive count plus a cursor still naming a remote column supports an actual unsafe ordering in the instrumented program. A positive count alone does not prove an invalid access: the last remote interval may contain no relevant matrix column. A zero count in one instrumented run does not prove the old binary was safe, because printing can change scheduling.

If this ordering is observed and requires correction, a small event-driven option is:

1. Local-compute activation may remain where it is, but return without setting `is_local_compute_done` until at least one compute chain is complete.
2. Select a **completed compute chain**, not merely an RX-complete chain, for the local interval.
3. Reactivate local computation from each compute-done callback so an early return cannot lose the final notification. The existing once-only local-compute flag prevents duplicate arithmetic. Initial zero-count boundary flags must remain covered by the existing RX-zero activation path.

This is a candidate correction, not an implemented or approved fix. It must be checked against a local event-order model and the original exact fixture. Selecting a different valid north/south accumulator can change FP32 addition order; retain the prespecified native error bound rather than demanding bit identity with an unobserved execution.

## Evidence-contingent next checks

- **No entry/init records:** inspect RPC arrival and init execution first. Do not change SpMV arithmetic.
- **Receive-chain end missing on interior rows:** inspect the corresponding vertical train's queue/route/switch transitions with a small targeted trace. Added reset gating cannot explain a phase that was never reached.
- **Reset requested but not locally completed:** isolate reset-send completion and UT/DSR state in a new diagnostic. Do not bypass the guard: that would permit the already identified send-resource lifetime race.
- **RX, compute, both reset-complete and local-done records present, but no reduction entry:** for an uncapped complete local prefix, the source predicates should eventually converge. Inspect flag corruption, missing/repeated callback or compiler lowering before altering the handoff logic.
- **Reduction entered but horizontal completion missing:** inspect the first uncompleted length/rows/values transfer, endpoint coach counts, buffer ownership and explicit UT2/3 use. Existing events localize the phase but do not expose every transfer. A further bounded observer would be justified; a route or count rewrite would not yet be justified.
- **All PEs log final callback but host output readback blocks:** investigate host-command completion/memcpy handling. Do not diagnose this as a compute deadlock.
- **Instrumented run succeeds:** validate its numerical output, then qualify any justified behavioral fix without printing in a fresh run. Do not report diagnostic cycles as native performance or retrospectively mark the old binary successful.

## Sources

- Local authenticated vendor and port source trees, exact diffs and `SOURCE_PROGRESS_REVIEW.md` in this directory.
- [Cerebras WSE-3 microthread reference](https://sdk.cerebras.ai/csl/language/microthreads_wse3): default queue-derived UT selection and explicit-DSR `.ut_id` precedence.
- [Cerebras task execution reference](https://sdk.cerebras.ai/csl/language/task-ids): task activation and eligibility semantics.

This is a bounded source review. It neither proves fabric liveness nor establishes that a documented source risk caused the observed timeout.
