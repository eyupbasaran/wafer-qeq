# Source and compile-control follow-up

26 September 2026. Independent read-only inspection. This note does not replace
native qualification, compiler evidence, or the final all-owner output audit.

## Matched candidate v1

Inspected `operator_source_v1/candidate-v1/{dense,sparse}/source/kernel.csl`:

- Dense SHA-256 `5d33ed01a1cf13ad113d26567d09b1e85ddd65e03ce82e77e5c4ad3547a95788`.
- Sparse SHA-256 `22e02f19ee638a8001b11f96b6a83259f7d10f4ed6994bcbe04916d89981474d`.

No concrete blocking logic error was found in the inspected stage transitions,
descriptor-copy placement, dynamic input admission, row arithmetic or two-epoch
lifecycle. The proposed compile is justified as qualification; this source review
is not proof that the binary compiles, fits, remains live or computes correctly.

The generated sparse candidate uses a uniform 203-record descriptor capacity,
with zero-padded initializer records and fixed 609-u16 exported extent. Compact
vector capacity is per-owner. Compact storage is not exported, so the harness
does not read a uniform maximum extent from shorter compact arrays. Every static
metadata export has a fixed length. This resolves a potential readback bounds
hazard raised during draft review.

The actual metadata rank/count arrays use u16 (26 + 24 + 26 entries), saving 156
bytes compared with the older u32 inventory in REVIEW.md. Per-owner compact
capacity also reduces actual storage below a common maximum. Neither observation
substitutes for linked section/load bounds.

Both implementations preserve separately rounded FP32 Neumaier accumulation in
increasing geometric-column order. Sparse CSR addresses are increasing compact
indices corresponding to the same ordered global columns. The independent host
oracle still needs to establish all 6,000 output words from this actual ordering.

The common paid root clock bracket is correctly placed in the inspected source.
The bundled allreduce code invokes the hook only at the bottom-right root, after
row and column reduction and immediately before broadcast. The BOOT timestamp
therefore precedes every setup callback. The final DONE timestamp follows every
PE's second row computation and final reduction, and precedes terminal broadcast
delivery. No cross-PE absolute timestamp subtraction is needed for this bracket.

Sparse per-epoch finish checks retain complete stages, all valid slots, finite
compact values, owned echoes and posted-equals-retired counts. First-epoch
transport diagnostics are reset at the second epoch. Final host traffic-count
readback consequently describes epoch 2; do not claim separately retrieved
traffic histories for both epochs. Sticky errors and both output vectors persist.

## Compile control

Read `experiment_control_v1/control.py`, `bootstrap.py`, `remote_compile.py` and
their pinned prior `process_support.py`, `collector.py`, and `elf_gate.py`.
Instance, fresh boot, namespace, source/package inventory, deadline and 600-second
compiler bounds are explicit. No simulator entrypoint is present in this compile
path. Compiler group termination and source preservation remain separate gates.

Two issues raised during review were addressed before launch preparation:

1. The detached bootstrap now records the operation supervisor's PID, PGID,
   session and start ticks, and the child verifies them after a bounded five-second
   handoff wait. A supervisor wait timeout invokes bounded termination of owned
   groups, with compiler identity checked before addressing its separate group.
   The guard remains active on uncertain failure; missing bootstrap liveness
   alone must never establish complete operation termination.
2. The older ELF helper's 48,128-byte summary only bounded allocated-section ends,
   while its low PT_LOAD bound was 49,152. The new compile path independently
   parses low PT_LOAD memory extents and requires their ends to remain at or below
   48,128 as well. This closes the explicit 1,024-byte reserve accounting gap.

A read-only check of all 26 stored images from the previous small halo compile
found maximum low PT_LOAD end 35,952 bytes and zero violations of 48,128. The new
gate is compatible with that evidence; it says nothing about fresh full-scale fit.

The new guard acknowledgement implementation was still being added during this
review. Exact receipt verification, explicit acknowledgement, cancellation of any
receipt-triggered stop timer, and proof of an unarmed keep-on state are required
operational steps. They are not declared verified by this note.

## Independent measurement helper

`cost_summary.py` SHA-256:
`0dd6a44b71847399918825c7533ca05be32788e49744151e258e51c620fc735b`.

Eleven bounded synthetic tests passed in `tests-v1` (0.207-second subprocess
wall time; test body 0.014 seconds). Cases cover 48-bit wrap, wrong ABI, reversed
timestamps, unknown per-PE start skew, phase-maxima overcount, inner-work wins
with paid losses, root/local disagreement, wrong-owner root words and common
bracket disagreement. These are local helper tests, not scientific or native
results. The helper never certifies correctness, linked fit or custody.
