# Scalar SUM runtime control

This is one cold SDK session on the fixed 40-by-25 fabric. The source performs one
warm-up and three timed calls at each width 1, 2 and 3. The complete input,
13 readbacks, every PE's output and protocol counters remain retained.

Preparation requires the actual successful scalar compile receipt, complete
1000-image memory replay, and exact receipt acknowledgement with the shutdown
countdown cancelled. There is no placeholder receipt. The preceding strict full
solver must already be custody-resolved and acknowledged before that compile.

The SDK cap is 1800 seconds, runner 1980, outer child 2040. The qualified detached
launcher uses the fixed 19:00 UTC deadline with a further 180 seconds required for
publication. Dispatch, read-only retrieval and ACK are separate explicit actions;
no automatic retry or overlapping compute is introduced.

The saved audit independently joins all raw wires to decoded and combined arrays,
checks exact source-order FP32 SUM results on every PE, then joins the actual
runtime receipt and ACK. A failed operation remains a failure; it can be delivered
and acknowledged without numerical success, but cannot pass the final benchmark.

Body timestamps measure root invocation to its local completion callback, which
can precede callbacks on other PEs. Wrapper timestamps include the READY/DONE
protocol. No wrapper subtraction, statistical inference, full-solver latency or
QEq speedup is claimed. The benchmark calibrates this particular imported SUM
implementation, geometry, widths and callback context.
