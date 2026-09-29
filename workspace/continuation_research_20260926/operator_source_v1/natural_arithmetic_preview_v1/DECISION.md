# Checked natural-CSL arithmetic comparator

Source-only decision, 26 September 2026. No compiler or simulator was invoked.

## Why this comparison is justified

The reference reloads two DSRs for each scalar multiplication and three for each
addition. Its scratch operands also pass through memory. This enforces explicit
instruction boundaries, but its efficiency has not been established. The local
SDK BiCGStab `blas.csl`, lines 180–193, expresses a dot product with plain scalar
addition and multiplication in an `@map` callback. That is evidence for a normal
language idiom, not evidence that an indirect checked Neumaier row can use the
same reduction unchanged.

The [official syntax reference](https://sdk.cerebras.ai/csl/language/syntax#operators)
supports arithmetic operators on floats. Its `noinline` section specifies an
inlining prohibition; it does not promise a rounding mode or a general
contraction barrier. The [builtin reference](https://sdk.cerebras.ai/csl/language/builtins)
documents separate FP32 add/multiply and multiply-add instructions. It does not
establish which instructions a plain expression will emit.

The [public compiler reference](https://sdk.cerebras.ai/csl/csl-compiler) and the
retained installed 2.10.0 `--help-hidden` capture provide no documented FP
contraction/fast-math switch in the inspected option list. This is an evidence
limit, not proof that no internal option exists. No undocumented switch is used.

## Exact source change

Both arms replace `fp_add` and `fp_mul` with typed `f32` `a+b` and `a*b`, followed
by the existing `checked` function. Unused scalar scratch arrays and their DSD/
DSR declarations are removed. Everything else, including all Neumaier statements,
the sign-bit implementation of subtraction, regular-number checks, CSR order,
transport, startup, timestamps and output ABI, remains byte-identical.

The compiler can choose whether to inline these ordinary helpers. Adding
`noinline` now would introduce a second factor and possible call overhead. It
can be a later separately named fallback if actual emitted code or native
qualification identifies contraction as a problem.

## Prospective admission and interpretation

1. Preserve these sources and compile into a fresh namespace with the same SDK,
   architecture, layout and option set as the reference. Admit every linked
   image and replay all 1000 CSR/metadata initializers.
2. Use exactly the existing two changing inputs and the same host-only 6000-word
   FP32 Neumaier oracle. Do not change the oracle or relax comparison tolerance.
3. Under the v2 prefix-readback protocol, require the complete compiled
   initializer proof for every CSR/metadata object on all 1000 logical owners,
   all 6000 dynamic output words, lifecycle, global agreements, transport
   counters and timestamp grammar. Runtime persistence checks cover only the
   static prefixes actually read before and after the resident call. Unread
   static tails have compiled-initializer evidence, not a runtime persistence
   proof. A mismatch is a qualification failure; no full-array runtime
   persistence claim is permitted from prefix captures.
4. Compare dense against sparse under this same arithmetic variant. Separately
   report how each variant changes row time, linked memory and the root interval
   versus explicit-DSR reference. A row-only saving does not establish a whole
   operator saving.
5. Passing two inputs establishes agreement only for these two fixed inputs and
   this compiler build. It does not prove FP equivalence for all normal values,
   overflow/underflow boundaries, other matrices or a complete solver. Inspect
   emitted instructions if a stronger claim is needed.

The candidate is an implementation-quality check. Plain scalar operators,
Neumaier summation and avoiding unnecessary descriptor reloads are established
techniques and do not supply a novelty claim.

## Prospective priority decision

The research controller selected natural-CSL dense and sparse as the primary
comparison pair before observing any runtime timing for either pair. Finish and
preserve the explicit-DSR compilation evidence, then compile and qualify the
natural pair first. Run natural dense before natural sparse so a numeric or
common-lifecycle failure can be diagnosed before paying for a second large run.
Keep the original DSR pair as a correctness-debugging fallback and a possible
later implementation ablation. If natural code fails compilation or exact
qualification, preserve that failure and decide the fallback explicitly; do not
reinterpret the failed candidate's timing as valid.

The loop performs one checked multiply and four checked additions for each
nonzero; the branch chooses one of two correction expressions with equal
operation counts. The reference helper bodies contain two DSR-load calls per
multiply and three per addition, hence 14 source-level calls per nonzero. With
1,259,670 nonzeros, two H applications and one final addition for each of the
6000 computed rows, this is 35,288,760 source-level DSR-load calls. This count is
not a native instruction count, a cycle estimate or a speedup prediction. The
compiler may transform or coalesce some operations. It explains why spending
the first costly simulator pair on the cheaper source idiom is reasonable.

The product and intermediate sums are still inspected by `checked`, and the
product is reused in the Neumaier correction. These observable uses constrain
legal optimizations under strict FP semantics, but the inspected documentation
does not provide a sufficient compiler contract to prove absence of contraction
or reassociation. Typed local variables and ordinary function boundaries alone
are not treated as such a proof. Exact fixture qualification remains necessary.

An instruction listing from the actual compiled row loop could establish
whether that binary contains separate multiplies/adds, FMA, and repeated DSR
loads. Mere instruction counts or ELF text size cannot establish the full
dataflow or arithmetic order. The retained compiler help exposes no documented
assembly/IR emission switch, and no emitted listing was available in the local
artifacts inspected for this review. `cs_readelf` section inspection is not an
instruction-semantic proof. Do not invent an unsupported objdump flag or stall
the bounded experiment waiting for disassembly: run the predeclared exact
output qualification, and limit any resulting equivalence claim to its scope.

## Local evidence identities

- SDK `benchmarks/bicgstab/src/blas.csl`:
  `23f0e0c89020e9f38ce033fd4463c70767f636fcbb92dcbdc6b55cb023c0b1a9`.
- Retained backend `--help-hidden` capture:
  `2eb89f857445b2cf74842ea6d985d76f7f9af6fc66dd8fffb4bf9b5bcf9a02a1`.
- Parent dense manifest:
  `d6947ed068ce1703450901c6e6571d437da7f09d765267eb786eeea049d1e69b`.
- Parent sparse manifest:
  `61bd63606db44cc1cc217b8d986e02b06b5b2c8942287dedeaae30f09c2b30c6`.
