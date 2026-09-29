# Prospective arithmetic-domain feasibility, local only

Freeze a sufficient domain for the existing separate-FP32 Neumaier operation
sequence: x is zero or 2^EX <= abs(x) <= 2^32. Read exact frozen H32 coefficient
bits and row lengths. Let EH be the smallest unbiased exponent of its nonzero
coefficients and choose EX=max(-126,-80-EH), rejecting an empty domain EX>32.
Then every exact product is on the lattice 2^(EH+EX-46), at least 2^-126.
Under finite correctly rounded separate operations, rounding preserves that
lattice, and sums/differences cannot create nonzero subnormal values.

Avoid circular use of a relative-error theorem: first establish the lattice and
an exact-argument bound, then require a conservative rounded-result bound <=
FLT_MAX. Use u=2^-24 and round each positive bound upward onto the fixed dyadic
grid 2^-126. This is a proof-bound rounding rule, not simulated FP32 arithmetic.
Bound the multiply, updated sum, each branch's subtraction/addition, accumulated
correction, and final sum. A recurrence for the longest actual row with the
largest actual coefficient conservatively covers every row and any ordering.

Bind original CSR, geometric initialization, source manifest/kernel, and input
fixture by exact SHA-256. Verify every source initializer object against the
initialization archive and every active coefficient against original coordinates.
Check q55/q48 input words against the domain only; do not compute Hx, replay a
solver, read numerical outcomes, or infer that future PCG inputs remain inside.

One bounded local certificate run <=120s and one bounded unit-test run <=120s.
No candidate changes, compilation, runtime, network, or unchecked launch.
Compiler contraction/reassociation and dynamic-memory faults remain explicit
blockers/assumptions. This is a sufficient arithmetic-model certificate, not
native admission, convergence, performance or novelty evidence.
