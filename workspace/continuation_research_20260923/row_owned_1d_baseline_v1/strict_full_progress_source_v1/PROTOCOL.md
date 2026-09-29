# Strict full-solver simulator progress

This additive candidate starts from exact strict source72ead088...616a34.
Only kernel.csl changes; all1003 other sources, initializer manifest and matrix
archive remain byte-identical. Removing the explicitly reversible marker edits
recovers every byte of the parent kernel and mathematical fragment. ABI5, cold
input, P2 recurrence, naive Hp, Neumaier Hq, exact-copy gather, online5e-7,
offline1e-6 criteria, neutrality2^-24, period16 and200-update/400-H caps remain.

The noinline root printer is copied from the previously compiled trace kernel,
with only its symbol names and prefix changed. It uses SDK simprint strings and
print_u16_decimal, no format strings, no new arrays, no fabric messages and no
scientific state writes. Its linked-code, stack and runtime overhead are unknown.
Compile/init/memory checks, including1024-byte reserve, remain required. This
candidate is simulator-only and not an uninstrumented performance benchmark.

Each complete root line is `QFP R event value`, preceded by the simulator's
native cycle prefix. The emitting PE is39,24. Event meanings:

| Event | Meaning | Value |
|---|---|---|
|1|Cold startup after its timestamp|ABI5|
|2|H launch immediately before start_operator|2*epoch+logical mode|
|3|H completion callback after protocol/input checks execute|2*epoch+logical mode|
|4|Completed q/r update after both residual projections, before recursive norm|update count|
|6,7|Checkpoint's already computed FP32 eta bits|low16, then high16|
|5|Checkpoint branch selected|4*checkpoint_count+decision|
|8|Terminal reason requested, before final consensus|reason|
|9|Terminal consensus reached, before command-stream unblock|final reason|

Decision0 means restart,1 online candidate,2 cap,3 zero-RHS nonacceptance.
Terminal reasons retain the parent's1 online candidate,2 cap,3 error,4 zero-RHS
failure. A callback marker does not certify error-free arithmetic: recorded local
errors can exist. Event9 is PRE_UNBLOCK, not proof of returned host readback.
An online candidate still requires the unchanged independent terminal audit.

At most1 startup+800 H markers+200 update markers+600 checkpoint markers+2
terminal markers=1603 normal bounded-path lines. Values fitu16. The existing
1MiB sim-log cap still applies; log truncation or invalid sequences must be
reported, never silently treated as completion. Other SDK log lines consume
the same cap. Extra/duplicate events are evidence of an unexpected path.

Root may use one prospectively bounded run of at most7200 runtime seconds,
without automatic retry or a blind within-run extension. A log-only partial
result can locate H/checkpoint/update progress and sampled wall/cycle throughput;
it cannot establish a final solve, native iteration prediction, speedup or
deadlock from lack of a recent marker. All timing includes instrumentation.

Preparation/tests are local source operations only. No compiler, SDK session,
scientific solve, SSH or change to any preserved parent evidence is performed.
