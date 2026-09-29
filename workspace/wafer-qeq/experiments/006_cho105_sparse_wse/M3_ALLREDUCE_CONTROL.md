# M3 control: frozen-M1 zero-filled vector allreduce

## Experimental role

This program is the matched control for the exact 2-D allgather-store gate.
Both arms receive the same exact CHO105 frame-zero `p0=M^-1b`, start with one
two-f32 owner pair per PE, produce the same 210-slot M1 vector on every PE,
use the same 15x7 rectangle, synchronize clocks before timing, and apply the
same corrected timing envelope and bitwise host gate.

Only the payload exchange differs:

- exact arm: nearest-neighbor store/move pipeline;
- control: frozen M1's zero-filled 210-lane ADD allreduce.

## Corrected traffic

Source inspection of the unmodified SDK 2.10 route gives 1,154 data-link
traversals per lane: 735 for row reductions, 315 for column reductions, and
104 for broadcast.  The control therefore routes

```text
210 lanes * 1,154 traversals/lane = 242,340 f32 word-hops.
```

The exact arm routes 21,840 word-hops.  The 11.096x ratio is payload traffic,
not measured speedup, latency, energy, or WSE-3 hardware performance.

## Unavoidable semantic difference

The exact arm is a bit-preserving store-only operation.  The frozen route is
an f32 ADD reduction.  Each lane has one nonzero owner contribution and 104
zero contributions, so the finite nonzero CHO frame-zero payload is expected
to survive bitwise and is required to do so by the host gate.  This does not
make the allreduce a general bitwise allgather: signed zero, NaN payloads, and
other exceptional bit patterns can change under f32 addition.

Completion is also structurally different.  The exact arm completes its
20-stage local receive state machine and unblocks the portal.  This control
timestamps the vendored allreduce callback after its own reduction/broadcast
teardown.  No extra completion allreduce is added to either timed arm.

## Acceptance

A control run passes only if:

- all 105 status records identify the vendored callback completion;
- all 22,050 output slots match the shared host oracle bit for bit;
- the corrected timing envelope is positive;
- the result records trace suppression, 242,340 payload word-hops, and no
  inferred speedup.

## Fabric Simulator outcome

Two separately executed deterministic SDK 2.10 Fabric Simulator runs passed.
Both returned byte-identical scientific JSON, bitwise-correct values in all
22,050 slots, and the same 5,894-cycle corrected timestamp envelope.  Their
raw simulator totals were 140,973 and 140,966 cycles; the seven-cycle shutdown
difference is outside the measured envelope.

The matched exact allgather takes 6,888 cycles.  Thus the first exact schedule
routes 90.988% fewer payload word-hops but takes 994 more implemented-path
simulator cycles, or 16.865% more with the control as denominator.  This is a
negative speed result for that schedule.  It demonstrates that payload traffic
alone is not a latency model; it does not establish which omitted mechanism
causes the gap.

The compact record is `M3_ALLREDUCE_CONTROL_RESULT.json` (SHA-256
`0629b272789dc865fc57a57d7114e1ca0da4cd8e444917d7736b552d27b433a6`).
See `M3_EXCHANGE_COMPARISON.md` for the matched interpretation and next gates.
Neither simulator arm establishes hardware performance.
