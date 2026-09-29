# M4 design: graph-selective row-spine multicast

## Question

Can WaferQEq exploit the fixed-union chemistry graph to avoid delivering every
PCG direction value to every PE, while preserving the accepted 20-stage
nearest-neighbor schedule shape and the exact ordered-f32 QEq arithmetic?

M4 is an additive experiment. It does not modify M1, M2, M3, Gate E, or any
sealed evidence.

## Why this primitive

Naive pairwise XY exchange is the wrong baseline for CHO105. Its 2,074
undirected union edges have Manhattan-distance sum 14,037 under the current
row-major mapping, so bidirectional exchange of two RHS values costs 56,148
payload word-hops. That is 2.57 times the 21,840 word-hops of the accepted
exact 2-D allgather.

M4 instead shares paths among consumers of the same owner value. For owner
`j`, the terminal set is:

```text
{j} union {destination i whose fixed-union ELL row contains j}.
```

The deterministic route is:

1. In `j`'s physical row, create a horizontal spine over the smallest column
   interval containing every terminal column.
2. In each terminal column, branch north and/or south only as far as the most
   distant terminal in that direction.
3. Direct every edge away from `j`.

The horizontal spine is a path. Each vertical branch intersects it exactly
once, and branches in different columns are disjoint. Therefore the route is
a tree rooted at `j`. The union over all owners is a persistent multicast
schedule for the 16-frame fixed-union graph.

## Host-qualified CHO105 schedule

`m4_sparse_schedule.py` builds and validates the schedule from the
manifest-backed dataset. The canonical schedule fingerprint is:

```text
8dab953f6ba2feb7e2dcbd2b999004932a98422ff0533021110641b6c2e510d3
```

The host qualification derives:

| Quantity | Exact value |
|---|---:|
| fixed-union undirected edges | 2,074 |
| directed ELL dependencies | 4,148 |
| terminals including owner roots | 4,253 |
| horizontal owner-edge events | 1,466 |
| vertical owner-edge events | 4,822 |
| total multicast tree edges | 6,288 |
| two-f32 payload word-hops | 12,576 |
| exact allgather payload word-hops | 21,840 |
| payload reduction | 42.4176% |
| nonempty packed vertical batches | 551 |
| median / maximum owners per vertical batch | 9 / 15 |
| tree PE-owner memberships | 6,393 |
| transit-only memberships | 2,140 |
| maximum owners resident at one PE | 98 of 105 |

Nearly all traffic reduction is vertical: horizontal pruning removes only four
of 1,470 horizontal owner-edge events. The result supports a
sparse-communication mechanism, not a sparse-memory claim.

The host test suite replays all 14 horizontal and six vertical stages. It
requires send-before-forward causality, unique delivery, exact sender/receiver
mask pairing, terminal coverage, and final membership equality. It also
materializes the sparse vector, requires raw-bit `+0.0` in every absent slot,
and reproduces the independent ordered-f32 SpMV oracle bit for bit.

## Three accounting layers

These quantities must not be conflated:

1. **Payload word-hops.** M4 routes 12,576; exact allgather routes 21,840.
2. **Logical paired transfers.** Treating each S/T owner pair or row block as
   one logical message gives 2,017 for M4 and 2,100 for full allgather.
3. **Physical DSR operations.** The proposed M4 packs S and T into one
   contiguous `2*k`-word vertical operation. The accepted M3 source sends its
   vertical S and T blocks separately, so its source-derived count is 2,730
   DSR operations, not 2,100.

Payload is not a latency model. Headers, task activations, dynamic DSD setup,
packing, queueing, completion, and synchronization remain unmeasured until the
device gate.

## Device experiment: isolate pruning from packing

A two-arm comparison between accepted M3 and packed M4 would confound graph
pruning with message packing. The M4 device image therefore needs two primary
arms that share the new machinery:

- **P — packed exact:** full horizontal propagation and all 15 owner bits in
  every valid vertical row-block transfer;
- **S — packed sparse:** the canonical graph-selective bounds and masks.

Both arms:

- use one compiled image and the same colors, queues, tasks, buffers, timers,
  and ordered-f32 SpMV;
- pack S owners followed by T owners into one contiguous `2*k`-word buffer;
- execute 14 horizontal plus six vertical stages;
- materialize values in the frozen `[S owners, T owners]` 210-slot packing;
- expose exchange-only and exchange-plus-SpMV timestamps.

The accepted M3 arm remains a historical and requalification anchor. If
resources permit, a third legacy arm may be included in the same image, but P
versus S is the causal comparison for graph pruning.

For a vertical mask with popcount `k`, owners are scanned from low to high bit:

```text
send_buffer[0:k]   = S(owner_ids)
send_buffer[k:2*k] = T(owner_ids)
```

Both memory and fabric DSD lengths are set to `2*k`. A zero mask skips the
operation; the device must never issue a zero-length fabric move.

## Correctness order

Timing is uninterpretable until all earlier checks pass:

1. source, dataset, SDK image, compiled tree, and schedule hashes match;
2. every PE reports the complete path/status ABI;
3. every sender mask equals the adjacent receiver mask;
4. every predicted present slot equals its owner pair as raw `uint32`;
5. every predicted absent slot remains raw `+0.0`;
6. every ELL-required owner is present;
7. local `Ap` matches both the independent ordered-f32 oracle and the packed
   exact arm bit for bit;
8. every exchanged chemistry value is finite;
9. two fresh simulator replications reproduce scientific arrays and cycles.

Agreement between P and S alone is insufficient; both could share a defect.

## Decision gate

CHO105 is a deliberately hard first case because the union graph is dense and
some PEs receive 98 of 105 owners. The first device result is a mechanism and
model-discrimination gate:

- if S is faster than P, integrate S into one PCG update;
- if S is correct but not faster, retain the negative result and next reduce
  task/packing overhead or improve graph-to-mesh mapping;
- do not integrate into the full solver merely because payload falls;
- do not claim a general chemistry speedup from this one size.

The flagship claim requires legitimate larger interacting systems, an
analytical latency model that predicts the P/S crossover before timing, and
eventual physical WSE-3 validation.
