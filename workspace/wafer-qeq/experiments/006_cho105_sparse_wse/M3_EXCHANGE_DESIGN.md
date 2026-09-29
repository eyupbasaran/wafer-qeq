# M3 design: exact vector-exchange ablation

## Experimental question

M1 deliberately obtains a 210-float global vector by allreducing a zero-filled
210-float contribution from every PE.  M3 asks whether replacing only that
copy operation with a store-only allgather reduces simulated cycles while
leaving all QEq arithmetic, scalar reductions, stopping decisions, and host
gates unchanged.

The first comparison has three arms:

1. frozen M1 zero-filled full-vector allreduce;
2. exact 2-D row/column allgather-store;
3. exact Hamiltonian-snake allgather-store.

Every arm materializes the same two values for each of 105 owners in the same
210 slots.  The ELL row multiply still visits sorted slots, and all recurrence
scalars still use the frozen SDK allreduce.  The desired control is therefore
bitwise identity of the exchanged vector and, subject to signed-zero
normalization, the complete one-update state.

The 2-D exchange-only arm is now measured: two separate deterministic Fabric
Simulator replications passed bitwise validation of all 22,050 returned slots
at 6,888 corrected timestamp cycles.  The matched frozen-M1 allreduce control
also passed twice at 5,894 cycles.  The exact arm therefore takes 994 more
implemented-path simulator cycles despite routing 90.988% fewer payload word-
hops.  The equal-payload Hamiltonian snake also passed twice at 25,455 cycles,
3.696x the 2-D result.  See `M3_ALLGATHER_RESULT.json`,
`M3_ALLREDUCE_CONTROL_RESULT.json`, `M3_SNAKE_RESULT.json`, and
`M3_EXCHANGE_COMPARISON.md`.  The three-arm gate establishes that traffic alone
is not a latency model; the snake comparison changes task/message structure as
well as dependency depth, so it is not a pure diameter coefficient.

## Corrected baseline traffic

The ideal reduce-plus-broadcast tree lower bound is 208 link traversals per
lane, but the unmodified SDK 2.10 module used by M1 does not take that route.
For each payload lane its source routes are:

| Phase | Data-link traversals per lane |
|---|---:|
| row reductions | 735 |
| column reductions | 315 |
| broadcast | 104 |
| **total** | **1,154** |

Thus one 210-lane vector replication routes 242,340 f32 word-hops.  A store-
only allgather needs each owner's two words to cross a 104-edge spanning tree,
or `2*105*104 = 21,840` word-hops.  This is an 11.096x vector-payload ratio.

Keeping the 14 scalar lanes of a continuing ordinary update unchanged gives:

| Region | Frozen M1 | Exact allgather | Modeled reduction |
|---|---:|---:|---:|
| continuing ordinary update | 258,496 | 37,996 | 85.30% |
| continuing refresh update | 505,452 | 64,452 | 87.25% |
| complete M1 frame-zero call graph | 13,343,702 | 1,877,702 | 85.93% |

These are exact payload counts from source routes and the frozen call graph.
They exclude headers, control wavelets, teardown, completion barriers,
backpressure, local task work, and cycles.  No speedup is inferred from them.

Naive pairwise sparse XY unicast is not the first arm.  The 2,074-edge fixed
union has Manhattan-distance sum 14,037 under the current atom mapping, so
bidirectional two-RHS data alone costs 56,148 word-hops before headers and
completion.  That is much better than the current allreduce but 2.57x the
exact full allgather, despite delivering fewer final values.  Sparse exchange
becomes attractive later with shared multicast routes or graph-aware mapping.

## 2-D allgather-store

The correctness-first implementation uses directional nearest-neighbor
streams and no f32 arithmetic:

1. Every PE stores its local `(p_s,p_t)` at its row-major owner slots.
2. The row phase propagates owner pairs east and west until every PE holds its
   30-word row block.  Each owner pair crosses each of the 14 row links once.
3. The column phase propagates each 30-word row block north and south until all
   seven blocks occupy their final 210 slots on every PE.  Each row block
   crosses each of the six column links once per physical column.
4. A completion phase prevents the unchanged ELL traversal from starting
   early.  If the first version uses a one-lane allreduce barrier, its 1,154
   payload word-hops and cycles must be reported rather than hidden.

The maximum dependency depth is 14 horizontal plus six vertical propagation
stages.  The existing 210-float `global_vector` remains; temporary pair and
30-word block buffers are allowed for the correctness version.

## Snake control

A compile-time Hamiltonian snake gives every PE a physical predecessor and
successor.  Pairs propagate in both directions and receivers infer owner rank
from path position and stage.  It has the same 21,840 payload word-hops and
same final vector as the 2-D arm, but up to 104 dependent stages.  The comparison
therefore separates equal logical traffic from path diameter and task overhead.

The implemented snake passed two deterministic simulator replications with all
22,050 slots bitwise correct and 25,455 timestamped cycles in both runs.  Its
3.696x cycle ratio versus 2-D is an equal-payload schedule-shape result: the
arms also differ in message granularity, task activations, and dynamic owner
mapping, so the number cannot be assigned to diameter alone.

## Staged gates

### A. Exchange only

- Use the exact frame-zero initial PCG direction, not the M0 final vectors.
- D2H all 210 slots on every PE.
- Require bitwise owner/rank placement and completion metadata.
- Repeat each arm twice.
- Timestamp only exchange and any explicit completion barrier.

### B. One update

- Replace only M1 `gather_p`.
- Require the same global vector, local `Ap`, recurrence scalars, `x`, fresh
  residual, and next direction as the frozen diagnostic.
- Preserve the M1 scalar-reduction and ELL order.

### C. Full frame zero

- Use the frozen M1 tolerance and replacement settings.
- Require identical statuses and independent residual/charge/KKT/observable
  gates, even if benign contraction differences prevent bitwise equality.
- Timestamp exchange phases separately from the full solve.

### D. Trajectory and scale

- Repeat across all 16 frames at the M2 gate-safe tolerance.
- Compare cold and temporal starts without changing exchange semantics.
- Extend to replicated 210-, 420-, and 840-atom systems before a scaling claim.

`M3_EXCHANGE_MODEL.json` is the machine-readable traffic record.  A publishable
systems claim requires measured simulator cycles for all exact arms and later
physical WSE-3 validation; the model alone is not that claim.
