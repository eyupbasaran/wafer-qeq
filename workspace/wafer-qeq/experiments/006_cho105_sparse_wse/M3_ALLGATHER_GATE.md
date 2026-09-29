# M3 Gate A implementation: exact 2-D allgather-store

## Purpose

This communication-only program answers one question before M1 is modified:
can a 15x7 WSE mesh reproduce M1's 210-slot global direction vector with only
store/move operations?  The input is the exact frame-zero Jacobi-PCG direction
`p0=M^-1 b`, computed by the host with the same two explicit f32 roundings as
M1 and uploaded as one `(p_s,p_t)` pair per owner PE.

No SpMV, dot product, PCG recurrence, convergence decision, or charge
reconstruction is present in this gate.

## Fabric Simulator outcome

Two separate deterministic SDK 2.10 Fabric Simulator replications passed.
Every one of the `105 * 210 = 22,050` returned f32 slots matched the host
oracle bit for bit, both corrected timestamp envelopes were 6,888 cycles, and
both raw simulator runs ended at 141,806 total cycles.  The complete result
JSON files are byte-identical.  See `M3_ALLGATHER_RESULT.json` for source,
compiled-tree, SDK, input, and raw-artifact hashes.  The compact record's
SHA-256 is `c9be619fbe73d67472c00b10bab464b80753b3372ce7450421a03817a88f1c31`.

The WSE-3 compile gate caught and resolved two integration constraints before
the passing build: SDK memcpy reserves local task IDs 21--23, and dynamic DSD
base addresses require tensor-pointer casts.  The frozen passing source uses
task IDs 14--16 for the exchange and 17--20 for the vendored synchronization
allreduce.

## 20-stage schedule

The implementation uses the alternating static directional routes from the
SDK 2.10 four-neighbor stencil.

### Horizontal phase: 14 stages

At horizontal stage `k` (zero based), a PE sends the already resident owner
pair at column `px-k` east and the pair at `px+k` west when those owners and
neighbors exist.  It receives owners `px-k-1` from the west and `px+k+1` from
the east directly into those owners' two final M1 slots.

After 14 stages, every PE holds the 30 words owned by its physical mesh row.
Each owner word has crossed every required horizontal edge exactly once.

### Vertical phase: 6 stages

The same pipeline is repeated over rows.  A row block is sent as its 15-word
s segment followed by its 15-word t segment, because those are the two
contiguous segments in M1 packing.  Receives land directly in the final owner
row.  After six stages every PE holds all seven row blocks.

Payload instructions are `mov32`; f32 addition, multiplication, FMA, and
reduction are absent from the timed exchange.  Integer rank and stage
arithmetic controls placement.

## Exact traffic control

For two f32 words from each of 105 owners, a spanning-tree allgather requires

```text
2 * 105 * 104 = 21,840 payload word-hops.
```

The frozen vendored M1 allreduce routes 1,154 link traversals per lane, not the
208 ideal reduce-plus-broadcast lower bound.  Its 210-lane vector replication
therefore routes

```text
210 * 1,154 = 242,340 payload word-hops.
```

The resulting 11.096x payload ratio is a traffic fact, not a cycle, latency,
energy, or hardware-speedup claim.  Headers, queue effects, control wavelets,
task scheduling, blocking portal completion, and simulator shutdown are not
included in either payload count.

## Acceptance gate

A simulator run passes only if:

- all 105 status records match the frozen ABI;
- all 22,050 returned f32 slots equal the host oracle bit for bit;
- the corrected timestamp envelope is positive;
- the result reports the 21,840-word-hop model and explicitly declines to
  infer speedup.

The allgather replication requirement is complete.  The matched frozen-M1
exchange-only control has since passed twice at 5,894 timestamped cycles.  The
exact schedule's 6,888-cycle result is therefore 994 cycles slower despite its
90.988% lower payload word-hop count.  The equal-payload snake arm subsequently
passed twice at 25,455 cycles, 3.696x the 2-D schedule.  See
`M3_EXCHANGE_COMPARISON.md`; Gate B now replaces only M1 `gather_p` and checks
the complete one-update state.
