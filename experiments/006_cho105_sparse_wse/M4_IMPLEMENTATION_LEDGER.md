# M4 implementation ledger

This ledger distinguishes design drafts from qualified source. No M4 CSL binary has been compiled and no simulator timing has been retained.

## Draft v1 — rejected before compilation

Files:

- `layout_m4_sparse_multicast.csl`
- `pe_m4_sparse_multicast.csl`

Static sender/receiver review found that the sparse horizontal receiver used a strict terminal bound while its matching sender used the terminal edge inclusively. At a route endpoint, the sender could issue a move that the receiver did not post, a deadlock-class defect. The draft also lacked the preregistered untimed precheck and mixed packing and pruning between arms.

V1 is preserved only as a pre-execution engineering record. It must never be compiled, measured, cited, copied to the remote campaign, or included in `PRE_RUN_ARTIFACTS.sha256`.

## Candidate v2 — awaiting WSE-3 compilation

Files:

- `layout_m4_sparse_multicast_v2.csl`
- `pe_m4_sparse_multicast_v2.csl`

V2:

- corrects receive-side endpoint inequalities;
- uploads complete arm-tagged P or S schedules;
- runs both arms through one schedule-driven state machine;
- adds a fail-closed untimed reset/precheck;
- reads local 15-owner horizontal bounds;
- packs raw S/T bits into one dynamic `2*k` vertical move;
- separates exact per-PE horizontal, vertical-batch, owner-edge, payload, and error counters;
- uses one ordered-f32 SpMV body for both arms;
- skips timer access during timer-free qualification.

V2 remains a compile candidate, not accepted evidence. It becomes executable experiment source only after:

1. static source-contract tests pass;
2. the pinned SDK compiles the WSE-3 image;
3. the compiled parameter/resource audit passes;
4. fresh P and S timer-free simulator qualification passes;
5. final source and compiled-tree hashes are frozen in the preregistered pre-run manifest.

This additive revisioning changes no frozen M1/M2/M3/Gate E source or evidence.
