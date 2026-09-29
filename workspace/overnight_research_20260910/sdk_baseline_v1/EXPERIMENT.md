# SDK-derived hypersparse SpMV: native full-source correctness

## Decision question

Does the preserved WSE3-derived SDK hypersparse implementation correctly
execute repeated scalar products of the same full water3000 matrix and input
pair used by the custom complete-row implementation?

This gate qualifies an external general-sparse control. It does not compare
cycles, complete a QEq solve, implement resident vector redistribution or
establish an algorithmic contribution.

## Fixed source and native layout

Use the exact eleven reviewed source files from the preserved SDK-derived
port. Three files differ from the pinned official example: bounds-safe reverse
cursor, WSE3 queues/microthreads and reset-completion changes are disclosed in
`host/SOURCE_INVENTORY.md`. The code is not labelled unmodified SDK.

The FP64 source matrix SHA-256 is
`7b1213b781b8ae0104948ae60b1c346088d5784c0260fbe31eff9a113c945236`.
Retain all 1,259,866 stored coordinates and round each coefficient once to
FP32. Reuse the exact same synthetic s/t input bits as the custom SpMV gate.

On the 40-by-25 rectangle, PE(x,y) stores the 120-row by 75-column block
`H[120*y:120*(y+1),75*x:75*(x+1)]`. Its three input entries have global IDs
`75*x+3*y+lane`; its three outputs have IDs `120*y+3*x+lane`.
The output layout matches custom row ownership. Input ownership differs for
2,988 of 3,000 entries per RHS. A later solver-ready comparison must include
resident redistribution or account for a different persistent solver layout.

Capacities are 2,213 entries, 75 nonempty columns and 120 nonempty rows per
PE. All blocks in this fixture are nonempty. Listed SDK arrays consume
16,920 bytes/PE; this omits code, descriptors, scalars, imported state and
stack. Compile-time resource qualification remains mandatory.

## Independent offline qualification

Manifest SHA-256:
`4df33cf91273f4834964098411fffcdfcd415b27d2e0f059542274308c0d70f7`.
Array bundle SHA-256:
`165f7744a9caa7070a1bd985b3c4cb632e06d5de36c2d1b44646ddae8bc4a0f0`.
Bundle size: 5,807,453 bytes. All native matrix coordinates and coefficient
bits were independently reconstructed, as were both vector layouts and the
6,000 exact dyadic product sums and absolute-product sums.

Host tensors are `[height,width,extent]`; the wire uses column-major order.
Native u16 arrays use one scalar in the low16 bits of a host u32 word with
MEMCPY_16BIT. They do not use the custom kernel's two-lane packed format.
Preserve all readback bits, and mask only the undefined upper16 bits when
checking native16 echoes.

The numerical acceptance rule is exact:

`abs(captured_FP32 - exact_sum(H32*x32)) <= (117/16777099)*sum(abs(H32*x32))`.

The source-path bound includes one product, up to75 local additions, one
north/south merge and up to40 final additions. A fused product-add introduces
no larger error under the stated model. Frozen common dyadic granularity
(minimum exponent -82) and absolute-sum bounds exclude subnormal intermediate
values and overflow under normal FP32 round-to-nearest arithmetic. Exact
integer/Fraction validation is authoritative; outward FP64 fields are
descriptive. Correct scheduling and actual compiler arithmetic remain
empirical assumptions tested by the run, rather than inferred from this bound.

## Prospective operation

One SSH process into the fresh namespace
`/home/ubuntu/qeq-sdk-native-water-20260910-v1`. Authenticate package, image,
helper and fixture; require2GiB available VM memory and1GiB free disk before
compilation. Compile once within600seconds. Use47-by-27 fabric dimensions,
offsets4,1, one memcpy channel, zero east/west width buffers and no
`--out-routes` flag.

The static-memory gate checks exact compiled parameters and all stored ELF
images, including I/O images. Shared compute images are allowed; file count
is not a PE count. Program-header destination-token decoding is reported as
an inference, not a certified coordinate format. Allocated low-address
sections and load segments must fit48KiB. Dynamic stack and actual complete
destination execution remain separate from this static check.

Conditionally run one simulator session within900seconds, with trace
suppression, owned-process timeout handling and bounded evidence retrieval.
The same absolute05:00UTC deadline applies. No retry and no old namespace
modification. Do not run concurrently with another VM experiment in this task.
Operation counters are assigned before command entry. If a deadline check
refuses a process, use the command receipt to distinguish a requested attempt
from an actual compiler/runtime invocation; the counter alone is insufficient.

Upload the matrix once and verify its full echo. Initialize output to a
finite sentinel once and verify it. Retain the prior protocol's clock-enable
setup call without reading any timestamps. Execute `s,t,s,t`, checking each
input before and after its call and saving each output before validation.
Do not clear output between calls; the kernel's own reset must work.
Validate every call immediately and stop later calls on any failure. Finally
verify the matrix echo again and stop the one simulator session.

All completed downloads are saved immediately; failed download buffers are
saved as explicitly incomplete evidence. Host-stage receipts distinguish a
pending transfer from a pending entrypoint if the wall-time bound expires.
Require zero trace files for a successful operation. Temporary-directory
files remain outside retrieval inventory scope; excluded payload identities
are remote-reported metadata and are never labelled locally byte-verified.

## Acceptance and claims boundary

Require4 successful scalar calls and12,000 output values within the exact
prospective bound, correct matrix/input echoes, full raw custody, clean stop,
zero trace files and independently audited actual results. Bit-identical
repeats are diagnostic; each legal accumulation order is accepted by the
same fixed bound. A pass does not qualify arbitrary empty-block workloads.

The custom correctness kernel performs a second full-CSR diagnostic product.
Native SDK-input correctness and custom paired correctness alone cannot
support a speedup claim. Production timing needs equal work, explicit reset
and completion boundaries, a competent batching control, resident ownership
conversion where required, and ultimately full verified solve evidence.
