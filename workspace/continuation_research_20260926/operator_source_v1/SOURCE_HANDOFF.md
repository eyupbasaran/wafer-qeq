# Full 3000-row matched operator candidate

26 September 2026. Source construction and host replay are complete. Native
compilation, linked-memory admission and execution remain separate gates.

## Workload

The same frame-997 geometric 40-by-25 ownership map gives each PE three complete
matrix rows. Both arms apply the same rounded H32 matrix, in the same increasing
permuted-column order, to q55 and then q48. Each multiply and addition is an
explicit synchronous FP32 operation. Each row uses Neumaier accumulation.
This scalar arithmetic is a correctness baseline; its competitiveness with
natural CSL/SDK arithmetic has not been established.

The dense arm copies all 3000 vector words to each PE. The sparse arm first
gathers each physical row's 120 words, then forwards pruned row packets through
the columns. Synchronous contiguous run descriptors pack, forward and scatter
words. Both arms use TX microthread 2, RX microthread 4 and separate send/receive
DSRs. A local stage advances only after both streams retire. Descriptor copies
execute outside asynchronous transfers and reload both copy DSRs.

There is one RHS and one resident `start` call. The host loads six input words
per PE (three q55 words, then three q48 words) and run_config=[1,0]. It does not
write matrix or metadata arrays. Immutable data remain in place through both
operator applications. Static arrays are exported for initial/final readback,
not for mutation during the resident call.

## Correctness lifecycle

1. A BOOT agreement admits all 1000 owners before setup starts.
2. Each owner checks its CSR; sparse owners also verify masks, counts, ranks and
   every descriptor entry against the exact mask-derived map. A SETUP agreement
   distributes any local error before communication is admitted.
3. Each operator application checks its current owned vector words and performs
   a global READY error agreement. Valid values are finite normal FP32 values or
   zero. Signed zero is canonicalized to positive zero on transport in both arms.
4. Sparse reception checks packet epoch, source band, length, destination bounds
   and exactly-once slot coverage. Both arms check received values and owned
   echoes; all FP32 row arithmetic checks its outputs. An error remains sticky.
5. A DONE agreement precedes the next input. After the second DONE, the host
   reads all outputs, lifecycle, counters and timestamps. H1 cannot be skipped
   in a successful lifecycle.

The selected fault model assumes correct hardware word copies and authenticated
static storage. These checks do not prove resistance to arbitrary post-validation
memory corruption. The independent output oracle and static-array readbacks are
additional acceptance evidence.

## Measurement scope

`root_time[0:3]` is stamped at the root before the BOOT broadcast, so every PE's
setup follows this point. `root_time[3:6]` is stamped at the root before the final
DONE broadcast, after every PE has completed its second set of rows. This common
bracket includes the first broadcast, setup, two complete operator applications
and their agreements. It excludes the initial entry guard/configuration checks,
six output-sentinel stores, host transfer, initial reduction before its root
broadcast and delivery of the terminal broadcast. Report this exact scope.

`time_words` contains ten local timestamp triplets: before setup, after local
setup, after admitted setup; then begin/gather-complete/rows-complete for H1 and
H2; finally after local terminal DONE completion. Never subtract absolute clocks
from different PEs. H1/H2 begin-to-gather intervals include input checks, buffer
reset and READY admission. Gather completion is stamped after local transport
validation. Row intervals include checked arithmetic.

Sparse transport counters are reset at the beginning of H2. H1 stage counts,
posted/retired agreement and coverage are checked natively before proceeding;
the final host-side exact traffic-counter census covers H2 only. The cumulative
common counters cover both applications.

## Frozen source and test evidence

- Dense manifest SHA-256:
  `d6947ed068ce1703450901c6e6571d437da7f09d765267eb786eeea049d1e69b`.
- Sparse manifest SHA-256:
  `61bd63606db44cc1cc217b8d986e02b06b5b2c8942287dedeaae30f09c2b30c6`.
- Bounded tests result SHA-256:
  `26f7bd6af144a73325c4b85a5374751132d85f40a1f76f5270ab61b19a6010d9`.

Five local tests passed in 2.329 seconds of wrapper wall time. They verify both
full-grid transport replays, all compact output words, source identities, CSR
column-map equivalence and increasing order, duplicate-store rejection and
source resource/lifecycle invariants. The sparse replay has 1,165,210 link words
for each input. This synchronized host replay is one scheduling order and does
not establish native queue liveness, native output correctness, performance or
fit. Every actual linked image must fit the 48,128-byte admission bound.

Candidate-v1 files must remain unchanged. A compiler or correctness correction
requires a fresh candidate version with its own identities and validation.
