# Oracle migration record: pre-amendment mesh reduction order

## Verdict

The two failing legacy host tests observed on 2026-07-25 are stale
pre-amendment fixtures. They are not evidence of NumPy drift and do not
invalidate the sealed Gate E campaign.

## Reproduction

The accepted early M1/Gate B host records bind `m1_reference.py` SHA
`2f0f1cd4...`. That oracle initialized a mesh sum with raw `+0.0` and added
rank contributions from rank 0 onward.

Gate E Preregistration Amendment 1 prospectively corrected the oracle to match
the implemented SDK reduction order: initialize from the last PE's local
value, then receive and accumulate the remaining ranks. The current
`m1_reference.py` SHA begins `52cec338...`.

Changing only that reduction-order rule gives:

| Oracle contract | strict iterations | residual replacements |
|---|---:|---:|
| historical pre-amendment | `(54,55)` | `(7,8)` |
| corrected device-order | `(54,54)` | `(7,7)` |

Reinstating the historical order reproduces every legacy expected Gate B hash
exactly. The corrected order reproduces the sealed simulator hashes for `x`,
`r`, `z`, `p_next`, and `Ap` in `M3_PCG_ONE_UPDATE_RESULT.json`; its replicated
diagnostics and metrics also match the sealed device record exactly. Both
corrected strict solves pass their independent fresh-residual gates.

NumPy 1.26.4 and 2.4.4 produce identical corrected hashes and iteration
counts. The sealed SDK log establishes container Python 3.11 but does not
capture the Python patch or NumPy version. That provenance gap should be fixed
for future runs, but it does not explain these failures.

## Policy

1. Do not revert the corrected last-PE reduction oracle.
2. Preserve old hashes only as explicitly labeled pre-amendment historical
   fixtures.
3. Bind live tests to the corrected reduction contract and the sealed
   simulator hashes through a reviewed test-fixture migration.
4. Keep fresh residual, KKT, charge, and observable gates as the scientific
   correctness criteria.
5. Future retained evidence must capture the SDK image digest, exact Python
   executable and version, wheel hashes, `numpy.show_runtime()`, OS/libc,
   architecture, and CPU-dispatch details.

This record changes no frozen preregistration, source, result, or sealed
evidence. It documents why the live legacy expectations require migration.
