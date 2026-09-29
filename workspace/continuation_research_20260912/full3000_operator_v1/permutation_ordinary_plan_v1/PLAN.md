# Prospective matched ordinary permutation validation

## Decision

The preserved **ordinary** exact-dyadic oracle can be reused after inverse
permutation of candidate output rows. Keep its bytes and gamma117 rule unchanged.
This is a new candidate-to-original equivalence binding, not a change to the old
input identity or an assertion that an old runtime gate accepted the candidate.
No new numerical reference, H product, Kahan result or runtime was computed for
this plan.

With `p[new] = old`, the candidate has `H'[i,j] = H[p[i],p[j]]` and
`v'[j] = v[p[j]]`. Therefore its exact row result and absolute product sum obey
`d'[i] = d[p[i]]` and `S'[i] = S[p[i]]`, where
`d[r] = sum_j H[r,j] v[j]` and `S[r] = sum_j abs(H[r,j] v[j])`.
This follows by a bijection of identical coefficient/vector-bit pairs. The local
candidate preparation already checked every packed coefficient back to its
original coordinate and checked both permuted vector inputs bitwise. Recomputing
the same exact sums would not add a necessary assumption check here.

The numerical-only adapter for a future captured **new-row-ordered** uint32[3000]
output is:

```python
old_order_bits = np.ascontiguousarray(candidate_bits[old_to_new])
verdict = numerical_oracle.audit_output_bits(old_order_bits, 0, 'chi', old_oracle)
```

Equivalently, `old_order_bits[new_to_old] = candidate_bits`. Both output aliases
must be decoded and matched in candidate row order before applying this mapping.
Do not use `candidate_bits[new_to_old]` as the inverse gather.

## Why the same 117 remains valid

The ordinary source `hypersparse_spmv/pe.csl` is byte-identical to the baseline,
SHA-256 `cbf2b533632adb12297bc4a4d8605739a7d58a0d01ab3df458971df4d93e717b`.
The grid and 75-column blocks are unchanged. Its conservative per-term depth is:

| Stage | Maximum rounding depth | Source |
| --- | ---: | --- |
| Form one FP32 product | 1 | `compute_north_fn`, `compute_south_fn` |
| Accumulate within one block row | 75 | Same functions; one entry per distinct column |
| Merge north/south row sums | 1 | `start_reduce` |
| Add the block contribution at its row owner | 40 | `start_reduce`, `reduce_local_west`, `reduce_local_east` |
| Total | 117 | Same bound as the preserved gate |

The local input contribution uses one of the two directional buffers exactly
once. West/east forwarding copies a contribution until its owner consumes it;
there are at most 40 column-block contributions per output row. The order and
grouping can change under permutation, but these depth bounds cover those changes.
Maximum within-block column NNZ falling from 55 to 32 changes work across rows;
it is not the 75-term row bound and does not justify lowering gamma117.

The assumptions remain: exact unique packing and single consumption; normal
binary32 round-to-nearest arithmetic; separate multiply/add or an FMA with no
greater error; no arbitrary arithmetic transformation; valid communication and
initialization; and no subnormal/overflow intermediate. Input-bit permutation
preserves the oracle's minimum input quantum (-75). Identical per-row product
multisets preserve its minimum product quantum (-92) and strict error-enlarged
absolute-sum overflow bound. All partial groups are subsets of the same row terms.
The existing exact rule therefore remains:

`abs(output - exact_dot) <= 117 / (2^24 - 117) * exact_sum_abs_products`.

The preserved oracle manifest is
`6d00cff4c20eb3e34ec98b2761109c84d32b2d921eb279fcc9c567334fb652f3`;
its producer is `b055875145bb18517538140ab56be4765cd6860aed9ce3217fbcf02f67445ecc`.
Keep `load_oracle` pinned to its original fixture. Authenticate the new candidate
separately and bind the exact permutation proof before reusing these references.

## Next operation, after compile-only checks pass

1. Check candidate linked memory and all 1,000 ELF initializer payloads against
   its own new manifest. Preserve the identity build and all earlier evidence.
2. Prepare one matched, separately named ordinary-chi operation: same 40x25 grid,
   epoch 1/mode 0, compiled-in matrix, one entrypoint, and the same instrumentation
   and capture scope as the validated identity ordinary run. Keep all 21 snapshot
   outputs, prefix echoes, protocol/input checks and output aliases. No Kahan call.
3. Bind candidate input `9e4e6fe842575d665a076c1224c48be7384d39d6e978bddf968ad860f76b0da1`,
   initializer manifest `fcc696afa724f19dcbfde95ddbb837c80ac807be5b427212f459a016cb632f1d`,
   and permutation `0589af575fe66a19fe30980607c9f0657cf54e952f8699d7b6a38f4e3a11c182`.
   Protocol expectations use the candidate row/vector order. Numerical comparison
   alone maps returned rows back to the original oracle order.
4. Require complete protocol and ordinary numerical PASS before interpreting the
   instrumented READY-to-DONE interval. Compare the same interval and disclose
   excluded host transfers, PRECHECK, compilation and final DONE broadcast.
5. Treat one matched result as an exploratory data point. Repeated runs of both
   orderings would be needed to characterize variability. This plan neither
   schedules those runs nor claims pure SpMV, full-solver or physical-chip speedup.

Seed 0 was selected after all three structural results were reported, and was
also the structurally best of those seeds. Preserve that disclosure. Kahan's
ascending-column summation order changes under permutation, so its original
bitwise reference must **not** be reused as a Kahan equivalence claim.
