# Prospective full3000 mixed-operator numerical gate

The runtime-only launcher and actual independent oracle remain to be completed.
This document specifies the gate before any native H evaluation. No new tolerance
may be chosen after inspecting native outputs. Protocol-only PASS is insufficient.

## Inputs and sequence

Use `input-v1`, derived from exactly the frozen represented FP32 frame997 matrix.
Archive SHA256: `3f705d2612c87c0d4aa59f01d7e81a0dcdfdfa6746bda629434d7b3afe28d79b`.
It contains nine native matrix arrays and two row-owned source vectors. The chi
vector comes from the frozen chemical input. The second vector is exactly
`(-1)^i * (2*i+1) / 4096`, for i=0..2999, an operator probe with distinct signed
magnitudes. It is not a charge solution or a physical simulation.

One simulator session, matrix upload once, four calls in the unchanged kernel's
fixed sequence: ordinary(chi), Kahan(probe), Kahan(chi), ordinary(probe). No native
input vector may be supplied directly to bypass the rectangular redistribution.
Verify the initial and final matrix bit patterns, all PE row/native-input words,
every status/control receipt, and both output aliases. Preserve a failure before
stopping; no later calls after a failed protocol check.

## Canonical Kahan reference

For each row, visit the exact CSR entries in ascending global-column order.
Initialize sum and correction to positive FP32 zero. At each nonzero perform
separately rounded binary32 operations:

```
product = H_ij * v_j
adjusted = product + sign_flip(correction)
updated = sum + adjusted
difference = updated + sign_flip(sum)
correction = difference + sign_flip(adjusted)
sum = updated
```

Return sum, without adding the correction. The independent host implementation
must use explicit FP32 temporaries and preserve signed-zero bits. Require exact
word equality for all3000 outputs in each Kahan call. Count and validate all
represented coefficients; skip stored padding, not mathematical nonzeros. This
comparison qualifies the H operator, not a subsequent solver trajectory.

## Ordinary SpMV reference

The native ordinary directional sums depend on legal train order. Do not compare
them bitwise to NumPy CSR or require equality to the Kahan result. Instead compute
the exact dyadic dot product and exact absolute product sum of the represented
H32 and v32, row by row, outside the VM. Reuse the preserved exact-dyadic helper
only after authenticating it; independently verify its actual-frame inputs and
its assumptions. No rounded FP64 sum substitutes for the exact acceptance test.

For the retained source, a conservative per-term dependency depth is117:
one product rounding, at most75 local accumulation additions, one north/south
merge, and at most40 owner additions. There is at most one entry per column in
a row of a75-column block. This bound permits either separate multiply/add or a
fused operation with fewer roundings. It does not excuse arbitrary compiler
arithmetic or an indexing error.

With unit roundoff u=2^-24, require, using exact rational comparisons:

```
abs(native_output - exact_dot) <= (117 / (2^24 - 117)) * exact_sum_abs_products
```

Before native launch, check the inputs and all exact products have a common
dyadic quantum at least2^-126, so cancellation cannot produce a nonzero subnormal
under the assumed arithmetic. Check the error-enlarged absolute sum stays below
the maximum finite FP32 value. Reject the fixture if these conditions fail;
do not silently change the bound or enable a different denormal policy.

## Evidence and interpretation

The independent audit must authenticate the compiled-source/ELF inventory, input
package, complete returned capture, process termination, and every output array.
It must recompute protocol expectations independently of the device and verify
both numerical rules above. A complete four-call result is required; a passing
prefix does not qualify the whole operation.

Root timestamps describe the instrumented region from READY release to DONE
gather. It includes preparation, redistribution, barriers and native H work. It
excludes PRECHECK, host transfers, compilation and the final DONE broadcast.
The standalone wrapper has setup/completion work that a future resident solver
will arrange differently. Report no pure-kernel latency, full-solver speedup,
physical-chip time or accepted QEq endpoint from these intervals. No numerical
or timing output has been generated for this full3000 shared path yet.
