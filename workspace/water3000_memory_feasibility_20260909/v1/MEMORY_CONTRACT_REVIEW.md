# Independent review: resident halo-CSR, two-RHS PCG memory

2026-09-09. Design review only: no SSH, SDK compilation, simulator, numerical run or count script. Read against `PLAN.md`, the existing block-pilot storage exclusions, and Cerebras primary documentation. This document proposes explicit accounting contracts; it does not certify device fit.

## Decision boundary

Use 49,152 bytes as the plan's per-PE SRAM budget, shared by code and data. A numerical-storage total below this budget is a necessary screen, not a fit result. Cerebras describes 48 KB per PE and shared instruction/data storage; the SDK appendix also documents memory-bank alignment considerations. Retain separate fields for enumerated arrays, uncompiled communication/library state, code, stack/spills, and final unexplained margin. Do not turn an arbitrary reserve into measured code size. [Cerebras architectural overview](https://www.cerebras.net/blog/supercharge-your-hpc-research-with-the-cerebras-sdk), [SDK 1.4 appendix](https://cerebras-sdk-docs-140.netlify.app/csl/language/appendix).

Here, “two RHS” means two independent PCG states using one matrix, optionally sharing communication. It does not imply a block-Krylov algorithm with cross-RHS Gram matrices. A spatial block-Jacobi factor is a separate choice.

## Resident numerical inventory and liveness

For owner i, define r_i owned rows, n_i resident CSR nonzeros including diagonal, h_i unique remote input columns, s_i unique (owned source column, remote destination owner) deliveries, and q_i outbound destination owners. Count each owner's joint total, then take its maximum; do not sum maxima attained on different owners.

| Allocation | Explicit simple contract | Liveness / possible reduction |
|---|---:|---|
| CSR values | 4 n_i | Resident FP32, shared by both RHS. |
| CSR column slots | 2 n_i, array aligned to 4 bytes | Remapped offline to owned-or-halo slot, not an unexplained global index lookup. |
| CSR row pointers | 4(r_i+1) | Common u32 representation; a u16 alternative requires a separate checked contract. |
| x_s, x_t | 8 r_i | These are the evolving s/t solutions. Do not count final s/t again unless copied. |
| r_s/r_t, z_s/z_t, p_s/p_t, Ap_s/Ap_t | 32 r_i | Ten total FP32 state vectors including x. This conservative version does not alias buffers. |
| b_s, b_t | 8 r_i | Safe explicit RHS storage. b_t may instead be implicit constant; chi may serve as b_s with sign handled explicitly. Do not count both chi and b_s without a reason. |
| Two-RHS halo values | 8 h_i | One communication epoch resident. The same buffers serve p, initial Hx, and refreshed/final residual products at different times. |
| Jacobi diagonal inverse | 4 r_i | If used. It is an alternative to the block factors below, unless both are deliberately retained. |
| Cholesky block factors | 4 sum_b b(b+1)/2 | Only if triangular storage and triangular solves are actually selected. A stored dense inverse costs 4 sum_b b^2. |
| Block-application work | up to 8 max_b b | Two RHS sequential-block forward-solve scratch. Different schedules may require 8 r_i or more. |
| PCG/reduction scalars and flags | Explicit named scalar list | rho, old rho, pAp, alpha, beta, RHS norm, convergence/iteration state per RHS; collective input/result/control storage also exists. |
| Final charge q | 4 r_i if separate | Can reuse a dead work buffer after both solves, reductions and asynchronous accesses finish. |

The simple solver-vector choice is therefore **48 r_i bytes** for ten state vectors plus two stored RHS vectors, before factors, halo, communication and scalar state.

Important alternatives must be named, not silently subtracted:

- `z` and `Ap` may share storage only after proving their accesses do not overlap across PCG phases or outstanding asynchronous operations. The simple audit should keep them separate.
- Cold starts need no retained predictor copies. Two saved initial predictor vectors add 8 r_i. Native four-frame s/t history adds 32 r_i if stored separately from current x. A rotating alias with current x needs its own schedule proof. These histories matter for a future trajectory and must not disappear from its memory model.
- True-residual checks can reuse Ap and the halo at a new epoch. Host-side reference comparison needs no full resident device reference arrays if D2H output is explicit. Device-retained reference q/s/t, repeated residual vectors, trace buffers, and iteration histories require additional entries when enabled.
- Host-built factors avoid resident device factorization scratch; this choice leaves factor preparation and transfer costs for later end-to-end accounting. Device factorization needs its own temporary block storage.
- Remapped CSR can branch between owned p and remote halo arrays. A concatenated owned+halo input array that copies owned p adds 8 r_i beyond the p vectors already counted.

Round each array according to its declared alignment, including odd-length u16 arrays. Count declared allocation capacities, not only useful entries. If one parameterized program pads all PEs to global maxima, use those capacities consistently. Arrays are generally statically allocated: conceptual lifetimes save SRAM only when code explicitly reuses one backing allocation.

## Inbound halo is not outbound metadata

Although sum_i h_i equals sum_i s_i for a one-copy-per-source/destination exchange, h_i and s_i can differ on the same PE. Matrix symmetry does not remove that imbalance. An input halo does not tell a sender which recipients need each local value.

An explicit scalar-delivery contract can avoid a replicated 3,000-entry reverse map:

1. Offline, assign every receiver's halo a dense slot order and remap its CSR columns.
2. At each sender, group deliveries by destination owner. Store `source_local_slot:u16` and `destination_halo_slot:u16` per delivery: **4 s_i bytes** across two u16 arrays, with their alignment.
3. Store a `destination_owner:u16` per group and `group_ptr:u32[q_i+1]`: **2 q_i + 4(q_i+1)** before alignment. Convert the owner ID to coordinates from a fixed rectangular mapping. An arbitrary placement map requires additional storage.
4. Add persistent receive/transmit cursors, expected count, epoch state, and explicitly sized transmit/receive staging buffers. Qualification can add a received-slot bitset or epoch marks to detect duplicates/missing slots; state whether production keeps them.

This is the storage of a proposed serialization. It is **not** a bound on routing or library bytes. A static scheduled backend can also require route-switch records, intermediate forwarding schedules, padded slot tables or acknowledgement metadata on PEs with little owned numerical data. Those costs can exceed the simple send-list estimate.

If messages carry global source indices instead of destination halo slots, declare the receiver lookup: a dense u16 global-to-halo map costs 6,000 bytes per PE for N=3,000, whereas a sorted halo-ID array costs 2 h_i plus lookup work. A multicast packet cannot generally use one receiver-specific halo-slot tag for different receivers without a common indexing scheme or receiver lookup.

## Implementable delivery candidates and their limits

**Destination-slot tagged scalar messages** are the clearest minimal required-value contract. A candidate payload is three u32 words: a checked slot/epoch tag and the two unchanged FP32 bit patterns. Include protocol framing, terminator and staging separately. The SDK sparse-wavelet tutorial's high-16-bit index shares a 32-bit payload with only 16-bit data; it cannot carry an independent tag plus a complete FP32 value in one word. [SDK sparse-wavelet tutorial](https://cerebras-sdk-docs-140.netlify.app/csl/code-examples/tutorial-topic-04-sparse-tensors).

**Owner-row aggregates** are a sensible alternative with fewer message descriptors. Sending all r_j values for both RHS from neighbor owner j increases delivered values beyond the required halo whenever some rows of j are unused. Do not keep the scalar h_i traffic count for that variant. An aggregate receiver can retain only required values in its final halo, but needs a buffer for the largest framed incoming owner block and a mapping from sender/local row to halo slot. Packing only the required subset avoids excess values but restores per-subscription selection metadata. Count these as different contracts, not interchangeable optimizations.

The official WSE-3 message-passing API accepts u16 coordinates/length and buffers of 16- or 32-bit elements. It reserves five colors by default and requires selected input/output queues. Receiving via a data task has a documented final-control-wavelet padding requirement; using `recv_message` has different handling. The API is a possible implementation mechanism, not an established code-size or deadlock guarantee. Count its actual compiled dependencies when a compile gate is authorized. [SDK WSE-3 message passing](https://cerebras-sdk-docs-140.netlify.app/csl/language/libraries_wse3).

Keep receives serviceable while sends are outstanding, never overwrite an active transmit buffer, and drain an epoch before reusing halo/tag state. Independent RHS convergence needs a fixed lockstep or explicitly signalled active-mask protocol. It does not automatically halve the halo allocation when one solve finishes.

## Hardware-resource ledger and compile gate

Maintain a ledger beside the SRAM table: colors/routes, data/local/control tasks, input/output queues, microthreads, DSR/XDSR/stride resources, allreduce resources, memcpy/debug reservations and async ownership. Hardware queues/registers are not automatically SRAM arrays; software FIFO backing storage, descriptors and library state are. Concurrent operations cannot reuse the same queue unchecked; distinct operations may also compete for microthreads. [SDK DSD asynchronous resources](https://cerebras-sdk-docs-130.netlify.app/csl/language/dsds), [SDK DSR allocation](https://sdk.cerebras.net/csl/language/dsrs).

u16 supports only 0..65,535, and sentinel reservations narrow usable indices. Validate local slots, nonzero offsets, group-pointer terminal values, epoch wrap and message/DSD extents separately. Byte offsets, word offsets and element counts are not interchangeable. Widen arithmetic before multiplying dimensions; do not rely on the final value fitting after an intermediate overflows. The per-owner checks do not justify u16 global reductions or total-NNZ counters. [SDK numeric types](https://cerebras-sdk-docs-140.netlify.app/csl/language/types), [SDK DSD extents and offsets](https://cerebras-sdk-docs-130.netlify.app/csl/language/dsds).

Only configurations surviving the full host inventory should reach a bounded compile gate: one declared halo protocol, complete two-RHS solver state, selected preconditioner, worst-case allocated capacities, intended reductions and validation state. Inspect all allocated sections, linker limits and symbols; a last section end does not bound stack/spills. Successful compilation is still followed by a tiny communication correctness/resource-liveness check before any performance interpretation. Until then, report **rejected by known bytes** or **not excluded by enumerated bytes; implementation resources unqualified**, never “fits.”
