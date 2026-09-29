# Narrow observation-only source review

Reviewed diagnostic PE SHA-256: `4621d719e5de672f9ffaf5f5caf09e8d33ec9f58e4a75d889f9e46095f489c73`.

The diff adds one `<simprint>` import/helper, two `u16` observer counters, 19 call sites for 18 event IDs, and per-call observer initialization. The two event-11 sites are mutually exclusive. Ten other source files are unchanged. The stripping check recovers the original PE text after removing these additions. Original communication configuration, task activation, DSR assignments, arithmetic and completion conditions are retained.

The installed `simprint.csl` (1,324 bytes, SHA-256 `3d25d88aa0b45e571f2f8ace3484c3791eda78e04b650584b0809fe4ede5d279`) and `simprint/internal.csl` (10,266 bytes, `6d19377c4aa868dbc309ca3e32ada3fa8536afd75fb87e59e57291ac6c180923`) were read fully. Eight unsigned fields match the eight decimal format specifiers. Count/index arguments are `u16`; the signed iteration counter is explicitly converted. Boolean-to-integer coercion is supported by the documented [`@as` builtin](https://cerebras-sdk-docs-130.netlify.app/csl/language/builtins#as). This is not an independently executed compiler test.

No new route, queue, task, or DSR is introduced by these observation calls. Code, stack and execution scheduling can change. The final permitted record is an explicit truncation marker at sequence 32; after that, further events are suppressed. The 110,592-byte maximum is application payload for 64 PEs and one call, excluding simulator log prefixes and other messages. It is not a total logfile/disk bound.

`fmt` expands into multiple simulator print operations. Cross-PE log order must not be interpreted as an atomic global event order. Parse call ID, PE coordinates and sequence; retain malformed/incomplete/truncated records rather than inferring missing completion. Per-PE state observations can identify the last observed phase, but an absent event cannot by itself establish an uninstrumented deadlock cause.

No concrete prelaunch source blocker was found. Compilation, actual static-memory review and returned logs remain required. Any successful instrumented numerical result would qualify this instrumented variant; it would not erase the prior uninstrumented timeout or establish a performance improvement.
