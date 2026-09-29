# BiCGStab on Cerebras: complete teaching package

This package teaches the complete path from `Ax = b` to the SDK's distributed
f32 BiCGStab implementation. It assumes no prior knowledge of sparse linear
algebra, iterative solvers, Cerebras PEs, or collective communication.

## Start here

1. Read [SESSION_PLAN.md](SESSION_PLAN.md) and choose a pace.
2. Work through [STUDENT_GUIDE.md](STUDENT_GUIDE.md) in order.
3. Keep [CHEAT_SHEET.md](CHEAT_SHEET.md) open while studying.
4. Use [LAB_MANUAL.md](LAB_MANUAL.md) for hands-on work.
5. Attempt [EXERCISES.md](EXERCISES.md) before opening
   [SOLUTIONS.md](SOLUTIONS.md).
6. Use [CODE_WALKTHROUGH.md](CODE_WALKTHROUGH.md) to connect every equation to
   the SDK source.
7. Read [RESULTS_INTERPRETATION.md](RESULTS_INTERPRETATION.md) before drawing
   conclusions from timings or residuals.
8. Study the completed matched-solver lesson,
   [CG_VS_BICGSTAB_SPD_RESULTS.md](CG_VS_BICGSTAB_SPD_RESULTS.md), to learn why
   iteration count alone is misleading.
9. Continue with
   [FIXED_GRID_SCALING_RESULTS.md](FIXED_GRID_SCALING_RESULTS.md) to learn how
   local `z`, global `N`, solver work, numerical quality, and device cycles
   change on a fixed 4-by-6 PE grid.
10. Consult [GLOSSARY.md](GLOSSARY.md) whenever a term is unfamiliar.
11. Use [FURTHER_READING.md](FURTHER_READING.md) to continue from beginner
   material into the standard references and original BiCGStab paper.

Instructors should begin with [INSTRUCTOR_GUIDE.md](INSTRUCTOR_GUIDE.md). The
updated slide deck,
[BiCGStab_on_Cerebras_Full_Teaching_Deck_Updated.pptx](BiCGStab_on_Cerebras_Full_Teaching_Deck_Updated.pptx),
follows the same learning sequence and includes the dedicated nonsymmetric
result. The original deck is retained as the pre-experiment version.

## What you will be able to do

By the end, you should be able to:

- explain a linear system, sparsity, residual, error, and vector norm;
- calculate a small SpMV, AXPY, dot product, and allreduce by hand;
- explain why CG requires a symmetric positive-definite matrix and why
  BiCGStab is used for general nonsymmetric systems;
- trace every line of one BiCGStab iteration and identify its two SpMVs, six
  AXPY-style vector passes, and five global dot/reduction sequences;
- explain why the SDK collective covers the complete rectangular PE grid;
- map the mathematics to the Python driver, CSL kernel, stencil library, and
  allreduce library;
- run the prepared experiments, preserve their evidence, and diagnose common
  failures;
- prove that the dedicated unequal-neighbor stencil is genuinely
  nonsymmetric and interpret its convergence evidence;
- distinguish convergence, recursive residual, backward error, host/WSE
  solution discrepancy,
  device cycles, device runtime, and end-to-end wall time; and
- compare CG and BiCGStab on a matched SPD system using total SpMVs,
  solver-region full-rectangle dot-product reductions, accuracy checks, and
  device time rather than only iteration count; and
- interpret a fixed-grid local-length sweep without confusing it with PE-count
  strong scaling or weak scaling; and
- reproduce and interpret the dedicated nonsymmetric experiment, then design a
  controlled follow-up.

## Three supported learning paths

| Path | Time | Best for | Required material |
|---|---:|---|---|
| Orientation | 90 min | Getting the big picture | Slides 1–18, cheat sheet, Labs 0–2 |
| Workshop | 1 day, about 6.5 h | Understanding and running the example | Full deck, Student Guide 1–12, Labs 0–6 |
| Mastery | 8 sessions, about 12–15 h | Independent explanation and experimentation | Everything, including exercises and capstone |

The mastery path is recommended for a true beginner. The short paths are
previews, not replacements for practice.

## The central conclusion from our implementation study

The solver's dot-product collectives operate across the entire
`width × height` PE rectangle. The code uses row reduction, then column
reduction on the last column, then a two-stage broadcast. Those are phases of
one rectangle-wide allreduce—not separate row-only or column-only collectives.
The successful 4 × 6 run demonstrates that the topology is rectangular rather
than square-only.

## Evidence used by the course

The course is grounded in the local SDK 2.10.0 source and the prepared
experiment at:

- `../../../sdk-examples-v2.10.0/benchmarks/bicgstab/` in the enclosing
  workspace; and
- `../../experiments/007_official_bicgstab_f32/` relative to the repository
  root.

The two official-driver SPD baseline cases are:

| Case | PE grid | Unknowns | Iterations | Recursive `sqrt(xi)` | Device time | Wall time |
|---|---:|---:|---:|---:|---:|---:|
| `square_5x5_z5` | 5 × 5 | 125 | 6 | 0.5300786 | 81.4388 µs | 22.010625 s |
| `rectangle_4x6_z8` | 4 × 6 | 192 | 6 | 1.0619651 | 90.8494 µs | 22.934508 s |

Both emitted `SUCCESS!` and met the example's stopping test.

The matched CG follow-up is now complete on the same two SPD cases. CG
converged in 9 iterations on each case versus BiCGStab's 6, but used 10 versus
13 total SpMVs and 19 versus 31 full-rectangle reductions. Its measured device
time was 62.4294 us and 69.6188 us, 23.342% and 23.369% below BiCGStab. See the
[beginner comparison lesson](CG_VS_BICGSTAB_SPD_RESULTS.md) and the
[technical comparison record](../../experiments/008_cg_vs_bicgstab_spd/COMPARISON_RESULTS.md).

These table values are from the independent July 20, 2026 reproduction on the
current remote host. It produced the same iteration counts, final device values,
cycles, and device runtimes; only end-to-end wall time changed. See
[the current-host validation](../../experiments/007_official_bicgstab_f32/VALIDATION_20260720.md)
for the evidence and integrity hashes.

A third controlled case, `nonsymmetric_4x6_z8`, was run on July 20 with
west/east coefficients `-0.75/-1.25`. Its `A-A^T` infinity norm is `1.0`, while
its symmetric part exactly matches the SPD baseline. It converged in 6
iterations; the freshly recomputed relative L2 residual was `7.32575429e-4`,
device time was 90.8482 us, and wall time was 22.692685 s. See the
[nonsymmetric result record](../../experiments/007_official_bicgstab_f32/NONSYMMETRIC_RESULTS.md).

## How to study effectively

- Predict before revealing an answer.
- Calculate tiny examples by hand before reading the corresponding code.
- Say what every symbol means in words; do not memorize recurrences as a
  symbol string.
- Separate local arithmetic from global communication on every operation.
- For every experimental claim, point to the raw measurement that supports it.
- Revisit the five-minute retrieval prompts one day and one week later.
