# Canonical-row Kahan on the preserved native 8x8 mapping

## Decision

**Feasible as a new ordered arithmetic/transport derivative; not a drop-in use of native partial sums.** Two FP32 words per row are sufficient to carry the exact canonical CSR Kahan state across the eight column blocks. No matrix remapping or raw-product buffer is necessary. New source, liveness, compilation, memory and actual bit-replay gates remain required. No performance or full-checkpoint bit-equivalence is established here.

This review performed one authenticated structural scan only: no H products, solver, reference, compiler, simulator or network calls. Its preserved watchdog receipt reports 0.2310439 whole wall seconds and 0.203125 child CPU seconds.

## Exact structure and storage floors

The frozen principal192 matrix has 7,180 unique coordinates, with all coefficient bits independently decoded from the native CSC buffers and matched against the fixture coordinate inventory. PE `(x,y)` stores rows `24*y .. 24*y+23` and columns `24*x .. 24*x+23`. Its CSC column map is strictly increasing; dense local row identity is `y_rows_init_buf[mat_rows_buf[position]]`.

| Quantity | Exact observed value |
|---|---:|
| Full row length | 6 to 65 |
| Largest row within one 24-column block | 18 entries |
| Largest local column length | 18 entries |
| Largest PE block | 200 entries |
| Nonempty / empty row-block segments | 1,331 / 205 |
| Largest three-row output-owner group | 180 entries |
| Raw products located away from their output owner | 6,289 |
| Largest remote-product count at one three-row owner | 168 |

All 192-by-8 row-block lengths, full row lengths and 8-by-8 block totals are retained in `scan-v1/result.json`.

Dense state for 24 rows costs 192 B; the block's 24 q values cost 96 B. A streaming CSC implementation needs only scalar product/adjusted/updated temporaries beyond that state. Optional buffers would cost 72 B for the largest single row-block's products, 800 B for every product on one PE, 720 B for all three rows at one output owner, or 260 B for the longest full row. These are array/data floors, not complete resident memory estimates.

## Numerical contract

For every row, initialize `(sum, correction)` to positive zero. For every coefficient in ascending global-column order perform five distinct FP32 operations:

```
product    = RN32(value * q[column])
adjusted   = RN32(product - correction)
updated    = RN32(sum + adjusted)
correction = RN32(RN32(updated - sum) - adjusted)
sum        = updated
```

Return `sum`, **not** `sum + correction`. Do not seed the accumulator with chi. The checkpoint adds chi after Hq with a separate FP32 operation. Do not insert additions for empty blocks: forward both state bit patterns unchanged. Do not contract to FMA or reassociate. Interleaving different rows is harmless because their state is independent; ascending local CSC columns and the block sequence `x=0,1,...,7` reproduce each row's canonical CSR order exactly.

Existing ordinary or compensated north/south partial sums cannot recover this recurrence. A block's result depends on its incoming correction and sum; summing previously collapsed partials loses that information. Individually rounded raw products can be reordered into the canonical sequence, but sums of them cannot be substituted.

The exactness statement is conditional on FP32 execution semantics. Preserve signed-zero bits during copying. The earlier Neumaier normal/zero checks do not automatically qualify projected checkpoint q: projection changes the input. Freeze the actual checkpoint input domain and either establish relevant normal/zero intermediate assumptions prospectively or explicitly validate the device's underflow behavior. Never inherit gamma34 or claim compensation must improve accuracy.

## Smallest mapping-preserving transport proposal

The sibling device review proposes the following coherent sequence, still requiring implementation review:

1. Reuse the row-owned-to-native transpose: 56 remote triplets (168 values plus 56 tags), retaining immutable source triplets.
2. Gather each native column's eight triplets into 24 fixed q slots using bitwise north/south copies and an eight-source seen mask. This is not a SUM with zero embedding. Wait for the complete physical north/south reset/teardown, then a common `Q_READY` barrier before DSR reuse.
3. In each of the eight PE rows, carry `{tag, sum[24], correction[24]}` east through seven adjacent links. Each PE updates its local CSC block in order. This gives 56 packets, 2,688 FP32 payload words plus 56 tags.
4. Return `{tag, final_sum[24]}` west through seven links, with each owner extracting its three results. This gives 56 packets, 1,344 payload words plus 56 tags.

The horizontal subtotal is **4,144 words / 16,576 B**, including these tags but excluding q distribution, collective/control traffic and routing overhead. All eight row chains may run concurrently, but a row has eight sequential block stages. This is not the original native parallel reduction schedule.

The 49-word carry packet is 196 B. Reusing it for the 25-word return packet can be valid only after its east send completion and when the final state is no longer needed; a source/receive lifecycle proof must determine whether separate TX/RX/state storage is needed. Fixed physical packet lengths, epoch/phase tags and row coverage must be checked. Errors must not cause a PE to abandon a chain or collectively enter another resource phase while peers are still sending.

The scan's `final_row_scatter_values=168` is only the minimum number of remotely needed output values. It is **not** the dense west-return traffic above. A selective scatter would be another protocol with its own routes, headers and serialization.

## Full checkpoint boundary

Canonical Hq is only one component. With an already prepared denominator, the projected checkpoint has five global SUM dependency phases: two charge-projection means, two gradient-projection means after Hq and chi, then the packet containing fresh-residual squared norm, charge sum and charge L1. Include local products, divisions, square root, projection/subtraction and reset costs. Any initial denominator/setup work included in the operation must be charged separately rather than silently precomputed.

The qualified native allreduce folds each row in order `[7,0,1,...,6]`, then rows in the same order; local three-element reductions also need an explicit contract. The CPU model uses its own contiguous NumPy reduction association. Packing lanes preserves the native primitive's lane association; it does **not** prove identity with the CPU model. Thus a full checkpoint must either implement the CPU reduction association too or declare native reduction arithmetic and independently evaluate its decisions and true quality. Hq bit equality alone is insufficient.

## Resources and alternatives

The preceding reduction-only build's 64 compute static ends are 21,456 to 21,840 B; its maximum among 78 pre-runtime images is 35,952 B. Only `reset_diagnostics()` is reachable in its imported native module. The compiler may eliminate unused arithmetic, so this image does not qualify new Kahan coallocation. A fresh compiled all-image inventory is required; static sections do not establish stack/peak usage.

Resources are tightly allocated. Native tasks 10-20/24-26, common tasks 8/9/22/23, and memcpy task21/27-30 leave no casually free ordinary local callback. The existing shared task22 dispatcher requires an explicit sequential-state proof. DSR1 reuse needs completed native teardown before the next collective. Do not treat task21 or data-task IDs0-7 as free local tasks.

Two alternatives are legitimate fresh controls, but not unchanged-native comparisons:

- **Replicated q plus row-owned CSR:** 768 B q per PE and a maximum 1,088 B of coefficient/u16-index/row-pointer data for its three rows. This simplifies canonical accumulation but redistributes matrix ownership and globally replicates q. Charge the full per-checkpoint gather inside the clock. At n3000, q alone is 12,000 B per PE; this192-row result does not establish full-water fit.
- **Raw-product gather:** preserve the 2D coefficients, compute each separately rounded product, and send 6,289 remote values (25,156 B before metadata/routes) to owners for canonical-order accumulation. Validate coordinates, completeness and duplicates. This changes traffic and owner work; the lower serial block dependence may or may not offset extra movement. Payload totals alone do not predict latency.

## Bounded next gate (proposal only)

First qualify only the ordered Hq derivative on the same 8x8 mapping, with two poisoned/reset epochs and fixed synthetic inputs selected before execution. Include empty interior blocks, a correction surviving multiple block boundaries, cancellation/halfway rounding, signed-zero copying, and uneven row lengths. Independently replay every block-boundary `(sum,correction)` and final row result using integer-dyadic RN32, not a producer partial-sum oracle. Check all 64 PEs, q-slot masks, packet tags/counts, unchanged matrix/input echoes and repeats. No solver trajectory is needed.

Only after that gate, add the full five-phase checkpoint with a frozen global-reduction contract and explicit intermediate observability. Use a new namespace and one bounded compile/runtime operation per approved gate; preserve failed captures. Measure the complete instrumented interval and its control, without subtracting them as a pure Kahan or communication cost. No device run is authorized or performed by this note.

## Custody

- Fixture manifest: `09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47`.
- Fixture arrays: `9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18`.
- Canonical Kahan model: `79948993a76e8e28dedec9abe7a91325c0e3e4fcdef8ef2f0b06527b70fa4958`.
- Structural scanner: `874d427ca3679a8d29c6a854cc8778d3bbfc9364356653a27ab5e23af3c82210`.
- Structural result: `e41cca030f08771ca68cf257582d8d0a3b214bb834cedc99c4ff534af82f1e29`.
- Preceding memory metadata: `dea6e1fb802ce1b3e42f4f4ae1c720af4200dcec5f1bfab3ebe56ed81ac21ad1`.

No old source, fixture, evidence or audit file was modified.
