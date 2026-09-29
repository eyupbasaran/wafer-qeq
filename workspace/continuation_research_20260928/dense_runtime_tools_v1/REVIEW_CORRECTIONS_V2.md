# Cooperative fallback correction

This supplements the preserved V1 review; it does not erase its open finding or
the rejection record. The 38-test source checkpoint is retained byte-for-byte
under `source-checkpoint-v2/`.

Root selected a safer correction that introduces no new hard-exit path.
`process_support.BootstrapTerminationDeadline` is propagated through exactly
the three broad exception handlers inside `terminate_group`. Removing those
three guards from the AST reproduces the original termination function. Signal
ordering, waits, TERM/KILL durations, reap behavior and ordinary error handling
therefore remain unchanged.

The generated bootstrap starts one deadline before authenticating and importing
the helper, arms its timer with the remaining duration, and changes the raised
exception class to the exact authenticated helper class before either group
termination call. Checks before each call use the same deadline. No reset or
second 45-second allowance occurs. Expiry reaches the existing failure-record
handler, which cancels the alarm and records the exception without fabricating
known termination, a normal receipt or guard acknowledgement. Subsequent
recovery remains root-owned observation of the exact recorded process owners.

Targeted Windows synthetic results: 20 helper tests pass in 0.084 s, including
expiry injected into signal, census and reap paths, plus reachability of the
existing outer failure recorder. The recorder test stubs the inherited exit
primitive; it never exits a process. Seventeen source/policy tests pass in
0.111 s and verify the shared budget and exact imported exception binding.
The final separate orchestration capture is recorded alongside this document.

These are local source and synthetic tests. No actual future window, trust,
scientific package, intent, network call, native process, SDK invocation or
scientific result was produced.
