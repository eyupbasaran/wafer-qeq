# Independent prospective numerical-bound review

Assessment: the proposed `gamma117` bound is justified for the inspected arithmetic graph, conditional on single consumption of every matrix coordinate and normal FP32 round-to-nearest arithmetic. It is suitable as a frozen correctness gate. Native 40×25 execution, lowering and scheduling remain unqualified.

## Source and arithmetic depth

Reviewed the selected derivative `profiling_20260905/sdk_spmv_baseline_v1/stage_c_v2/package-v1/source/benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`, SHA-256 `1a33831a523b7fe9346196cc84c1221acf3639bb3cba8211e9b77efe82891472`, and its kernel wrapper. It derives from the [official pinned SDK example](https://github.com/Cerebras/sdk-examples/tree/06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1/benchmarks/spmv-hypersparse); three source files were ported, so this remains an SDK-derived baseline.

For one product's path to its output:

| Source operation | Maximum rounding depth |
|---|---:|
| Scalar multiplication in `compute_north_fn`/`compute_south_fn` (lines 624/650) | 1 |
| Additions within its north or south accumulator; a block has 75 columns | 75 |
| North/south merge in `start_reduce` (line 766) | 1 |
| Final output additions (lines 783, 876, 912); at most 40 block partials | 40 |
| Total | 117 |

The two vertical accumulators hold disjoint column subsets. The guarded local contribution enters one accumulator once (lines 1547–1567). There is no extra factor of two: `S = sum |H32*x32|` already includes both subsets. West/east forwarding uses `mov32` and buffer copies; only the final owner adds that row's block partial. No additional value reduction was found. FMA contraction reduces the worst-case rounding depth; the bound also covers separate multiply/add. Any lowering to reduced precision would invalidate this argument.

## Domain and acceptance requirements

With `u=2^-24`, every term acquires at most 117 rounding factors. Therefore `|captured-z| <= gamma117*S`, where `gamma117=117/(2^24-117)`, under the stated model. Cancellation is handled by the absolute-product scale, without dividing by a small result.

The grid certificate must use a **common dyadic quantum dividing every exact product**, not the smallest product magnitude. The current host implementation strips mantissa trailing zeros and uses the row/RHS minimum product exponent. Quantum ≥ `2^-126` is preserved by normal RNE multiplication, addition and FMA, so a nonzero cancellation intermediate cannot be subnormal. Finite normal-or-zero inputs and `S/(1-117u) <= max_finite_FP32` exclude the remaining underflow/overflow exceptions. These are sufficient, deliberately conservative conditions.

`native_bundle.py` currently saves exact integer numerators/exponents and compares captured FP32 values through exact `Fraction` arithmetic. This resolves the important distinction between the exact gamma gate and an outward FP64 tolerance containing reference-rounding slack. The FP64 fields can support reporting; they should not replace the exact gate.

No installed compiler lowering was inspected for this prospective 40×25 build. Public documentation search did not establish an installed-SDK-specific scalar rounding guarantee. Retain the explicit FP32 model assumption and inspect relevant lowering if evidence contradicts it. Passing the bound does not prove scheduling safety, absence of duplicate work, full QEq accuracy, physical validity, or performance equivalence.

No source edits, fixture generation, SDK invocation, SSH or device execution were performed for this review. The validation skill directed the review toward the exact claim, independent operation counting and explicit unverified assumptions.
