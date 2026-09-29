# Conditional six-byte run encoding, source only

This encoder is dormant until the fixed scalar packing screen closes correctly and its predeclared RHS1 rule rejects or defers promotion. It prepares no production trace, candidate or native operation. The same14 fixed cases, row/compact MAX_RHS2 stride, token bits, headers, poison and validations must be retained. No threshold, remapping, ctz variant or case selection is added.

Each descriptor is exactly three little-endian u16 fields: `(source_entry, destination_entry, entry_count)`. Entries are consecutive in both logical address spaces. No source/destination buffer tag or stride is hidden in the descriptor: the fixed group identifies buffers and the existing RHS controls the following word layout.

| Group | Source layout | Destination layout |
|---|---|---|
| own scatter | row, stride2, base0 | compact, stride2, base0 |
| two initial packs | row, stride2, base0 | wire, strideRHS, base1 |
| source-band scatter | wire, strideRHS, base1 | compact, stride2, base0 |
| source-band forward | wire, strideRHS, base1 | wire, strideRHS, base1 |

At RHS1, use one word/entry with source/destination strides1or2. At RHS2, each paired entry expands to two consecutive words, so a logical run becomes one contiguous `2*entry_count` word copy. This is a representation/word-copy model; actual runtime memory DSD lowering, setup cost and instruction schedule require separate compiler/native evidence.

There are53 fixed groups: own1, initial2, all25 scatter groups, all25 forward groups. The own-band scatter/forward slots in the latter lists are empty; separate own/initial groups handle them. A54-entry u16 offset table gives108 bytes and covers the entire descriptor array exactly once. Rank26u16 plus incoming25u16/outgoing26u16 adds154 bytes. Thus complete serialized descriptor/rank/count metadata is `6*D+262` bytes. The existing host/native interface widens rank/count arrays to u32, so executable-array accounting is `6*D+416` bytes if it retains that interface. Retaining the104+100u32 masks adds816 bytes: `6*D+1232` bytes. Mask removal is hypothetical until the executable and its equivalent validation are reviewed.

Report2-byte and4-byte aligned payloads separately, not a claimed ABI padding rule. Include both initial packet buffers and every own-band descriptor. Fixed runtime state, row and compact values, validity bitmap, RX/TX buffers, clocks, DSDs, code, tasks and stack remain additional. The memory helper exposes microkernel and four-buffer halo array subtotals, separately from unknowable linked code/resource deltas. Neither subtotal is full resident solver fit.

An independent bit scan expands every required mapping. The encoder constructs maximal consecutive index runs from those mappings. The verifier expands all triples and requires exact ordered equality to the independent map, including transit-only and local-plus-forward entries, all group offsets and bounds. The word-copy interpreter preserves every inactive/padding word and compares against the existing set/index oracle in tiny tests. These checks establish representation semantics only. They do not replace native finite/poison, duplicate-validity, header, cursor and reset checks or prove that descriptor copying is faster.

The potential trade-off is higher metadata in exchange for fewer scalar membership operations. The previous geometric1,182-byte sensitivity was incomplete and is never used as a fit claim. No actual14-case encoding is materialized before root review and the scalar result.
