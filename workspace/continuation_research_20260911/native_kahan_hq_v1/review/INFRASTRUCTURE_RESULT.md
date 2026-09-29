# Saved infrastructure result

Overall operation remains **FAIL_RUNTIME**; launcher status remains
`FAIL_NATIVE_OPERATION_OR_TRANSPORT`. The independent saved-only infrastructure
audit passes integrity, bounded termination, stored-image static fit, and final
trace absence. Those narrower passes do not qualify the six-call native protocol.

## Exact boundaries

| Boundary | Saved result |
| --- | --- |
| Package and retrieval | Frozen 93,434-byte package authenticated. All 132 saved returned files equal their archive bytes; all 131 indexed hashes match. Frozen package files match. Zero retrieval exclusions; 6,557,790 inventory-returned bytes. |
| Fresh headroom and SDK | Available RAM 15,540,748,288 B and disk 6,225,694,720 B exceed the frozen 2 GiB / 1 GiB floors. Full image/helper SHA receipts match the pinned SDK. This is not peak-usage evidence. |
| Compile | Exactly one invocation; `PASS_COMMAND`, exit 0, 32.232123 s, no timeout or cleanup required, known terminated. |
| Runtime | Exactly one requested session; `FAIL_COMMAND`, 240 s watchdog reached, process group 39496 received TERM (15) then KILL (9), leader exit -9. Wall 250.126852 s includes shutdown. Known terminated, no cleanup errors or live descendants recorded afterward. |
| Bootstrap | Exit 2, known terminated, no outer timeout, no errors, no additional owned-group cleanup. `bootstrap_pass=false` reflects the propagated runtime failure, not an SSH/retrieval failure. |
| SSH | Exit 0, known terminated, no timeout/errors. `transport_pass=true`; total launcher wall 287.547 s. |
| Static ELF | Independent saved recheck: 64 compute / 78 original images unchanged; all original section/load checks and exact parameter echo pass. Maximum low-memory end 35,952 B, leaving 13,200 B below 49,152 B. |
| Generated auxiliaries | Exactly three additional files structurally inventoried; 81 total ELF files. No generated-auxiliary SRAM/placement/loader claim. |
| Traces | Final trace inventory is empty, zero bytes; preserved inventory contains no simfab trace files. Neither trace nor simlog cutoff triggered. |

The known-termination statements are the saved post-cleanup, non-zombie
process-group census plus reaped leader status. They are not a new remote census,
proof about unrelated VM processes, or a claim of graceful SDK stop.

## First failure and completeness

The first recorded failing boundary is the runtime watchdog. Host stderr has
four paired `entrypoint_begin/end` messages, but only three completed-call
validation files (epochs 1..3, s/t/q), each labeled `PASS_KAHAN_HQ_PROTOCOL_CALL`.
The final stage is epoch 4's post-entrypoint `d2h_begin(run_config)` at
2026-09-11 17:04:26.671410 UTC, with no matching end. These host launch returns
are not proof of native completion. Simulator diagnostics end in signal-15
shutdown; no earlier fatal/error/assert diagnostic was found in the saved logs.

Direct read-only existence checks confirm the three actual required final
artifacts are absent: `result.json`, `capture.json` (singular), and
`raw/matrix-after.npz`. Eight raw NPZ files survive, ending with
`epoch-04-before.npz`; this reviewer
did not load their arrays. No six-call completion, repeated-call correctness,
final matrix identity, or full numerical qualification follows. Timeout alone
does not establish deadlock, arithmetic failure, or a specific kernel cause.

Static headroom excludes dynamic stack/spills and unverified generated-loader
effects. In particular, `MEMCPY_XY_ROUTES.elf` has a reported six-file-byte /
two-memory-byte PT_LOAD field discrepancy; this is preserved as unknown SDK
loader convention, not accepted as conventional ELF load semantics. Auxiliary
files have zero allocated-section bytes but nonzero load payloads.

## Reproducible pins

`inspect_infrastructure.py` ran locally once, exit 0, using only standard-library
hash/archive/JSON/ELF parsing. No network, SDK, compiler, simulator, or numerical
array operations were performed. Full source/evidence pins and process records
are in `infrastructure-v1/result.json`; generated headers are in the separate
ELF inventory. Prior evidence was not modified.

Reporting correction: that executed script's `absent_final_files` list tested
`captures.json`, `operations.json`, and `stages.json`, which are not expected
driver artifacts. Disregard those three names; the direct checks above supersede
that list. The already executed script/result are preserved without a rerun.
The script asserts archive/hash/ELF/resource/trace predicates; process records
are copied for inspection, not exhaustively asserted. The process dispositions
in the table were manually checked against the actual saved fields and reviewed
termination/census implementation.

| Artifact | SHA-256 |
| --- | --- |
| Frozen package (all deployed source/driver/input pins) | d7438c4e40634a656b0fa71ebbc38275d854cfbf0025b410fff9f53b3c90524a |
| Original returned archive | 356c1471a194d2f41c586d454dbb990e5c6f7f71890f0c85c5fb556fd7ac6c30 |
| Retrieval manifest | 0d801c0c7df74ce0a7a65e860c1e8ab18d3ca2b50055ea501659f09c1996763a |
| Actual operation record | b832902bcd4f1647cef47d53813616cbac772118096cf8fc3b6fded8e2ee3122 |
| Runtime process record | 429cc03ec8750b90c7eca5a49a1e84711bec40bc4cd4bb3c5f7b99fb4f71aa46 |
| Independent infrastructure result | 00db3cefbc88041ad16204d76cb991d05b91e9309c437041339a527e2776ec17 |
| Independent saved ELF recheck/inventory | 20dce8782e0b77531b0f3f673822cd4ca9e81d1920ed114329ebd89e6c35679b |
