# Concurrent bit-cut protocol: independent review

2026-09-10. Pre-implementation assessment based on the preserved paired SpMV
kernel and authenticated installed SDK 2.10 `message_passing.csl`. No SSH,
compiler, simulator or physical-device execution by this reviewer.

## Selected schedule

Assign each directed non-self peer batch `(source,destination)` to
`phase = 2*lsb_index(source XOR destination) + source_bit_at_that_index`.
For a given phase all senders have one bit value and all receivers have its
opposite. A PE therefore has a single role for the complete phase. Each sender
chains its destinations; each sink drains its known count of incoming messages
without requiring a predetermined source order.

| Phase | Directed batches | Sending PEs | Receiving PEs |
|---|---|---|---|
| 0 | 0→1, 0→3, 2→1, 2→3 | 0, 2 | 1, 3 |
| 1 | 1→0, 1→2, 3→0, 3→2 | 1, 3 | 0, 2 |
| 2 | 0→2 | 0 | 2 |
| 3 | 2→0 | 2 | 0 |

All ten existing peer batches occur once. The four phase barriers per epoch
equal the prior source-serialized schedule. The earlier considered strict
vertex-disjoint matching would have required six phases; it is not the selected
schedule. Bit cuts are a standard scheduling construction, not a novelty claim.

## Endpoint progress argument and its limits

The installed SDK synchronously writes a send header and synchronously reads a
receive header before starting their respective asynchronous payload operation.
Posting a receive on every PE before issuing sends could block all progress.
The selected roles avoid that cycle: a sender never waits in a receive-header
read, and a sink can keep draining without issuing a send. Sinks must accept
either eligible source first. A source-order-specific receive policy would
reintroduce avoidable backpressure dependencies.

The endpoint argument is not a proof of arbitrary fabric routing progress,
packet arbitration, fairness or message atomicity. Multi-source contention at
the same sink is part of the new simulator gate. Successful application output
does not independently qualify every route or traffic pattern.

The initial scalar barrier follows `mp.init()` on every PE. Each PE enters each
later scalar barrier only after its own send/receive payload callbacks have
completed. The preserved allreduce uses queue2, color8, DSR1 and tasks17–20;
MP uses bank14, queues4/5 and application callbacks9/10. Memcpy retains its
previous fixed reservations. Automatic DSR allocation still requires compilation.

## Required receive invariants

- RX is nine u32 application words, poisoned before each receive and not reused
  before its payload-completion callback. TX remains unchanged until completion.
- Frozen sender counts remain one to three paired entries. The SDK's header
  controls receive length without an application capacity argument; a slot
  check after receiving cannot prevent an oversized packet from overrunning RX.
- Range-check the first destination slot before indexing `expected_source`.
  The inferred source must be eligible for this phase, have a nonzero expected
  count at this sink, and have no previously completed packet in this phase.
- Validate every expected triple's epoch, slot, source and duplicate bitmap;
  validate the poison tail implied by that source's expected count. Do not
  assume the library returns payload length or authenticated source identity.
- Count physical receive completions regardless of whether the application
  accepts a packet. Drain exactly the precomputed message count. Waiting until
  the accepted-source bitmap is complete can hang after a duplicate/bad packet.
- Preserve invalid packets in an arrival-indexed trace where practical. A
  source-indexed trace alone can overwrite the first copy of a duplicate.
- Invalid data must not skip outstanding expected communication or collectives.
  Host acceptance requires all error counters zero and complete bitmaps.

These conditions support bounded valid-fixture correctness. They do not claim
robustness against arbitrary malformed or oversized messages.

## What this experiment can establish

Two phases enable two sending PEs without a source-owner global barrier between
their batches; both sinks receive from two possible sources. This tests a
multi-source-eligible protocol and any-source reception. Successful outputs and
phase/role traces alone do not prove that payload transfers overlapped in clock
cycles. That stronger statement requires separately interpreted timestamped
fabric events or an explicit equivalent observation.

The tiny matrix, ownership, two RHS vectors, three epochs, paired local/remote
arithmetic and exact rounding references must remain fixed. Transport arrival
order must not affect the post-halo CSR summation order. A numerical difference
from the previous result is a failure unless it is the already frozen one-word
split-versus-original-order difference.

No timed comparison is planned in this gate. Future speed comparisons need the
same correctness/diagnostic instrumentation, complete transfer and collective
costs, identical matrix/ownership and numerical work. The diagnostic full-CSR
pass is extra work; neither variant is a production PCG kernel. This tiny result
cannot demonstrate water3000 scaling, a complete solve or chemistry speedup.

## Independent host tests

`review/local-evidence-v3/result.json` records 13 passed tests against driver
SHA-256 `e6279bca5cfff5e51a981d0702fa298eb9efd2b7393cb4a5bd1066840923170f`.
The tests derive schedules from the explicit phase table above, rather than
calling the driver's phase function for their expected outputs. Numerical
expectations reuse the previously reviewed independent exact-rational graph
oracle. Valid reversal of either source's arrival at each of the twelve
two-source sink/epoch cases is accepted. Malformed masks, completion state,
source labels, payloads, dtype/shape, readback poison and captured corruption
are rejected without relying on a real SDK runtime.

The unchanged fixture has nine nine-word packets (three entries) and one
six-word packet (two entries), source1→destination0, in each epoch. Its halo
counts are [8,6,9,6], totaling29 unique imported entries per epoch. Therefore the
device gate covers two- and three-entry receives, but not one-entry receives.
The tests directly corrupt the real six-word packet's poison tail in every
epoch. They also retain an additional synthetic six-word host-validator control
that shortens a different packet in memory; it does not change the device fixture.

An earlier prose statement incorrectly said every packet had nine words. The
independent graph oracle and passing tests already used the correct six-word
packet. Only that manual coverage statement was wrong; it was corrected after
rechecking the exact pinned fixture and adding the direct-tail regression.

Final source read: PE SHA-256
`dce7fc3ec84f830a6cb7ba4ddcd4cde98a4bfb1c4f503bdd1a9477dafde6ee1d`.
The implementation advances physical receive count before validation, guards
slot/source indexing, preserves duplicate packets by arrival index and keeps
the first eligible source-indexed packet. The next receive depends only on the
remaining physical count. Arithmetic is unchanged from paired SpMV. No concrete
source blocker was identified; fabric progress remains the simulator gate.
