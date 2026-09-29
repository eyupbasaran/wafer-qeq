# Native sqrt contract: source review

12 September 2026 (Europe/Istanbul). Read-only inspection of local SDK examples,
existing textual results, and public primary documentation. No new numerical
tests, NPZ loads, corpus replay, H products, native execution or VM connection.

## Local evidence first

The available `sdk-examples-v2.10.0` checkout is at commit
`4866cf330333446cb5e529e10f36be4600d1df29`. Filename and text searches found calls
to the imported math library, not its implementation or an accuracy contract.
This is a search of this workspace, not proof about files inside the remote SDK
image. The README points to the official SDK documentation.

- [BiCGStab blas.csl:174](</C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl:174>) uses `math_lib.sqrt(sum)` for the local norm after scaling.
- [Allreduce pe.csl:605](</C:/Users/eyupa/Documents/Cerebras 2/sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl:605>) applies `math_lib.sqrt(xreg)` after its norm reduction. Neither usage asserts correct rounding or a ULP bound.
- The local examples release notes contain no sqrt accuracy statement. They are example-repository notes, not an implementation specification.

## Primary online sources

Accessed 12 September 2026. The README's `sdk.cerebras.net` redirects to
`sdk.cerebras.ai`. These are live public documents, not a byte-pinned specification
of the previously run SDK image. No source below documents a sqrt rounding/error
guarantee for that binary.

1. [Cerebras SDK Libraries, Math Functions](https://sdk.cerebras.ai/csl/language/libraries). Documents generic runtime `sqrt` and typed `sqrt_f32`, alongside `inv`, `invsqrt`, and `pow`. The suffix selects the type; no higher-accuracy mode is stated. Short quote: “fn sqrt_f32(x: f32) f32”. The math section provides no sqrt ULP, relative-error, correct-rounding, monotonicity, or subnormal guarantee; its explicit accuracy note concerns sin/cos instead. This is a bounded finding from the reviewed section, not proof that no unpublished guarantee exists.
2. [Cerebras SDK Type System, Numeric Types and comptime_float](https://sdk.cerebras.ai/csl/language/types). Lists f16/bf16/cb16/f32 plus comptime_float; no runtime f64 is listed. Quote: “All values of type `comptime_float` must be comptime-known”. Consequently, a double-precision literal is not a documented runtime-double sqrt alternative. Integer types and integer arithmetic/bitwise operations are documented.
3. [Cerebras SDK Builtins, @bitcast and DSD operations](https://sdk.cerebras.ai/csl/language/builtins). Quote: “Reinterpret the raw bits of the input value as a value of another type.” Documents same-width bit reinterpretation and integer/FP operations. The reviewed builtin inventory supplies no correctly-rounded sqrt entry point or sqrt rounding-mode selector. Its float-to-integer conversion rule does not specify sqrt rounding.
4. [Cerebras CSL Compiler](https://sdk.cerebras.ai/csl/csl-compiler). The documented option inventory has no exact-sqrt or FP32 rounding-mode switch. The documented floating-format option concerns FP16, not an FP32 sqrt accuracy contract. This does not rule out undocumented compiler internals.
5. [Cerebras SDK Release Notes, Version 2.10.0](https://sdk.cerebras.ai/sdk-release-notes/sdk-rel-notes-cumulative). Dates 2.10.0 to 15 March 2026; the reviewed section does not add a sqrt accuracy guarantee. Release numbering alone does not identify the exact math-library lowering in the pinned image.

## Preserved observation, not a universal bound

The existing [diagnostic](</C:/Users/eyupa/Documents/Cerebras 2/continuation_research_20260911/native_checkpoint_scalar_v1/review/DIAGNOSTIC.md>) records B's matching numerator-square input `0x318ad2da`, native sqrt output `0x38854d50`, and independently correctly rounded output `0x38854d51`. The first observable divergence is at the sqrt boundary; library implementation versus compiler lowering is not isolated. Eta subsequently changes too. The 128 mismatched scalar words are two fields replicated over 64 PEs, not 128 independent errors. A/B/A supplies two distinct native inputs, not a general 1-ULP guarantee. The old strict qualification remains FAIL despite unchanged decisions.

## Local SHA-256 pins

| File | SHA-256 |
|---|---|
| sdk-examples-v2.10.0/README.rst | `0af38bf0faca738f90295fc9ccf7c14f328085b2e3881927de73717ae460fe77` |
| sdk-examples-v2.10.0/RELEASE-NOTES.rst | `d892c4cbce42c130b668225f14848ed271125cafe2fa096f47e72cf52db8bf97` |
| sdk-examples-v2.10.0/benchmarks/bicgstab/src/blas.csl | `23f0e0c89020e9f38ce033fd4463c70767f636fcbb92dcbdc6b55cb023c0b1a9` |
| sdk-examples-v2.10.0/benchmarks/benchmark-libs/allreduce/pe.csl | `64c7ed3c95d38875d2966386ebfdc4debda7e45f0db020a40124fbf148dd19a7` |
| native_checkpoint_scalar_v1/PLAN.md | `afbc92eeb3fa5bbba7090d9457c237e0676d7cd263a2c3f7719cd0aa5b5ec9df` |
| native_checkpoint_scalar_v1/RESULT.md | `97ecb215d26c73343812de2bf246787f7f1a0ce4a04493a6b22f0f5150ab2239` |
| native_checkpoint_scalar_v1/review/DIAGNOSTIC.md | `522b0ff9fd72caa16e17e1797552b5ff71f35ae6fd682cee87ea990d20783cdf` |
| native_checkpoint_scalar_v1/review/device-evidence-v1/result.json | `c80e9ff54229675f64ed6be00443d363b10a64b6530f22eb9fee5e46f29ab12b` |

The final four paths are under `continuation_research_20260911`. Existing result
statements were read, not recomputed or altered. Public sources were consulted
only for the language/library contract, not for any dataset or numerical result.
