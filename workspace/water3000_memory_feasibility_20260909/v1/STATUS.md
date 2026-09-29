# Water3000: memory decision after the source qualification

9 September 2026. Local audit only. Earlier code, experiments, reports and
presentation versions are unchanged.

## Decision

Use **three rows per PE, 1,000 owning PEs**, for the first generic sparse-halo
correctness prototype. Keep input order, Morton and the existing standard
strength grouping as controls. Three rows provides the largest remaining
implementation budget among the tested owner sizes.

This is a prototype-sizing decision, **not a compiled-fit result**. The new
transport, block application, runtime allocation and stack remain unqualified.
No solver performance experiment, SDK compilation, VM connection or physical
hardware execution occurred in this step.

## 1. The existing program cannot simply take the larger input

The preserved multirow program fixes N=105 and supports only its existing
one-row/three-row layouts. Its actual storage uses globally padded ELL with
u32 column indices, a complete two-RHS vector on every PE, and 128 permanent
iteration traces. It has no sparse-halo or block-factor backend.

Substituting the exact water matrix dimensions into that storage gives:

| Rows per PE | ELL + full gather + traces | Other declared arrays | Total declared array payload |
| --- | ---: | ---: | ---: |
| 3 | 42,848 B | 538 B | 43,386 B |
| 6 | 59,648 B | 766 B | 60,414 B |
| 12 | 93,248 B | 1,222 B | 94,470 B |

The budget is 49,152 bytes per PE. Six and twelve rows exceed it before code.
At three rows, only 5,766 bytes remain before code and other implementation
state. Historical unroll2 text occupies 23,396–23,712 bytes by itself. A future
recompile could change code size, so historical text is contextual evidence,
not a formal lower bound for a new program. [SDK memory documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/appendix).

Reordering does not reduce this implementation's global ELL capacity or full
vector replication. A compact halo/CSR layout is a source and transport change.
Removing traces is also a separate implementation change. None was silently
credited as an improvement to the preserved program.

## 2. Explicit proposed halo storage

The following host model counts the actual peak owner under a declared
source-major subscription contract. It includes aligned CSR values/indices and
pointers, seven paired solver arrays, charge/eta/row IDs, owner-sized triangular
factors, block scratch, owned+halo staging, arrival bitmap, outgoing send lists,
a **declared 512-byte control arena** and 32 bytes of packet staging.

The control arena is a design reservation, not measured runtime occupancy.
Code, remaining library state, routing, descriptors, linker gaps and stack
must fit in the last column and still require implementation and measurement.

| Rows / owners | Ordering | Enumerated data at peak owner | Remaining implementation budget |
| --- | --- | ---: | ---: |
| 3 / 1,000 | Input order | 19,432 B | 29,720 B |
| 3 / 1,000 | Atom Morton | 18,120 B | 31,032 B |
| 3 / 1,000 | Standard strength grouping | 17,648 B | 31,504 B |
| 6 / 500 | Input order | 33,220 B | 15,932 B |
| 6 / 500 | Atom Morton | 27,896 B | 21,256 B |
| 6 / 500 | Standard strength grouping | 29,264 B | 19,888 B |
| 12 / 250 | Input order | 56,448 B | −7,296 B |
| 12 / 250 | Atom Morton | 45,456 B | 3,696 B |
| 12 / 250 | Standard strength grouping | 49,348 B | −196 B |

These figures assume owner-specialized allocation capacities and cold starts.
The same memory contract is applied to each ordering. No retained full-iteration
trace is assumed for the proposed backend; correctness instrumentation for the
prototype must be specified separately, within budget.

For a simpler uniform-capacity, destination-batched **three-row** prototype,
enumerated data rises to 22,840 / 21,092 / 19,984 bytes in the same ordering order.
The implementation budgets are then 26,312 / 28,060 / 29,168 bytes. This is a more
conservative prototype screen than the first three rows of the main table.
Future native four-frame history adds another 96 bytes at three rows per PE.

Six rows should remain a later code-size experiment. It is not universally
impossible under every possible backend; its available budget is substantially
tighter than the three-row alternatives. Twelve rows is rejected by data alone
for input-order and strength cases in the declared contract; Morton leaves
little room for an executable. Streaming, factor compression or a different
communication scheme would be separately evaluated designs.

## 3. What changed in our earlier memory estimate

The old six-row input-order figure was 28,082 bytes for matrix, retained halo
and factor only. Aligning the separate u16 array makes that partial quantity
28,084 bytes. Adding explicit outgoing descriptors, solver state, scratch,
staging and the declared control arena produces 33,220 bytes here.

The two-byte correction is array alignment, not a matrix discrepancy. The
larger increase is previously excluded state. Importantly, an owner's inbound
halo count is different from its outbound send-list length; both were counted.

The exact source's six-row aggregate halo counts reproduce the earlier
reconstruction results: input order 484,112, Morton 344,507, strength 293,046.
At three rows, however, Morton uses **560,925** aggregate halo inputs versus
**548,660** for input order; strength uses **477,869**. Spatial ordering is not
uniformly better across owner sizes. These are logical scalar subscriptions,
not routed words, messages, measured cycles or a fastest-method ranking.

## 4. Communication and numerical qualifications still needed

The model remaps CSR columns to owned+halo slots offline. It does not hide a
replicated N-entry runtime lookup. Send records identify the destination PE and
its receiver slot. The proposed scalar payload uses a tag and two unchanged
FP32 bit patterns; it does not squeeze a tag and full FP32 value into one word.

The destination-batched alternative has different peer lists and packet
staging. SDK framing, color/queue use and completion ordering need an actual
protocol check. The SDK message-passing API is a possible mechanism, not an
already measured implementation. [SDK message-passing documentation](https://cerebras-sdk-docs-140.netlify.app/csl/language/libraries_wse3).

Triangular-factor storage assumes triangular solves. The prior host pilot
cached a dense inverse. Both representations are reported in the model;
neither new device block application has been implemented. Two RHS here means
two independent PCG states sharing H, not a block-Krylov algorithm.

The owner-specialized maximum is a sum within one actual owner. The uniform
version deliberately allocates independent global maxima on every owner.
The 16/20/24/28-KiB extra-envelope cases are sensitivity tests, not measured
software overhead. No positive margin is labelled device fit.

## Verification and evidence

- Exact source qualification/CSR/vectors reauthenticated; nine complete
  partition cases with exact row coverage and halo/send conservation.
- 15 partition/count tests and 13 memory-formula tests passed.
- Current-code audit parsed 105 preserved compute ELFs and reauthenticated
  77 manifest-bound artifacts. It distinguishes static sections from stack.
- Independent formula recheck passed all 72 contract cases and 42,000 per-owner
  byte sums, including peak-owner ledgers, uniform capacities, history increments
  and envelope scenarios. Input hashes remained unchanged; see `recheck-v1/result.json`.
- `notebook-v1/Memory_Feasibility.ipynb` contains five successfully executed
  pure-Python cells and saved outputs. Execution used a sequential in-process
  runner; nbformat validation passed. No native Jupyter kernel was installed.

The data-quality and analysis-review checks drove two material choices: account
for the worst owner's complete declared arrays, and keep unknown implementation
resources visible instead of converting spare bytes into a fit claim.

## Next bounded work

Specify a three-row CSR/halo packet and buffer-liveness contract, then implement
a small communication correctness prototype with the intended scalar reduction
resources. Validate exact two-RHS data delivery, duplicate/missing reception,
completion/reset ordering and compiled code/data occupancy. Scale to the
water frame only after the small protocol test passes. Retain competent standard
partitions/local blocks before considering adaptive overlap.

The VM was not contacted in this audit. Local preparation can continue while
it is off; a compiler/simulator gate will need it later. No new speedup or
publication-level contribution is claimed from this memory screen.

## Files

- `counts-v1/counts.json`, its nine NPZ files, and `count_partitions.py`.
- `model-v1/memory-model.json` and `memory_model.py`.
- `CODE_MEMORY_AUDIT.md` / `.json` and `MEMORY_CONTRACT_REVIEW.md`.
- `notebook-v1/Memory_Feasibility.ipynb` and `notebook-v1/execution.json`.

This record is an internal continuation note, not a replacement for any
professor-facing report or presentation version.
