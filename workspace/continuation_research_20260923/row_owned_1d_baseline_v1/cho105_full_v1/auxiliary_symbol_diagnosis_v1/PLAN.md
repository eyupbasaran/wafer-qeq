# Two evidence-led code-capacity falsifiers

This fixes at most two independent source variants before either is generated or compiled. Both start from the same centered ABI8 candidate `8ee7cd919e482d866741b08232c8183327f8fdb58131fe352e417e62be136feb`, kernel `25a61065b1ef7592ea731b0900159129a6290372b5dc26c418d04949e413eb07`. Do not add a third annotation, combine these variants, or tune after seeing their compiled sizes. This plan creates no source candidate or native operation.

## Actual code evidence

`result-v1/result.json` authenticates the three compile receipts/ACKs, every returned file, all35 compute owners, CSR payloads and memory reports. Standard ELF function-symbol extents are extracted independently. No instruction disassembler was available, so source-line or inlined-instruction attribution is not claimed.

| Stored code | Uncentered ABI8 | Centered ABI8 | Uninstrumented ABI6 |
|---|---:|---:|---:|
| Maximum compute `.text` bytes |39,264|39,316|22,652|
| Maximum low-memory end |44,320|44,384|26,512|
| Maximum `barrier_done` symbol bytes |16,868|16,920|7,944|
| `aux_dot` symbol bytes |924|924|absent|
| Maximum `aux_launch_h` symbol bytes |2,664|2,664|absent|
| `pilot_inspect` symbol bytes |absent|absent|100|

The previous `noinline aux_launch_h` test changed only debug-line data: the original compiler already emitted that helper out of line. The same reasoning excludes `aux_dot` as a useful next annotation. Splitting `aux_sum_done` alone would mostly move one large callback body: it has one direct source caller, and its missing standalone symbol does not demonstrate duplicated copies. `aux_dot_pair` has several callers, but its actual scalar dots already call the shared924-byte helper; its remaining wrapper is a weak candidate for a6KiB reduction.

The more specific difference is regularity/error handling. ABI6 already emits the100-byte `pilot_inspect` separately. ABI8 has no separate `checked`, `fp_add` or `fp_mul` function symbol at any of35 compute PEs. Its arithmetic helpers feed `checked`, whose failure path increments three sticky/error counters. Those helpers occur throughout the large callback and other emitted functions. This supports testing shared arithmetic/validation code, but neither absent symbols nor lexical call counts quantify duplicated machine bytes. The16,664-byte centered-versus-ABI6 text gap also includes genuinely different two-lane controls and cannot all be called waste.

## Fixed variants

**A: outline only `checked`.** Change exactly `fn checked(v: f32)` to `noinline fn checked(v: f32)`. Keep its body and every caller unchanged. This is the closest analogue to the already separately emitted ABI6 inspector and carries the smallest source change.

**B: outline only `fp_add` and `fp_mul`.** Change those two function qualifiers, starting again from the untouched centered parent. Leave `checked` unannotated. This tests sharing the explicit DSR setup, scalar instruction and validation together. It is not cumulative withA. Call overhead may make it slower despite smaller code.

The helpers are synchronous, accept scalar values and return scalar values. `checked` modifies global error state exactly as before. `fp_add` and `fp_mul` reload their DSR operands, complete the instruction, check the result and return before another callback or collective. No local pointer is retained. The local scalar operand in `fp_mul` is consumed synchronously. Compiler calling convention, spills and dynamic stack behavior still need qualification; this source argument does not prove them.

## Fixed static gate

Use the same compiler/options/geometry/matrix and compare all35 owner-matched compute images against the centered parent receipt `5146d47744ec9e0f227c4256618aa609cbf97839b67066fcdd43064952db7da8`. The capacity promotion criterion is **at least6KiB (6,144 bytes) lower maximum total per-PE `.text`**, meaning at most33,172 bytes from the39,316-byte parent. This is total text per compute PE, not a sum across the wafer and not the size of one helper.

Record every owner's text/data/BSS/task-table size and low-memory end, plus function-symbol changes and exact source/ELF identities. Keep the existing48,128-byte low-memory reserve gate and complete CSR initializer checks. If neither variant reaches the static target, stop this outlining branch; no further annotation sweep. A6KiB text reduction is an engineering capacity result, not proof that a3000-row source fits or runs with a future compact halo.

## Source and execution gates

Before compiling, prove that removing the one or two added qualifiers restores the exact centered kernel and that the other38 source files, four matrix artifacts, exports, guards, clocks and every arithmetic body remain unchanged. Preserve the full initial/final CSR audit, original chi/B, strict residual/charge/neutrality gates and source-derived terminal counters. Test scalar helper semantics on finite normal/zero values, cancellation, invalid operands/results and all three sticky error counters; no reference or expected endpoint enters the device inputs.

Only a variant passing the static gate is eligible for a later separately authorized accepted-runtime check. It must pass the same independent endpoint/custody/full-CSR audits and compare its newly captured q, fresh residual, scalars and work counts with the accepted centered parent. Any unexplained numerical/counter change blocks a trajectory-preserving claim. Report measured accepted-solve cycle change, including a slowdown if present. Do not trade accuracy gates for size and do not present a capacity optimization as a speedup.

This is conventional code-size engineering. It can make a competent larger-memory baseline feasible, but it is not a new numerical algorithm or publication contribution by itself.
