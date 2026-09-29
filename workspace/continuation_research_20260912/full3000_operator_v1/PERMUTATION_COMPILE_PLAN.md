# Prospective compile-only comparison

## Question

Does balancing the same full 3,000-row matrix reduce the actual maximum static
memory footprint of the existing ordinary/Kahan operator on 1,000 PEs?

The completed ordinary baseline has a maximum static end of 48,320 bytes and
832 bytes of space below the 49,152-byte boundary. One baseline ordinary call
is numerically qualified. Its 276,282-cycle wrapper interval is not a
performance result for the candidate below.

## Fixed candidate

- Matrix: unchanged frame-997 H32 coefficient bits, 1,259,670 entries.
- Permutation: the already recorded `default_rng(0)` result, with
  `p[new] = old` and `H_new = H_old[p, :][:, p]`.
- Selection disclosure: seed 0 is the first tested seed and also has the lowest
  observed maximum block count among the three reported seeds. This is an
  exploratory memory candidate selected after the structural comparison.
- Grid: unchanged 40 columns by 25 rows; 120-row by 75-column matrix blocks.
- Capacity: Z=1,380, C=75, R=120. Change only matrix initializers, input identity,
  the compile parameter, and its matching capacity assertion. Preserve all
  arithmetic, communication, callback and instrumentation code.
- Consistently permute chi and the probe if carried as input evidence. Neither
  expected outputs nor a solver are part of this compiler-only operation.

## Gate and evidence

Before launch, independently decode packed coefficients and invert the
permutation back to every original coordinate and FP32 bit pattern. Check
padding and all generated source literals. Review the exact source delta and
run bounded local tests. Use a new candidate-specific initializer inspector;
do not weaken or modify any earlier frozen gate.

Compile once in a fresh namespace with a 1,200-second compiler bound, no
simulator, scientific entrypoint, retry, cleanup or overwrite. Authenticate the
pinned compiler environment and preserve its complete output. Inspect all
1,000 compute images and all nine initialized matrix arrays in each image.
Report actual maximum static end and minimum static headroom, separately from
the raw 4,710-byte matrix-array saving. Inspect code/data placement rather than
assuming the raw saving equals the linked saving.

The numerical baseline receipt must be completely retrieved and locally
verified. Begin the new durable VM job before acknowledging the prior receipt.
Leave the new result awaiting acknowledgement and keep the VM running.

## Decision

A passing compile with lower actual static end establishes a compiled-memory
improvement for this matrix and operator. It does not qualify candidate runtime
correctness, stack safety, full resident solver fit, speedup, or a new research
method. A later matched runtime must use the unchanged numerical tolerance and
report the same instrumented interval as the baseline. All three structural
seeds remain reported, including the two candidates not compiled here.
