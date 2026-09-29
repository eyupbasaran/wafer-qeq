# Paired CHO operator, milestone 1

This is an additive source preview, not an auxiliary solver, compiled-fit result,
native arithmetic qualification, or performance result. The parent is the frozen
CHO105 ABI5 source manifest
`1f46c4313f36c60d36b6511b1263dc9adac4cb674f39b2c5bf644aefc61878bb`.
The complete 105-row matrix, 35 owner modules, geometry 7 by 5, ownership of three
consecutive rows per PE, allreduce sources, routes, queues, and task IDs stay fixed.

## H entrypoint

`start` performs one matrix traversal on one or two active vectors. Its input is
six FP32 bit words, `[s0,s1,s2,t0,t1,t2]`. `run_config` is three u32 words:
`[epoch, arithmetic, mask]`, with sequential epochs 1..825, arithmetic 0 for
separately rounded naive rows and 1 for separately rounded Neumaier rows, and
mask 1, 2, or 3 for s, t, or both. Every PE must call the same entrypoint. MAX
precheck plus ADD readiness propagates configuration disagreements before gather.

The active replica is atom-major/interleaved. One lane uses 105 words, owner
messages of three words and row messages of 21 words. Both lanes use 210 words,
owner messages of six words and row messages of 42 words. Mask 2 packs only t;
it does not communicate or compute a dummy s. All 210 backing words reset before
each admitted H. Inactive inputs are ignored; inactive output slots remain the
`0xdeadbeef` sentinel. Each active lane retains forward CSR product/add order.
The coefficient/column traversal is shared; arithmetic products are still paid
once per active vector. This distinction is essential: the retained auxiliary
trace has 113 useful products and a prospective 60 traversals, not 60 products.

The existing asynchronous two-stream retirement logic is preserved. Descriptor
lengths and offsets change only before a new gather begins, after preceding
send/receive callbacks have retired. No scalar DSR2 arithmetic runs during it.
H lifecycle counts exclude SUM calls. An error is sticky across both interfaces;
this preview does not authorize retrying a failed operation in the same session.

H status has 18 words: the parent 16 fields retain their meanings except row,
term and owned-echo counts now count active lanes; field 15 is ABI 7; fields
16 and 17 are mask and active width. Guard captures contain four FP32 words.
PRECHECK is `[epoch,arithmetic,mask,error]` MAX. READY/DONE are
`[1,epoch,mask,error]` ADD. Root time boundaries are the same READY/DONE hooks;
no timing result is claimed. Global replica sampling alone will not prove every
gathered word on every PE.

## Independent guarded SUM entrypoint

`start_sum` reads two scalar FP32 bit words and performs one ADD of
`[value_s,value_t,1,error]`. It exports all four words and an eight-word status:
started, completed, local errors, cumulative calls, census, root hook count,
callback count, ABI 7. The expected census is 35 and error lane zero. Both
scientific values must be finite normal or zero; callers represent an inactive
lane by positive zero. There is no invented cross-lane arithmetic or packed
scalar-dot reassociation. Each lane uses the existing SDK 7x5 association.

This interface assumes uniform collective invocation, as does the original SDK
primitive. It does not establish that an eventual auxiliary state machine makes
the same per-lane convergence/refinement decisions. That integration is explicitly
outside this milestone. A guard failure retains output/status and forbids further
use of this session. No SUM call is allowed while H/gather is active.

## Qualification and limits

Offline tests cover packed ownership and exact stage message copying for width
switches, active-mask/reset behavior, per-lane FP32 arithmetic order, four-word
SUM association/census, and source preservation. The message model is not a
flit-level simulator and does not establish hardware queue progress. Native
compile, four-word SUM, consecutive H/SUM operations, all output bits, resource
fit, and timing still require new evidence.

The second global replica costs 420 payload bytes in CHO105 (12,000 at N=3000).
Other extra local arrays/captures/scalars and compiler-generated code remain to
be measured in ELF. Removing the resident solver makes this component a
favourable fit probe, not proof that a complete two-RHS auxiliary solver fits.
The measured parent ABI5 compute static end was at most 27,696 bytes; its I/O
image maximum 35,952 is a different quantity. Neither predicts this preview's
compiled footprint. No scientific matrix solve or remote operation is included.
