# Stage B: conditional FP32 SpMV numerical contract

Status as of 2026-09-06: the host oracle and all three frozen input-domain checks pass. Device qualification remains open. No SDK output or device timing was used to choose the bound.

## Scope and interface

The reference is the exact real sum of the supplied FP32 matrix coefficients times the supplied FP32 input vector. It measures arithmetic error in this SpMV, independently of the parent ELL reduction order. It does not establish PCG convergence, QEq chemistry accuracy, source safety, or a speedup.

```python
oracle = numerics.build_oracle(H, P, active_mask, width=15, height=7)
description = oracle.report()
check = oracle.validate_output(Y)
```

`H` is FP32 `[N,N]`; `P` and canonical captured `Y` are FP32 `[N,2]`. The caller authenticates the frozen matrix, vectors, mask, source and ownership conversions. The oracle performs no I/O. Its reports contain input identities, exact rational reference/bound/error values, display-only binary64 values and explicit open assumptions. Malformed inputs, unsupported numerical domains and malformed captures raise `ValueError`. A well-formed result outside the bound returns `passed=False` with every failed row/RHS. `device_gate_ready` is always false in this version, including when `passed=True`.

The Stage A coordinate validator must first establish one stored coefficient per coordinate and exact preservation of all active coefficients, including the 14 stored numerical zeros. The dense numerical oracle cannot detect a transport conversion, dropped explicit zero or duplicate coordinate by itself.

## Fixed forward-error bound

Let `u=2^-24`, `bx=ceil(N/width)`, `L=bx+width+2` and `gamma_L=L*u/(1-L*u)`. For each row `i` and RHS `r`, compute using exact rational arithmetic:

```
s[i,r] = sum_j exact(H[i,j]) * exact(P[j,r])
S[i,r] = sum_j abs(exact(H[i,j]) * exact(P[j,r]))
B[i,r] = gamma_L * S[i,r]
```

Accept an active result only when `abs(exact(Y[i,r])-s[i,r]) <= B[i,r]`. This is an absolute forward-error test scaled by the sum of absolute products, not by the possibly canceled output. A zero scale gives an exact zero bound. There is no empirical absolute floor, measured-error multiplier, relative-output fallback or post-result tolerance adjustment.

Every finite binary32 is represented exactly in binary64. Conversion to Python `Fraction` therefore loses no input bits numerically; all products, sums, bounds and acceptance comparisons then use exact integers/rationals. Binary64 display values do not decide acceptance. Displayed bounds are rounded upward when needed.

The standard model `fl(z)=z*(1+delta)`, `abs(delta)<=u`, requires the stated range/arithmetic assumptions. A term traversing at most `L` roundings has a multiplicative perturbation bounded by `gamma_L`; summing its absolute contribution gives the bound above. This is a standard conservative rounding-error argument, not a new numerical result. See Jeannerod and Rump, *Improved Error Bounds for Inner Products in Floating-Point Arithmetic*, SIAM J. Matrix Anal. Appl. 34(2), 2013, equations 1.1–1.3 and their underflow discussion. [Author-hosted paper](https://www.tuhh.de/ti3/paper/rump/JeaRu13.pdf), [publisher](https://epubs.siam.org/doi/10.1137/120894488).

## Source-grounded rounding depth

Reviewed source: official `rel-sdk-2.10.0` branch commit `06ffd5961e8d35b6324e0ebf6595fe4a5a87c2e1`, `benchmarks/spmv-hypersparse/src/hypersparse_spmv/pe.csl`. Line references below refer to the preserved vendor source, before any derivative.

| Arithmetic on a term's path | Conservative depth | Source |
|---|---:|---|
| FP32 coefficient times FP32 input | 1 | North/south product-add expressions, lines 623 and 649 |
| Additions within its north or south row accumulator | `bx` | `compute_north_fn`, lines 605–629; `compute_south_fn`, 631–655 |
| Merge the north and south row contributions | 1 | `start_reduce`, line 761 |
| Accumulate block contributions into the owned output | `width` | Lines 778, 871 and 907 |

Thus `L=7+15+2=24` for the selected 105-row, 15-by-7 case. The count is the maximum rounding depth seen by one term, not the total number of operations in a row or the kernel. Counting the first addition to zero is conservative. A unique row has at most `bx` coefficients in a column block. North/south assignment partitions those coefficients. A unique row has at most one merged contribution per column block, hence at most `width` owner additions. `reduce_local_west` and `reduce_local_east` forward unmatched row entries without intermediate floating-point addition; the additions occur at the owner. Local-train selection (`compute_local_task`, lines 1542–1563) must consume the local X segment once through either north or south.

Fusing a product and accumulation into a correctly rounded FP32 FMA removes a rounding from this conservative path. The same bound covers that lowering. This is an allowance under the arithmetic model, not evidence that this compiler emits FMA or that a target's FPU mode has been verified.

The depth requires exactly-once traversal, routing, completion and output ownership. It is invalid if a contribution is duplicated, dropped, mixed with another call or updated through a race. The original unsigned reverse-loop concern at line 614 remains a separate source gate. A numerical pass cannot certify this loop or asynchronous scheduling. Any count-based derivative must preserve this arithmetic graph and be separately authenticated and qualified.

## Certified range: avoid unverified underflow behavior

The implementation rejects nonfinite and subnormal H/P inputs. For each row/RHS, every exact nonzero product is dyadic. Let `q` be the smallest exponent after removing powers of two from those products' integer numerators. The oracle requires `q>=-126`; all-zero term sets pass directly.

Every exact product is then an integer multiple of `2^q`. Normal round-to-nearest binary32 rounding preserves this grid: a grid point is either exactly representable at the local precision, or the coarser representable grid remains a multiple of `2^q`. Additions and the exact operation underlying FMA preserve the grid as well. By induction, every nonzero intermediate is at least `2^q>=2^-126`, even after cancellation. Zero is permitted. This excludes gradual-underflow and flush-to-zero differences for this certified operation graph without assuming undocumented subnormal handling.

The sufficient certificate deliberately rejects some otherwise valid finite FP32 problems. A product grid below `2^-126` is a failed qualification, with no fallback bound. It must not be described as a general guarantee for arbitrary FP32 SpMV.

## Overflow and captured values

For each output the oracle also requires `S/(1-L*u) <= max_finite_binary32`, where `max_finite_binary32=(2^24-1)*2^104`. Any permitted partial sum contains a subset of the original terms, with a bounded rounding-depth amplification. Its magnitude is therefore below this same conservative envelope. The check also covers products and pre-rounding intermediates under the stated arithmetic model. Highly canceled finite final answers can still fail this sufficient overflow certificate.

Captured outputs must be finite and contain no nonzero subnormal, since a subnormal would contradict the certified product-grid model. Active `+0` and `-0` compare numerically equal. Each inactive input RHS and inactive output RHS must contain exact positive-zero words. The inactive-RHS requirement is an independent data/ABI invariant; it is not waived by an error bound. The last selected event has active mask 2 and therefore requires positive-zero RHS 0.

## Frozen input checks

Source fixture: Stage A `qualification-v1/fixture.npz`, SHA-256 `0b8e07f7a5610c92d735fc37dfd715b73aa7fc641c166cf3c71713e9c302a710`. These values are computed from H/P alone. No SDK result is present.

| Event | Mask | Smallest product-grid exponent | Largest row/RHS bound, approximate | Domain |
|---|---:|---:|---:|---|
| 001 | 3 | -96 | 7.410112200460436e-5 | Pass |
| 023 | 3 | -109 | 9.261458664846363e-8 | Pass |
| 046 | 2 | -118 | 7.468340502625991e-11 | Pass |

The harness will execute eight scalar calls in the declared order: event 001 RHS 0/1, event 023 RHS 0/1, event 046 RHS 0/1, then repeat event 001 RHS 0/1. Each pair must be unpacked and checked separately. A repeat numerical pass alone does not prove state reset, repeated-call bit identity, complete transfer, or timing validity; those remain harness invariants.

## Verification and release decision

`python -B -m unittest test_numerics.py -v` checks exact-reference cancellation that a binary64 sum loses, source-depth arithmetic, zero and signed-zero policy, unchanged rejection bounds, malformed/nonfinite inputs and captures, subnormal and overflow rejections, grouped source-style summation, deterministic reports and all three pinned fixture domains.

The oracle is ready for conditional host use. Device use still requires an authenticated bounded traversal/completion implementation, input/output transfer and ownership checks, repeated-call reset qualification, and evidence that the executed normal FP32 arithmetic obeys round-to-nearest or a tighter error model. This version does not convert those assumptions into a passed device gate.
