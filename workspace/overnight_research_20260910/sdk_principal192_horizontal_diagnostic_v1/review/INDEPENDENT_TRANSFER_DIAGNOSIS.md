# Independent transfer-state diagnosis

## Conclusion

The preserved run demonstrates horizontal framing corruption. It does not yet identify a defective CSL instruction, prove premature buffer reuse, or justify changing the benchmark's payload extents. A short repeated-transfer replay is the appropriate next isolation step; extending the failed SpMV timeout is not.

I independently read the complete horizontal RX/TX tasks, descriptor declarations, local reduction/forwarding, start/reset paths, and caller resource assignment. The reviewed native PE source hashes to `1e8bb20d9da9ee6497fc5dc77ee5c3cb22ec2875608f9aab3fd06843cad76fa0`; the returned log hashes to `655bdad59b6d58b3f26a09a5dfdac27e2040c24feb9f5c5dfd635f95568092d4`. These agree with [the authenticated actual review](ACTUAL_HORIZONTAL_REVIEW.md). This review performed no remote connection, compiler invocation or simulator run.

## Established mechanism and unresolved cause

The existing parser records 25 adjacent header mismatches. Every bad received u16 length exceeds the 24-element capacity, while the corresponding sender records a valid length. The first two coaches on these links had matching headers; the first mismatches occur at zero-based coach 2 or 3. Matching headers alone do not establish that those earlier row/value payloads were correct, since the diagnostic did not return them.

RX state 1 immediately uses the received length in `@set_dsd_length` for the next fabric input. A corrupted header therefore turns a small expected payload into a request for thousands of elements. There is no preceding capacity guard. Later waits and unsafe row/value indexing may be consequences of this initial framing loss. The earliest origin still needs isolation.

The `(4,5) -> (3,5)` sequence is consistent with a previous value payload being consumed as the next header: RX reports 24,605 before the next valid TX-header launch record. This is a hypothesis, not a proved payload-bit match. Simulator-print prefixes are not a global atomic event order, and no actual transmitted value history was captured.

## Source and language checks

| Candidate explanation | Independent finding |
|---|---|
| Offsets accumulate by modifying constant buffer descriptors | Unsupported. `@set_dsd_length` and `@increment_dsd_offset` return cloned descriptor values. Each branch derives its payload descriptor from the original buffer descriptor, with the current explicit offset. |
| Source address automatically persists across calls | No `save_address` option appears in the horizontal loads. That option explicitly enables post-operation base-address advancement. Every segment reloads its memory DSR. |
| Horizontal directions share a live microthread | No obvious collision in the declared assignments: TX west/east use UT 2/3; RX west/east use queue-derived UT 6/7. These are four distinct contexts. |
| Horizontal directions share a live explicit DSR | No declared collision: TX west is dest2/src1-3; TX east dest3/src1-2; RX west dest4/src1-6; RX east dest1/src1-7. Vertical reuse is separate and protected by the source phase gate. This is a source-resource check, not a generated-code proof. |
| Callback is specified on the wrong operation | The callback and async flag are on the fabric `@load_to_dsr`, as the explicit-DSR documentation requires. Each nonzero segment advances via that completion callback. |
| Buffer is explicitly freed while its TX is outstanding | Not found in the source. RX marks a received buffer unavailable to another RX until forwarding completes. TX frees it in the value-completion task, then flips buffers. Zero-length segments use explicit self-activation and contain no payload transfer. |
| Fabout extent 1 means only one value is sent | Not established by the reviewed documentation. The same unequal-extent pattern is in the preserved SDK-derived implementation. First-two-coach header agreement also argues against an unconditional one-word explanation, without proving correct payload lengths. |

The actual transfer length selected from unequal explicit DSR operands and the generated implementation of repeated asynchronous loads remain open questions. Descriptor-value cloning should not be confused with the lifetime of physical DSR state during an in-flight operation. No source-level premature overwrite has been demonstrated here.

The four offset-only model disagreements are all stages of a later zero-length coach at `(6,6)`, coach 5. They do not supply a separate early root cause.

## Replay interpretation

The proposed two-PE replay keeps exact TX/RX queue numbers, explicit DSRs, UTs, header/rows/values transfer sequence, alternating buffer identities and offsets. Its equal-extents arm changes both payload operands to the same declared length as one planned hypothesis control. Full prefix and poisoned-tail captures are important: they distinguish overwritten destination tails, wrong rows, wrong FP32 bits and subsequent header leakage.

A successful original arm would show that this reduced repeated-transfer pattern works. It would leave simultaneous receive/forwarding, opposite-direction traffic, native memory layout, compiler scheduling and earlier numerical/index corruption as candidates. The replay is not a full recreation of native forwarding: one PE only sends and the other only receives, and generated payloads replace real prior-hop buffers.

A failed original arm and successful equal-extents arm would support an extent-sensitive isolated failure. It would still require a narrowly changed full-native regression before claiming a working baseline or attributing a compiler defect. Capacity containment preserves evidence and prevents enormous requested receives; it cannot make a corrupted arm a valid result.

## Primary documentation

- [DSD operations and descriptor modifications](https://sdk.cerebras.ai/csl/language/dsds): cloning semantics, asynchronous completion configuration and resource responsibilities. The reviewed page does not resolve every unequal-explicit-operand termination detail.
- [Explicit DSR loading and save_address](https://sdk.cerebras.ai/csl/language/dsrs): runtime loading, required queue initialization, and opt-in address persistence.
- [WSE-3 microthread selection](https://sdk.cerebras.ai/csl/language/microthreads_wse3): explicit `.ut_id` overrides queue-derived defaults; destination fabric metadata takes precedence.

The documentation establishes language rules, not conformity of the installed compiler's generated instruction stream or successful execution of this particular program.
