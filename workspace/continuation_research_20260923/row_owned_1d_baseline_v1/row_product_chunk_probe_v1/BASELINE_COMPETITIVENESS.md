# Row-product baseline competitiveness

Source-only assessment, 23 September 2026. No compiler, simulator, or numerical experiment was executed for this note.

## What the existing SDK example establishes

The official [SDK conjugate-gradient example](https://cerebras-sdk-docs-140.netlify.app/csl/code-examples/benchmark-conjugate-gradient) implements a local dot product using `@map`, two memory DSDs, and a reduction function containing `sum.* + xval * yval` (displayed source lines 692–704). The surrounding example solves a seven-point-stencil problem. This is an established SDK programming option for contiguous local dot products; it does not establish its machine instructions, product rounding, accumulation association, or performance for our indexed rows.

The local SDK v2.10.0 file `sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl`, lines 180–193, contains the same dot-product idiom. SHA-256: `23f0e0c89020e9f38ce033fd4463c70767f636fcbb92dcbdc6b55cb023c0b1a9`. This local file is the BiCGStab BLAS implementation; the linked online CG documentation is version 1.4.0. Neither source alone measures the compiler used in our experiments.

## Consequence for the current probe

Our scalar path deliberately reloads DSR state for checked, separately rounded arithmetic. It is a correctness reference, with an unproven claim to baseline efficiency. A chunk64 win against it would identify an implementation improvement under that arithmetic contract. Vector product batching and compensated summation themselves are established techniques.

The current fixed probe includes indexed gathers, checks, product recording, and counters in both timed paths. Chunk packing, DSD setup, and tails are included in the chunk interval. Its synthetic long rows repeat indices; they are primitive stress cases rather than canonical scientific CSR. Scalar-first execution and one observation per path limit performance interpretation.

## Controls needed before a stronger claim

| Control | Question it answers |
|---|---|
| Current scalar versus chunk64, with identical product/reduction checks and readback | Does amortizing explicit DSR setup help this particular strict implementation? |
| Plain CSL loop and SDK-style `@map`, with the same indexed-vector gathering and complete-row timing | Is the improvement retained against a competent SDK idiom? Contiguous-dot timing alone omits a cost our rows must pay. |
| Native arithmetic qualification of each implementation | Does each preserve the intended product/accumulation contract, or meet the same independently checked solver endpoint gates under a different documented contract? |
| Accepted full-solve comparison with matched policy and inputs | Does a row improvement reduce total validated solve cost after scratch, communication, reductions, and changed convergence are included? |

For a strict bitwise comparison, inspect emitted instructions where possible and retain product-level native readbacks. Include nonexact products, cancellation, signed zeros, and chunk boundaries. Do not assume `@map` fuses multiplication and addition, avoids fusion, or preserves forward association. Observed agreement on a finite fixture is bounded evidence, not a proof for every input.

A natural SDK arithmetic baseline may differ in rounding. Report that separately, retaining the same residual, charge-error, and neutrality acceptance gates. Reference answers must remain outside the solver. An implementation that returns earlier without meeting those gates is not an accepted-solve speedup.

Before drawing performance conclusions, include all indexed packing and setup in the relevant interval, match checks and logging, test representative frozen CSR rows, and use repeated or alternating-order measurements. Report linked text, scratch, and low-memory end. A later logging-free production comparison must remove equivalent instrumentation from both arms.

## Decision boundary

If a qualified SDK-style baseline matches or beats chunk64 at complete-row or accepted-solve level, there is no demonstrated chunking advantage. If chunk64 helps only the strict explicit-helper contract, present that narrow engineering result. A publishable claim would require an additional demonstrated interaction with accuracy, mapping, or capacity and evidence that competing implementations cannot obtain the same result at lower total cost.

Reviewed probe source: `derive.py` SHA-256 `ea40498a9a1e0fe75dad9514ffb311d66d53830ede4992edc5f7714b27726b68`; generated kernel SHA-256 `fa1bffa47e05274999911ad5cf80c14f793f96fb30910868eb053d1c4832c19b`; copied scalar-helper block SHA-256 `082d480d190b128ddeeb239172d85617cf50e87cb0b11e636ead078b4df6d2fe`.
