# The interval filter correctly classifies every tested vector

The fixed host predicate completed its full qualification: all 420 exposed real
vectors and all 640 new synthetic vectors agree with independent exact-rational
neutrality. Every saved interval node was separately replayed and its exact
subtree sum enclosed. The old QEq solver and gate were not modified.

## Complete branch and correctness census

| Population | Vectors | Exact positive | Exact negative | Fast accept | Fast reject | Exact fallback | Zero shortcut | Wrong decisions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Exposed real endpoints | 420 | 420 | 0 | 420 | 0 | 0 | 0 | 0 |
| Prospective synthetic vectors | 640 | 209 | 431 | 128 | 392 | 112 | 8 | 0 |

Real inputs contain 171 distinct vectors. Synthetic inputs contain 619 distinct
vectors, not 640 independent physical examples. No real exact-negative vector
exists in this population, so real false-acceptance rate is not estimable.
The synthetic suite was generated after the qualified source freeze with a
fixed generator and seed; it is deliberately structured, not sampled chemistry.

All 112 fallbacks belong to the boundary family: 73 accept and 39 reject after
exact arithmetic. Other synthetic families have no fallback. The 17.5% overall
synthetic fallback rate is an artifact of the prescribed stress mix, not an
estimate of fallback frequency in production. All 420 real endpoints certify
acceptance through the interval path, including the twenty vectors rejected
by the historical NumPy FP32 neutrality gate in the preceding diagnostic.
Fast here names a branch; its name is not a measured speedup claim.

## Verification coverage

Sixteen science shards and sixteen separate audit shards terminated successfully
without retry. They cover all 1,060 fixed input records. The independent checker
used Fraction arithmetic, not the production integer decoder, to reproduce all
rounded tree nodes, check final bounds, validate both fast implications and
verify exact fallback totals. It performed 2,088,120 real and 1,759,184 synthetic
subtree interval-enclosure checks, totaling 3,847,304 checks. This is arithmetic
replay by separately implemented code from the same author, not external
replication or formal verification of the compiler/hardware.

Development qualification included the eighteen previously exposed named
witnesses, five domain refusals, three extreme integer-total tests and five
deliberately corrupted-evidence refusals. The prior FP64 false-accept boundary
witness is routed to exact fallback and correctly rejected. Zero, nonfinite,
subnormal, overflow-scale and inclusive-threshold behavior are retained.

The science driver took 12.172 seconds and the audit driver 32.610 seconds.
These are local orchestration measurements including trace/evidence work, not
solver latency or comparative throughput. The instrumented candidate saves
every tree node; no production-cost claim is made from these timings. All
domain checks, tree construction and fallback are inside the recorded whole
candidate call, while branch-specific times have their narrower labeled scope.

## What is established and what remains

CORRECTNESS.md gives a conditional all-domain argument for finite FP32 vectors
of length 1 through 3000 under the stated IEEE arithmetic assumptions. The tests
exercise the implementation and branch boundaries; they do not turn finite
testing into a universal proof. The exact predicate certifies neutrality only,
not residual, charge error or physical chemistry accuracy. It uses FP64 on the
host and Python integer fallback; it is not a native Cerebras implementation.

This closes the implementation gap exposed by the rounded-reduction witness.
It does not yet show solver-level benefit, fastest-control superiority, unseen
chemical generalization or a publishable novel contribution. Filtered exact
predicates and exact accumulators are established methods. The QEq-specific
research question is whether a fully paid common stopping decision prevents
unnecessary correction or solver work while preserving independent quality.

The next gate must measure that effect in a matched solver workflow, not infer
it from a cheap-looking component or a count of successful tests. No historical
acceptance, cost result, native-fit failure or stronger-control conclusion is
changed. Source, complete input/trace census, all terminal captures, audits and
conditional-proof limits are preserved with this result.
