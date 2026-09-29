# Live state around 13:30 UTC, 23 September 2026

Supersedes the 13:08 live state. Authorized work continues to 19:00 UTC / 22:00 Istanbul. Keep VM on; serialize all native compute; preserve all evidence and user files.

## Active operation: complete uncentered auxiliary solver

`row_owned_1d_baseline_v1/cho105_full_v1/paired_auxiliary_source_v1/runtime_control_v2`

- Job: `qeq-cho105-paired-auxiliary-runtime-v2-20260923`
- Namespace: `/home/ubuntu/qeq-cho105-paired-auxiliary-20260923-runtime-v2`
- Detached PID: 32304
- Launch intent SHA: `47346eb039193626314fd23f2ffb3013c9eb13e256de6ad27b4508d3bc95c3b6`
- One cold solve; SDK bound 1200 seconds, supervisor 1380, outer 1440.
- Root reviewed runtime_v1 fully and additive runtime_v2 corrections. V1 failed locally at its too-narrow out.json metadata check before controls or SSH. V2 requires the entire authenticated five-parameter compiler metadata object and uses that same object in ELF replay. It passed actual full preparation with processes disabled before operational preparation.
- V2 source freeze: `72c3520c8d81fb926f0859678a0709098c39e3e8a6556dd5260b17b807effbf6` in runtime_v2/FINAL_SOURCE_FREEZE.json. Earlier derivative snapshot/diff remain preserved; final-v2.diff is authoritative for the final narrow correction.
- Fixture: `fc34154b0faf1fa3decd24e06db3be80e203a5b399a323ba9345f41d2e20893a`. Original chi/B, full CSR before/after, 32 D2H reads. No per-iteration reads.

Do not relaunch. Use the existing progress/collect interface, exact ACK with shutdown cancellation, then runtime_v2/finalize_outer.py. Final output directory is native-final-audit-v2. An SDK-complete readback is not numerical acceptance.

## Completed and closed

- Paired component runtime v4 passed all prescribed eight H and eight SUM cases, all35 PE replicas, full initial/final CSR, and independent bitwise arithmetic. Receipt `49ea27f986a4f4f3dc04311a98b3a85f4e655b8c8bc35261a552e444cf06ec77`. Canonical final audit: paired_operator_v1/qualification_v4/final-audit-v1/result.json, SHA `9fc974ab4b52537cd961365f95fe085f20b355f00cbbbfe7b90453cef1b1bcea`.
- Full auxiliary compile v1 passed in28.79s,35 compute ELFs, maximum static end44,320B. Receipt `f9e9115f2f4e8f7c17d45665b505d4b118195b009c8e181a6a54532f8b21ba6e`. Fully retrieved/ACKed/unarmed.
- Vector-fill compile v1 dispatch failed at Exact predecessor because its lifecycle imported the old adapter. Read-only diagnostic proved no failed namespace or job; all jobs received, no compute, shutdown disabled. Diagnostic SHA `296bf9ed22bb124cf14b0e4f151568b194e177b8516f78558001865a415348e6`. No compiler ran in that attempt.
- Fresh vector-fill compile v2 passed in416.209s,1000 compute images, complete initializer checks. Receipt `c566de14ef15869f429b92f036f7dd2eb1b2e0122ab8b5d999259027a1173024`. All2044 files retrieved and exact ACK/cancel passed.

## Ready local queue

- Vector-fill runtime v2 is operationally prepared and reviewed, not launched: row_owned_1d_baseline_v1/vector_fill_runtime_control_v2. Source vector_fill_runtime_v2, final audit vector-fill-profile-final-audit-v2. It is an input-specific one-H profile diagnostic, not a solver endpoint. Compare all same-PE full local spans separately from READY-to-DONE; retained naive numerical screen remains failed. Do not headline only the faster fill phase.
- Centered full auxiliary candidate frozen: centered_auxiliary_source_v1/candidate-v1, manifest `8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb`. Uses the already-paid first chi projection to cache centered chi, adds12B/PE and three local copies. Original-problem checks unchanged. Compiler/runtime adapters being prepared; no native run.
- Separate uncentered outlining candidate: outlined_aux_launch_source_v1/candidate-v1, manifest `0cb5d5433f96878d02545f6270a529925b4ff92dd455ba3d7ff0808da30326f4`. Only noinline on aux_launch_h; target at least25% smaller maximum compute .text. No runtime gain assumed.

## Important interpretation

The centered host cohort is3/3 accepted under unchanged gates; see RESEARCH_FALSIFIERS_1320UTC.md. It is a strong conventional baseline and a counterargument to claiming projected-solver superiority from product counts.

**Instrumentation confound:** accepted ABI6 source contains root QFP simprint calls; new ABI8 does not. The existing ABI5-versus-ABI6 12.69% matched pair remains valid within its stated scope, but an upcoming ABI8/ABI6 ratio is not fully instrumentation-matched. A separate QFP-only removal baseline is being prepared before a clean headline comparison.

Strict numerical gates are not yet calibrated to physical force/trajectory accuracy. A tightly scoped saved-only original-QEq-energy/frozen-charge-force diagnostic is under planning; do not equate it with full ReaxFF forces or MD validation. No publication-ready result established.
