# Error enclosures for represented QEq solutions

The previous provisional correction checks now have charge-error enclosures
for the exact represented KKT system, under the explicit integer-dot arithmetic
assumptions below. All seven native endpoint records are certified below the
unchanged 1e-6 charge-error gate at their previous passing checkpoints. All
eight constructed stress vectors have lower error bounds above that gate after
one correction. No reference charge vector was loaded by these certificate
programs. This closes a mathematical correctness gap, not the publication,
native-performance or physical-model validation gaps.

## Certificate construction and independent checks

The approximate inverse is only a candidate. A 2^32-denominator rational
inverse R is checked against the original represented K, with the rounding
from K to an auxiliary fixed-point K0 accounted for explicitly. The original
operator and acceptance threshold are not modified.

Four binary64 digit products reconstruct the exact integer matrix defect.
All digits and partial sums satisfy the integer representability bounds in
`PROTOCOL.md`. A second implementation uses different signed quotient/remainder
digits and row blocks. The full residual digests and every exact row sum match;
selected entries also match plain Python integer dot products. All scalar
certificate bounds use exact rational arithmetic and upward integer square
roots, not rounded floating-point comparisons.

| Represented system | Upper bound on inverse defect epsilon | Certified C upper bound, displayed rounded | Certified z upper bound, displayed rounded |
| --- | ---: | ---: | ---: |
| CHO105 | 1.843808154e-7 | 0.5205710777102525 | 0.02705445676320438 |
| Water3000 | 8.772406973e-6 | 0.17926711880504193 | 0.0006080440980851807 |

Both epsilon values are below one, proving nonsingularity under the stated
computation assumptions. The target is the unique neutral KKT solution.
Nonsingularity alone is not a proof of physical model validity or positive
curvature of the charge energy.

## Charge error decisions

The first accepted upper bounds below are rounded displays of rational
certificates; all actual comparisons use the exact stored fractions.

| Actual endpoint | Stationary FSAI step and upper bound | FSAI-CG step and upper bound |
| --- | --- | --- |
| CHO ordinary ABI32 | 1; 6.118574112e-7 | 1; 6.400266688e-7 |
| CHO selective ABI30, two preserved records | 1; 4.035749704e-7 | 1; 4.041618809e-7 |
| CHO accurate ABI30 twice and ABI29 once | 1; 7.390258190e-7 | 1; 8.074143377e-7 |
| Water3000 ABI27 | 3; 6.890543330e-7 | 2; 7.611013305e-7 |

Each method also establishes an error lower bound above 1e-6 for every stress
vector at step one. In particular, the lower-target FP32 counterexample has
a stationary lower bound of 2.777094197e-6 for CHO and 7.935256302e-6 for water.
These now establish represented-system charge violations without treating the
saved FP64 reference as exact. They remain deliberately constructed stress
vectors, not native solver trajectories or a measured failure rate.

All 150 saved FSAI states across the two methods were checked with exact
integer/rational residual arithmetic. A separate direct-Fraction program
independently reconstructed the raw residuals for all 30 first decisive states
(seven accepted plus eight rejected inputs, each under two methods), and
verified rational bound algebra/classification for all 150 states. This is not
an independent raw-residual recomputation of all 150 states. Both audit
implementations are by the same author, not external replication.

## Arithmetic and evidence limits

The matrix digit products assume classical conforming IEEE binary64 dot
products, without reduced precision or Strassen transformations. Under those
assumptions, all products and partial sums are representable integers below
2^53 and are exact in any association, including FMA. Environment metadata,
range checks, 14 construction tests and 14 rational-residual tests are retained.
This is not formal verification of NumPy, BLAS, Python or the CPU binary.

All residuals use q minus t exactly, including subtraction roundoff that would
be lost by a binary64 subtraction. Norm square roots are rounded upward by
integer arithmetic. The certificate checks the represented input matrix and
saved endpoint/correction values. It cannot establish absent runtime matrix
readback, water initial-vector readback, every native recurrence step or the
accuracy of the physical model. Earlier custody and replay limitations remain.

The inverse-defect and correction ideas are established verification methods,
not claimed inventions; see [Rump 2010](https://www.tuhh.de/ti3/rump/intlab/ActaNumerica2010.pdf)
and [Minamihata et al. 2013](https://www.reliable-computing.org/reliable-computing-19-pp-127-141.pdf).
The explicit derivation used here is in `PROTOCOL.md`.

## Cost is not hidden

One water certificate construction used 18.7398969 seconds within the build
child: 1.3695790 seconds for a general dense inverse solve, 8.5665429 for exact
digit-defect calculation, 4.3200129 for rational norm bounds, plus input,
serialization and other overhead. CHO construction used 0.0227966 seconds.
These are single host observations, not a matched speed benchmark.

Water construction solves 3,001 right-hand sides, makes four equivalent full
digit matrix products (108,108,036,004 scalar digit products), and holds a
72,048,008-byte dense inverse and an equally sized quantized copy. Its named
persistent dense arrays total 360,192,032 bytes, excluding transient digit,
object, factorization and library buffers; this is not measured peak memory.
Independent verification repeats substantial work. This setup is not cheap,
not native PE resident, and not justified as amortized without a use case.

The capped child wall times were:

| Stage | Wall seconds |
| --- | ---: |
| Inverse certificates and construction tests | 19.3450768 |
| Independent full defect and constants audit | 15.9457759 |
| Exact enclosure of 150 saved states | 7.3509567 |
| Independent direct-Fraction decision audit | 34.2450447 |

All children terminated successfully under 300 seconds. The state checker
performed 150 exact sparse H products, totalling 63,407,400 coefficient
products. These are offline certification costs, not solver cycles. The
original extra correction, factor, setup, permutation and reduction costs in
the predecessor reports still apply. Fewer CG updates remain no speed claim.

An initial invocation of the historical 180-second launcher rejected a
300-second argument before creating any child or output directory. Its
pre-execution failure is recorded in `LAUNCHER_PREFLIGHT.json`; the old runner
was preserved, and a dedicated capped runner launched the single admitted
experiment. No numerical run or uncertain operation was blindly retried.

## Publication decision

This is stronger verification evidence than the earlier provisional bound.
It is not yet a demonstrated publishable contribution: the method is known,
the evidence uses two exposed matrices, and the dense inverse setup may be
more burdensome than simply computing a reference solution for the same
fixed problem. The strongest useful cost comparison is still missing.

Next falsifiable question: can the frozen sparse FSAI factor yield a valid
operator bound without a dense inverse, at a cost that competes with a direct
validated-reference control? Test a fixed sufficient-condition screen before
tuning or native implementation. If that fails or is uneconomic, retain the
certificate as an audit artifact rather than relabel it a fast solver method.
No new full-size native run, resource purchase, gate change or publication
guarantee is justified by this result. Scope: share with these caveats.

## Reproduction records

The original fixed protocol and the explicitly post-result decision-audit
addendum distinguish prospective experiments from added verification. All
inputs and saved trajectories are hash-pinned to predecessor namespaces.
`build-v1/result.json`, `audit-v1/result.json`, `states-v1/result.json` and
`decision-audit-v1/result.json` contain exact fractions, digests, observed
environment, classification and scope. The four capture directories establish
terminal bounds. Reruns must use fresh output directories and retain failures.
