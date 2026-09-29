# Standalone timing wrapper: independent source review

## Subsequent compiler finding

The first compile rejected three uses of `not` where CSL requires `!`. This source review missed that syntax error. No runtime occurred in v1. The failure is preserved; v2 changes those three negations on two lines in a fresh namespace. The earlier paragraph below describes the reviewed causal/protocol design and is not a claim that v1 compiled or ran. Actual v2 evidence requires its own audit.

The current `device/pe_timing.csl`, `device/layout_timing.csl`, the copied allreduce pre-broadcast hook, and the host driver's timestamp/epoch validation were read. No concrete source-level blocker was identified for the fixed standalone 2-by-2, zero/16/zero-add correctness operation. Compilation and actual repeated-call evidence remain separate gates.

Both timestamps come from the right-bottom PE. The first is read after the READY gather, before its broadcast is issued. The body begins only from each PE's READY completion callback. Every PE enters DONE after its synchronous body and status checks. The second timestamp is read after the DONE gather, before its acknowledgment broadcast. The timer is enabled/reset before READY and remains running between the two endpoints. Re-entry through the allreduce's final callback occurs after the old state reaches DONE, with no later source mutation after that callback.

The interval therefore includes release propagation, body/status work, and the completion gather/configuration path. It excludes the ready gather and final acknowledgment broadcast. A no-op interval is a separately reported diagnostic; subtracting it does not isolate exact numerical-kernel cost. The standalone test does not establish performance of either SpMV arm, synchronized PE clocks, or safe composition with either full numerical kernel.

The selected wrapper resources are route color 7, input queue 3, output queue 6, local tasks 8/9/22/23 and DSR 1. The explicit native/memcpy ledger supports these queue/task choices. DSR reuse is justified only for sequential phases after local asynchronous work completes. The standalone wrapper contains no native or halo kernel and cannot verify that later completion handoff.

The host requires exact uint32 output shapes before decoding the six timestamp words, checks all words are <=65535, and accepts only a positive same-clock interval without wrap. It validates per-PE epoch/body/callback/hook counts, root-only timestamps, all-reduce contribution counts, exact observable arithmetic, and persistent error state over the three calls. Those checks support a wrapper correctness claim if actual capture passes. They do not prove arbitrary malformed-configuration liveness or counter-latch semantics beyond the supported timestamp API.
