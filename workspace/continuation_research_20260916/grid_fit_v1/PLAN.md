# Fixed seed0 geometry census: review before launch

This fresh directory contains preparation only. The new script and tests were
not launched by the preparing agent. No VM, compiler, simulator, or solver is
used. Old source, matrices, captures, and reports remain untouched.

The fixed case list is 40x25, 50x30, 60x25, 50x40, 60x50, and 100x30.
The last case was added prospectively after root review, before this census.
The first five counts were previously inspected read-only in memory; this is
an auditable reproduction, not a claim of a blinded experiment. There is no
search for a different matrix, frame, or permutation.

The script binds the exact frozen 3000-row R1_997 FP32 matrix, its manifest,
stored seed0 permutation, old independently crosschecked counting helper,
ordinary-only selected-object evidence, and ordinary-only native source.
It checks exact inverse coefficient bits, then counts every sparse matrix block
using the old helper's independent CSR slicing crosscheck. It loads no vectors,
performs no H product, and reports every declared geometry.

Uniform matrix storage is 6Z+6C+2R+6 bytes. A separate model also includes four
surviving native train pairs, each [R]f32+[R]u16, or 24R bytes. It subtracts these
dimension deltas from the old selected maximum raw object sum, 51094 bytes.
Neither raw model is a linked endpoint, a full-grid maximum, or a fit decision.
All other code, alignment, state, metadata, stack, and allocation effects are
deliberately unmodeled. Prospective linked gate remains 48128 bytes.

After root review, run focused tests and the one census through a fresh bounded
local launcher capture (suggested 120s wall-clock ceiling). Output must be one
new direct child of this directory. Existing output paths are rejected.
No generated solver or source rewrite is authorized by this census.

## Geometry implications requiring a separate implementation review

- 50x30 and 60x25 use two owned vector entries per PE; 60x50 and 100x30 use one.
- 50x40 is not exactly divisible into 3000 owned entries. It needs padding and
  inactive-lane masking; exclude it from the first minimally changed pilot.
- All proposed larger grids exceed the current 10-bit owner tag. The tag field
  layout must change consistently in code and verifiers. Existing kinds 1..3
  could fit 16 epoch / 4 kind / 12 owner bits, but that is an unimplemented
  protocol proposal, not a validated change.
- Native SDK packing is geometry-parameterized. The current private wrapper,
  two-update solver, transpose schedule, host capture layout and ABI are fixed.
  Their lane-dependent 3s must be distinguished from three-word timestamps,
  three reduction channels, and three transpose phases.
- Regenerate the ownership cycle matching and phase counts for each geometry.
  Do not edit the old pinned 40x25 ownership table or replace constants blindly.
- Height above 32 conflicts with the retained private HQ gather mask. The
  ordinary-only path makes HQ unreachable; any such retained assumptions still
  require explicit source review. 100x30 avoids this additional issue.
- Root location, PE-count reductions, matrix caps, native associations and
  per-update diagnostics must receive new source and numerical qualification.
- Increased PE count is a different resource budget. A fit or eventual speed
  result must be presented as a capacity/strong-scaling result, not as an
  unchanged-resource algorithmic improvement.
