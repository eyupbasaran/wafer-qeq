# Independent paired-SpMV prelaunch review

Date: 2026-09-09. Scope: frozen 12-row, four-owner, two-RHS, three-epoch
correctness fixture. No SSH, SDK import, compiler, simulator or physical device
execution was performed by this reviewer. Preserved transport v1 was read only.

## Assessment

No concrete prelaunch source blocker was found. Compiler acceptance, automatic
DSR allocation and actual device behavior remain unverified by these local tests.

The kernel uses documented two-element memory DSD forms of `@fmuls` followed by
`@fadds`, synchronously. No two-scalar builtin overload or fused multiply-add is
assumed. The public [Cerebras builtin reference](https://cerebras-sdk-docs-130.netlify.app/csl/language/builtins)
documents the selected DSD/scalar operand forms. That public version is older
than installed SDK 2.10; the actual compile remains the authoritative API check.

The two DSD lanes correspond to the two RHS values. Each row accumulator starts
at +0; products are rounded before addition. The local pass reads only slots
0–2 after owned words are copied and before the first traffic phase. The remote
pass and original-order diagnostic pass follow the PE's expected communication.
The final addition combines the separately rounded local and remote subtotals.
This computes the declared decomposition; it does not demonstrate overlap.

The configuration gate checks rowptr start, monotonicity, 14-entry capacity,
active slot bounds, finite coefficient encodings and padding sentinels before
CSR indices are narrowed or dereferenced. Input and intermediate normal-or-zero
conditions are checked by the pinned fixture generator, rather than claimed for
arbitrary uploaded data. A malformed received tag can leave poisoned arithmetic
input, but counters still record failure and the host rejects the run. The
positive frozen fixture does not exercise arbitrary-message fault containment.

## Independent checks

`test_actual_spmv_outputs.py` does not import the new fixture generator or its
numerical reference routine. It defines the dense graph independently and uses
an integer-based, exact-rational binary32 ties-to-even rounder to build all 288
expected scalar outputs. It separately recomputes every FP64 reference and
gamma-based absolute error bound from exact graph products.

The final record is `evidence-v4/result.json`: 13 tests passed. It binds fixture
SHA-256 `88955cfd9a9ef0f88491ccddddf06daa555c70706b42c908121b8d08348129db`
and driver SHA-256 `591f90cc9e8238dee65e8b8aa222527567f9bf3f62d93519278477b7454c0fa7`.

The tests reject numeric-field bit corruption, NaN/Inf, incorrect dtype/shape,
owner/epoch/RHS/component permutations, unwritten readback poison, doubled
paired-entry counts and substitution of original CSR order for split order.
An injected bad device value fails the FP64 bound even when its expected FP32
bits are deliberately changed to match. A runtime test double verifies that
numeric outputs are obtained through poisoned D2H buffers, are never uploaded,
and are saved before validation rejects an injected output corruption.

Evidence-v1 preserves a review-harness setup failure caused by a NumPy signed
integer/uint32 in-place cast. Zero tests ran in that record. Only the new review
script was corrected; evidence-v2 (9 tests), v3 (12 tests) and v4 (13 tests) are
preserved separately. These are local test generations, not device attempts.

## Limits

One scalar differs between the declared split and original CSR summation
orders. Both require their own predeclared exact-bits reference and FP64 error
bound. Passing this fixture establishes neither arbitrary-matrix numerical
coverage nor PCG convergence, device speed, scaling or water3000 execution.
