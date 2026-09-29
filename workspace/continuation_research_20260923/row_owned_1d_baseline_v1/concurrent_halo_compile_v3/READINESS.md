# Explicit-RX4 transport compile only

Compile the frozen `concurrent_halo_native_v3/review-v1` candidate once, with two workers and 600/780/840-second nested bounds. This is a fresh namespace/job ending `compile-v3`, not a retry within either earlier operation. Root alone launches after the active packing operation closes; global no-live/all-jobs-received checks remain mandatory.

Predecessor is exactly the closed halo runtime-v3 failure receipt `f5e281efb4082e65db858f901f8f1856f88c1b70a425a1e6af20779479970995` plus its received/cancelled ACK. That timeout/fatal is not promoted to successful transport. The previous compiler's `FAIL_INITIALIZERS` also remains unchanged.

The package explicitly contains the reviewed corrected initializer inspector `6469be27…cc26d`, not the old format-limited inspector. It checks all 12 owner tags and 72 metadata objects (624 bytes), including only unambiguous actual PT_LOAD file bytes or genuine covered zero-fill tails; no absent bytes are invented. The separate memory inspector still checks every stored ELF and reserves 1024 bytes below 49152. Native initial/final metadata equality and complete three-call transport remain future gates.

Source inventory and metadata are oracle-free and unchanged except the explicit RX microthread fix. No matrix, QEq solve, SDK runtime, cleanup, retry, shutdown or performance claim is authorized by this compiler. The fixed absolute publication deadline remains 19:00 UTC.

Tests reuse the pinned compiler gate suite, replay the corrected inspector against retained actual ELFs without recompilation, and execute actual generated local prepare plus lifecycle launch into a captured-stdin subprocess stand-in at the same directory depth. Operational preparation is performed separately after review.
