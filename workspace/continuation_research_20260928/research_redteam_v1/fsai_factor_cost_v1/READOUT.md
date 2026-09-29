# Factor communication is small in volume, with nontrivial fanout

One offline analysis completed in0.692s outer time, no solver or factor changes.
It used the pinned G32 and existing40x25 three-rows-per-PE ownership.

| Logical demand per factor application | G | G^T |
|---|---:|---:|
| Distinct remote vector entries delivered across all PEs |22,780|22,595|
| Maximum remote entries received by one PE |55|57|
| Median / maximum remote source owners per PE |12 /30|11 /29|
| Distinct directed source-owner/destination-owner pairs |11,878|11,878|
| Mean / maximum Manhattan distance per unicast word |8.23 /49|8.18 /49|

Repeated uses among a destination PE's three rows are deduplicated. G and G^T
consume different intermediate vectors and require separate exchanges. The
owner-pair sets are exact reversals, as checked in the script. Both factors
store46,397coefficients, with no stored zero coefficients.

These are logical gather demands for arbitrary factor operands, not measured
network traffic. Multicast reuse, scheduling, headers, backpressure and route
startup remain unknown. The first setup operand is all ones and could in
principle use a specialized local operation; this analysis deliberately prices
24generic factor applications and does not assume that unimplemented shortcut.
No cycle estimate follows from the word-hop totals or the lower payload count.

## Capacity accounting

The maximum one-pass receive cache is57words (228bytes), reusable across G/G^T.
Combined factor CSR storage is at most610bytes/PE. A tentative combined layout
adds one three-word intermediate and three persistent w words: at most834bytes
per PE including its own receive cache, or946bytes if global u16 receive IDs are
also stored. The maxima need not occur at the same PE; the reported totals use
the actual per-PE sums.

Combining the global dense linked maximum46,000B with the maximum946B extra
layout leaves a conservative1,182B below the48,128B reserved static limit. This
is data-only feasibility, not a link result: factor code, route descriptors,
send staging, synchronization state, stack and alignment still need space.
Buffer reuse assumptions also require an actual lifecycle implementation.

## Cost sensitivity and decision

If the existing dense exchange were reused unchanged for all24factor products,
its185,476cycles/distribution would contribute4,451,424cycles before factor row
arithmetic and synchronization. This is a conditional implementation scenario,
not an FSAI timing prediction. A specialized sparse exchange may be cheaper,
but this graph does not establish its latency or development cost.

The strong accurate SDK control remains715,586cycles for its measured two-H
scope. Dense/sparse alternatives were792,997/887,739cycles. No multiplication of
these two-vector observations establishes a complete-solve baseline; the final
comparison needs accepted endpoints, equally strong selective accuracy, cubic
history where applicable, and charged factor setup/reuse.

At preparation around15:15UTC, approximately5h45m remained before21:00UTC. The
FP32 candidate's14H and FP64 candidate's21H both failed their declared short-
native gates. This static result does not reverse those failures or admit a new
transport implementation tonight. Retain the substantial numerical result;
native scheduling/fit and trajectory amortization remain next-window questions
unless root explicitly defines a new, defensible bounded experiment.

Result SHA256:40bd870dda45ddf0470241329ebbd1e653087f0afce38a56ff9df3fafcb75bd2.
Per-owner arrays SHA256:c057f0ddd31ac6e11baf8b80351d43a5efa251adbe99dfd23c8903f1f5be4813.
