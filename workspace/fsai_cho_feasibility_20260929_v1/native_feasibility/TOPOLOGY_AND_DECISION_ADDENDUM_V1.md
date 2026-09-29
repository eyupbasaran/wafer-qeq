# Actual CHO factor topology and E2 native decision addendum

29 September 2026, after root confirmed candidate/reference/audit/summary
termination and inactive host timing. This versioned addendum supplements the
draft dossier; the reviewed inspector and original source/map documents remain
unchanged. It contains **no new solver, factor construction, compiled code,
simulator, remote operation or cycle prediction**.

## 1. Exact evidence binding and scope

Root alone ran the inspector under the requested30s outer limit. Receipt:
`topology-capture-v1/result.json`, SHA256
`2e1b464b0e965be6391e78f383d6141d33e1076323fa026332531f3f72f38e9d`.
It records PID22416, return0, known termination, no timeout/failure, process
wall0.20300000000861473s, completion20:01:11.858647 UTC.

Full stdout `topology-capture-v1/stdout.txt`, SHA256
`3b6f7041ecda81091ed229b0f3f5db69c44211cad178c06202772237be68d81f`,
was rehashed before this review. It reports
`PASS_SAVED_STRUCTURE_TOPOLOGY_ONLY`. Its rounded internal elapsed field0.0s
does not mean zero work; the separate outer wall above is the observed process
duration. Neither field is a scientific benchmark.

Inspected input is root-released
`../evidence-v1/r0/fixed-cold/frame-0/factor.npz`, SHA256
`701ada4f4c3cf123571f13a696011c707656cef849e2a960f420eeb7e907db6a`.
Inspector SHA remains
`dd297d0023f188ec390a925a29fe764f6b203f9ce4ffc9656e1c64cb92f67a0d`.
The worker read only the resulting JSON/receipt, not the actual factor archive.

The inspect scope is one saved first-frame CHO G, identity ordering, n105,
width5×height7, three rows/owner. GT is a sorted index transpose with exact
copies of G coefficient bits. This is not independent numerical reconstruction
of G or proof of its inverse quality, SPD, native arithmetic or runtime fit.
It also does not inspect every fresh-per-frame factor or any future frame7 H
initializer capacity. Those are separate obligations.

## 2. Actual per-product communication and packed-data counts

Each factor stores1284 FP32 coefficients; no stored coefficient is zero.
The complete owner-index lists and pair schedule are in the bound JSON;
`OWNER_CENSUS_V1.csv` is the35-owner projection for convenient inspection.

| Quantity, one factor product | G | GT |
| --- | ---: | ---: |
| Distinct remote input entries, destination-deduplicated |511|473|
| Maximum receive cache entries at one PE |38|28|
| Maximum distinct source owners at one destination |16|12|
| Directed source-owner/destination-owner pairs |220|220|
| Minimal application value payload bytes |2044|1892|
| Full three-word owner-chunk value bytes |2640|2640|
| Full owner chunk plus one u32 tag bytes |3520|3520|
| Lexicographic serial-pair proposal phases |220|220|

The pair sets are exact reversals, but G and GT carry different operands and
require separate exchanges. Bytes above are application payload counting,
**not measured fabric traffic**: SDK headers, routing control, synchronization,
forwarding hops, stalls and metadata are additional/unknown. Minimal sparse
payload is not the same protocol as the fixed three-value/four-word packet
proposal; it is not substituted into a timing estimate.

The deliberately conservative serial-pair proposal would perform220 point-
to-point transfer phases and common phase joins per product, hence440 per
G-then-GT inverse action, before the existing scalar PCG reductions. This is
a count of that proposed schedule, not an observed implementation or latency.
It reveals a substantial synchronization design concern. The old H transpose
has only two nonempty phases because it is a permutation; those phases cannot
be inherited by the220-pair factor demand. No native total is forecast by
multiplying these counts by host iterations or old allreduce/two-H cycles.

## 3. Owner-specific packed storage

The model in `MEMORY_LIFETIMES.md` is evaluated using each owner's actual
coefficient and remote-index sets, not independently added global maxima:

`6*(G_coeffs+GT_coeffs)+16 + 6*max(G_remote,GT_remote)+24` bytes.

Terms are two packed CSR coefficient/u16-index sets plus rowptrs; one fully
serialized shared receive value/ID cache; and separate3-word middle plus w.

- Combined packed CSR maximum:610B at owners16,23,24.
- Shared receive value cache maximum:152B at owners28,30; its hypothetical
  u16-ID array adds76B at those same owners.
- Combined hypothetical data maximum:766B at owners24 and28.
- Owner24:61 G and38 GT coefficients;22/11 remote entries; CSR610B,
  shared-cache values88B +IDs44B, middle+w24B, total766B.
- Owner28:70 G and13 GT coefficients;38/6 remote entries; CSR514B,
  values152B +IDs76B, middle+w24B, total766B.

The new610B is independently derived from **this CHO factor**; its numerical
equality to the old Water figure is not a transferred bound. The old4864B
policy1 headroom still does not prove fit. Code, alignment, stack, task table,
route/library state, packet staging, phase metadata, cache lookup and audit
exports are excluded. The serial proposal in particular needs a representation
of220 directed-pair phases per product; neither its runtime storage nor its
compiler code-generation cost is included in766B. No buffer alias has been
implemented or admitted. All-image fresh linked fit is still UNRESOLVED.

## 4. Host result context, without promoting it to native evidence

Root's completed `../summary-v1/COST_LEDGER.json`, SHA256
`655604f934a234dee706574a502085b1260a88a868fa0b5ad75d66f2f2e56df4`,
binds288 records and independent saved-action/endpoint audit PASS, audit SHA
`509c63522cbf6a9ecb8cda33941ceff1407033c6ea179a9bd502956e1467bc28`.
All recorded practical comparison gates are false. Numerical acceptance and
performance acceptance remain separate.

For the same16-frame sequence, fixed-cubic has69 H,104 factor products and655
host logical reductions; Jacobi-cubic has351 H and3427 reductions. The count
reduction is repeatable in the saved host traces, not a native cost result.
Method seconds for paired repeats are:

| Repeat | Jacobi-cubic | Fixed-cubic |
| --- | ---: | ---: |
|0|0.0820473001|0.0862896001|
|1|0.2468359002|0.0878985001|
|2|0.3014751001|0.3200361000|

These very short instrumented host totals have large repeat spread; the
candidate loses two paired comparisons and does not pass the prespecified
stable-benefit gate. A favorable median alone must not override that gate.
All CHO frames were used previously; this is not a new holdout or confidence
interval. No amount of static topology turns this into a device speedup.

## 5. Updated decision and smallest remaining engineering question

**No native runtime admission; native feasibility/performance UNRESOLVED.**
The actual factor is small in packed data, so this read does not demonstrate
an impossible memory requirement. But the only explicit communication
proposal is highly serialized and unimplemented, while source callback,
phase-state, hidden SDK resource and new code-memory issues remain unresolved.
Therefore this dossier does not recommend committing to a new full solver or
long simulator run on the strength of the host H reduction.

A separately authorized, bounded implementation/compile *proposal* could be
worth reviewing only if it answers this narrower question first:

> Can the existing SDK message-passing/collective resources realize the exact
> saved G/GT demand with a proved, fully charged schedule and bounded metadata,
> without a new router, unsafe lifetime overlap, weaker H policy or discarded
> audit evidence?

Required before such a proposal becomes an admitted compile operation:

1. Actual explicit phase/packet/state design, factor epoch/counter cap, task22
   multiplexing and timestamp-dispatch changes reviewed for both matched arms.
2. Per-owner storage including schedule, lookup, all send/receive staging,
   code-size strategy and every alias's last-use proof; no766B-as-fit shortcut.
3. Prospective factor arithmetic, actual w and intermediate readback auditor,
   with compiled-expression qualification and synthetic error-transition tests.
4. New source/fixture/ABI identities, all-image link/admission checklist and
   a complete preparation/termination/publication/retrieval/audit budget under
   an explicitly new authorization window. Old bounds are not reused as proof.

If meeting item1 requires new router work or unbounded schedule experimentation,
STOP this native variant under the present research scope. Otherwise an
implementation/compile-review artifact—not an accepted solve or speedup—would
be the next decision product. No automatic selective pivot is proposed.

The scientific positive result remains frozen-factor numerical transfer on
the observed CHO sequence. A native cold pair would still not substantiate
cubic history, actual device-resident sequence reuse or amortization. The
publication gaps in the parent plan therefore remain open.
