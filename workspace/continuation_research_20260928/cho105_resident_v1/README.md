# CHO105 complete cold QEq source regression (ABI29)

Status: local source candidate only. Nothing in this directory has been compiled
or executed in the simulator by its author. This is a small full-chemistry
controller/lifecycle regression. It is not a 3,000-atom result, a scaling result,
or a publication contribution.

## Frozen candidate

`candidate-v1/manifest.json`: SHA-256
`d095a8dd1df476c61d4da4fa2caca6befa1e618f02f287020b8d4bd803bb455e`
(61,294 bytes). The manifest pins all 44 source files, input artifacts, original
data/export provenance, and every array in all 35 matrix initializers.

The existing CHO105 frame-zero system is preserved in its original atom order.
The raw LAMMPS exporter reconstructs the archived H64 and chi64 exactly, including
the symmetric accumulation of every exported edge. H32 and chi32 are the direct
binary32 rounding of those originals. There is no row subset, reordered geometry,
inactive atom, target charge, or supplied solution in the candidate input.

| Quantity | Value |
|---|---:|
| Atoms / matrix rows | 105 |
| Nonzeros in represented H32 | 4,239 |
| PE rectangle (width × height) | 5 × 7 |
| Solver-owned rows per PE | 3 |
| Matrix block extent | 15 rows × 21 columns |
| Maximum tile nonzeros | 294 |
| Matrix initializer bytes per PE | 1,926 |
| Transpose send counts by phase | 16, 16, 0 |
| Local transpose copies | 3 |

All 35 matrix initializer payloads are distinct, allowing content-based ELF owner
attribution after a successful compilation. Lower initializer capacity saves
7,050 bytes/PE relative to ABI28, before other dimension-dependent buffers.
Actual linked fit remains unproven.

## Mathematical and execution contract

The full projected-PCG/constrained-Jacobi controller is inherited from the ABI28
source. Only N=105, P=35, root coordinates, and ABI fields change inside controller
functions. It starts with q=0 and retains the 200-update cap, 400-H cap,
16-update checkpoint period, online tolerance 5e-7, and neutrality tolerance
2^-24. All logical Hp and Hq products use SDK-derived parallel-Neumaier physical
mode0. No new early exit or weakened stopping rule was introduced.

The native module's arithmetic and communication functions are identical to
ABI28 except explicit dimension/packet bounds. The generic SDK communication
layout and allreduce source remain byte-identical. This is source equivalence,
not inherited compiled arithmetic or runtime qualification. In particular,
the ABI28 scalar add/multiply source passes each result through noinline
`pilot_inspect`; compiler reassociation behavior still needs fresh qualification.

Cold setup begins at the existing root BOOT hook; the endpoint is terminal
solver consensus. A terminal reason of 1 is an online candidate requiring an
independent original-operator endpoint check.

## Inputs and readback

`candidate-v1/inputs.npz` contains exactly one array:
`pilot_input_bits[7,5,6]`, little-endian uint32. Per PE, the first three words are
chi32 and the next three are B=round32(1/diag(H32)); w=B. In owner order
`owner=5*y+x`, the represented atom rows are `3*owner + {0,1,2}`. No reference
charge archive may be substituted for or added to these method inputs.

`host-matrix.npz` contains H64, H32, chi64, chi32, B, atom IDs, cell and PBC only.
It has no solver reference. `matrix-arrays.npz` contains all nine native CSC
array families in `[7,5,extent]` order. `ownership.json` records the transpose
permutation and phase schedule. `source/layout.csl` is the canonical export list.

Important solver readbacks, with `[7,5,...]` prefixes:

| Export | Per-PE extent/type | Meaning |
|---|---|---|
| pilot_status | 24 uint32 | ABI28 status meanings, ABI field 23 = 29 |
| pilot_vectors | 12 uint32 | terminal q, fresh r, last p, projected gradient (3 each) |
| pilot_snapshots | 12 uint32 | first Hp, pre-P2 checkpoint q, raw last Hq, first p (3 each) |
| pilot_scalars | 12 uint32 | unchanged ABI28 scalar slots |
| pilot_time | 6 uint16 | root start/terminal timestamps |
| q_column_bits | 21 uint32 | unused mode1 observation buffer; poison expected in mode0 |
| output_bits | 3 uint32 | final native product |
| native_status | 24 uint32 | final native lifecycle, unchanged slot semantics |
| row_input_bits | 3 uint32 | final logical H input, canonicalized signed zero |
| transpose_phase_results | 9 float32 | send/receive/error triples for 3 phases |

Other wrapper/transposition/bridge exports retain their ABI28 extents and slot
semantics. `root_time` is a separate 6-word uint16 cold-root interval, while
`time_words` and `bridge_time_words` describe the final H epoch and must not be
mistaken for full-solve time. Per-H history arrays are absent. Live epoch checks,
cumulative counters and final diagnostics are retained.

The first-Hp check uses saved first p. The last raw-Hq check uses the saved
checkpoint q before the two projection steps. The final endpoint uses terminal
q against the original represented H32/chi32. A parallel compensated product
must be assessed with its own association/error contract; serial-Neumaier
bitwise equality is not an appropriate inherited requirement.

## Local checks

`python -B test_source.py`: 12 tests PASS (0.193 s on the initial run).

Checks include closed source/artifact inventory, exact raw-export reconstruction,
H32 positive-definiteness, direct chi/B input equality, all-35 literal decoding,
global matrix roundtrip, malformed-index/bit-flip rejection, unique payloads,
independent interpretation of the generated compile-time ownership tree,
conflict-free sends/receives in every phase, all 105 input/output row placements,
all 35 layout instances, unchanged solver controls, and dimension-only native
function changes. These are offline source tests, not CSL compiler checks.

Before any runtime: independently review the source; require 35 actual ELF files,
complete initialized-array attribution and linked-memory checks; then qualify
the changed scalar arithmetic, dynamic controller/lifecycle, and independent
true endpoint under a bounded fresh operation. Preserve any failed compilation
without inferring missing ELF content or retrying from guesses.

## Operand correction (28 September 2026, independent review)

This correction supersedes the earlier paragraph about the last raw Hq check;
that original paragraph is retained as review history. `pilot_begin_checkpoint`
saves the pre-P2 q in `pilot_snapshots[3:6]`. Controller phases20 and21 then
project q twice before `pilot_launch_h(1)` copies it into `row_input_bits`.
Consequently, the last raw Hq must be checked against the actual final
`row_input_bits`, equal to canonicalized post-P2 terminal q on a valid terminal.
The pre-P2 snapshot is evidence for the projection transition, not the Hq operand.
The first-Hp operand remains saved first p. No source, input or capture change
is needed; all relevant arrays are already exported and retained.
