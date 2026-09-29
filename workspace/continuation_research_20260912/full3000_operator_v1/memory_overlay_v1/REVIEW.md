# Candidate A: cross-mode value/packet arena

Source-only implementation. No compilation, simulator session or linked-memory
reduction is claimed here. Candidate generation writes only within this
directory; the preserved baseline CSL hashes remain unchanged.

The candidate retains the existing `[241]u32 hq_packet` array and moves its
declaration above two scalar float views. Ordinary north values use words
0..119; ordinary south values use words 120..239. The Kahan packet uses the
entire array, with its existing 241-word carry and 121-word return DSDs.
The two removed `[120]f32` allocations total 960 bytes. Aliases and changed code
may affect the linked total; that effect remains unmeasured.

Ordinary scalar helper parameters and reduction-local aliases now use `[*]f32`
and direct indexed accesses. This avoids dereferencing an unknown-length
pointer. Ordinary buffer-1 DSDs address `hq_packet[i]` or `hq_packet[120+i]`
directly; all affected transfers use `mov32`, and their existing `f32` offset
increments are four-byte increments. No numeric u32-to-f32 conversion occurs.
The exact new module-level aliases still require CSL compiler qualification.

All Kahan function bodies, source kernel, gathered-column backing, row maps,
east/west buffer-0 backings, row-TX scratches, routing/queue/task declarations,
transfer instructions, arithmetic operations and completion checks remain
unchanged. The source tests reverse-normalize only the narrow scalar pointer
syntax and compare every function against the preserved baseline.

Lifetime basis:

- `h_mode` is fixed for each call. Kahan gather/compute branches do not access
  the ordinary value views, and Kahan initialization skips ordinary work arrays.
- Ordinary north/south views remain disjoint. Their existing reuse as west/east
  buffer 1 is preserved, including directional RX/TX double-buffer lifetimes.
- Ordinary completion checks all RX/TX activity before the wrapper handoff.
  Kahan completion checks packet transfers. Reset poisoning follows the prior
  call's completed handoff; ordinary initialization then zeros its live prefix.
- `q_column_bits` remains separate, retaining the ordinary poison/readback
  contract. Matrix, outputs, control buffers and persistent solver state are
  excluded from this overlay.

Next qualification must inspect the emitted arena, confirm removed backings
are absent, compare all 1,000 compute-image code/data/static-end values, and
repeat the existing mixed four-call protocol and numerical gates. The raw
960-byte allocation difference is insufficient to fit the previous 4,952-byte
history plan or establish resident solver fit.

## Local verification

Exclusive generation passed in 0.10 host seconds. Fourteen structural and
byte-address-model tests passed in a bounded child (0.22 host seconds, exit 0,
termination confirmed). These tests do not execute CSL or certify native
alias behavior. Captures are in `generation-v1` and `structural-tests-v1`.

Generated PE SHA-256:
`13746941e3aa6ae2dc453004f28b9e90904dc804f9fcd783b8aee6f405b90ac5`.
Generator SHA-256:
`b83efb421a850fb11c4b6f0c7543de8fbacd56045b677bf89977fd85094041b1`.
Test source SHA-256:
`0322a41e886c89b8f4e3674da6692ead8d44a20109f9c6bacfd22290cc8f92b7`.

The only changed CSL is `source-v1/hypersparse_spmv/pe.csl`. The other seven
CSL files are byte-identical to the baseline. `source-v1/overlay.diff` contains
the reviewable mechanical patch, and `source-v1/source-manifest.json` records
all source identities, exact replacement counts and the uncompiled status.
