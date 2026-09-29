# Prospective accuracy-only readback scope

This narrows the optional comprehensive readback described in `source_tools/PROTOCOL.md`; it does not change the frozen source. No runtime driver has been prepared.

For an independently audited one-product Hq result, retain all 3,000 output words, all input words and each PE's complete protocol/counter state. Require zero errors on every PE and the exact collective/call counts. Compile-time ELF verification supplies full initializer-file evidence. Prefix device matrix echoes, zero matrix H2D and representative replicated-vector checks give additional evidence without claiming complete device-matrix persistence or complete vector replication.

A concrete prospective sample is eight predetermined PEs, each returning all 3,000 `global_q` words, with the first `min(16,extent)` words of each CSR export from every PE. Freeze the sample coordinates before the runtime. Compare the full output against the unchanged independent represented-H32 reference and acceptance gates. Sampling alone does not verify unobserved replica words; successful output auditing qualifies only the tested product and input.

## Exact transfer-volume accounting

These are payload counts, excluding protocol framing, host arrays, compression and repeated stages. The existing SDK driver expands uint16 transfers into uint32 wire slots.

| One post-call readback | Wire payload |
| --- | ---: |
| All 3,000 replicated values from all 1,000 PEs | 12,000,000 bytes |
| All three resident CSR exports from all PEs | 10,496,000 bytes |
| Full input/output/config/status/time and three collective-result exports | 156,000 bytes |
| All twelve exports combined | 22,652,000 bytes |
| Full common state plus eight complete replica samples and first16 CSR echoes | 396,000 bytes |

The proposed sampled post-call payload is approximately 57.2 times smaller. It requires about 19 D2H calls if each sampled PE is a separate transfer, versus 12 for all twelve complete exports. An additional initial common-state/prefix-CSR snapshot would add 300,000 bytes; an initial and final full-array snapshot would instead double the 22,652,000-byte full payload. Input H2D and input-echo stages are additional and must be counted explicitly in the future driver.

No defensible wall-time estimate follows from these byte counts alone. Existing host D2H intervals include waiting for device computation, and simulator memory transfers have per-call and emulated routing costs. A useful model is `sum(call latency + payload / effective throughput)`, but neither term has been isolated for this ABI. The 57.2-times payload reduction is not a predicted speedup. Fewer sampled rectangles can reduce call overhead if their coverage is frozen prospectively.

## Timing limitation already present in the source

The frozen kernel scans all 3,000 gathered words per PE for finite-normal/zero values inside the timed interval. Across the rectangle this is three million validation checks. It also checks own-lane echoes and arithmetic intermediates, and validates local CSR before READY. The timed interval therefore includes validation work not matched to the 2D operator's timed interval. Any cycle comparison must disclose this difference; a future matched-instrumentation derivative may be needed before a performance claim. The current source is suitable for feasibility and product-accuracy qualification, not an already controlled speed comparison.
