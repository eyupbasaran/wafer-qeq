# Native reduction-packing primitive: prospective gate

11 September 2026. The user asked to continue experiments after approving removal
of exactly two archived remote trace copies. That cleanup returned successfully:
6,232,498,176 bytes free. No other cleanup or storage change is in scope.

## Question and limits

In the existing 8-by-8 SDK-derived communication/resource context, does one
three-lane SUM preserve the per-lane FP32 association and reduce a matched
instrumented interval compared with three sequential scalar SUM calls?

This is a standard collective-packing microbenchmark. It is not an algorithmic
novelty, a complete checkpoint, or a QEq speedup result. Both eventual solver
controls need competent packing. Previously reported logical-sum counts are
not native collective invocation counts. No physical hardware is available or
authorized. No full solver, SpMV, new MD trajectory, reference solve, or global
projection is executed in this gate.

The source retains the existing native layout/capacity parameters and reserved
module resources. Unreachable code can be eliminated by the compiler; identical
allocation to an earlier binary is not assumed. Inspect all stored ELF images
again and report exact resulting static-image extents, with dynamic-stack and
loader-coverage limits preserved.

## Frozen input selection and order

All 64 PEs receive three resident FP32 contributions. Three cases are fixed
before compilation or timing:

1. `checkpoint_like`: each PE owns three consecutive entries of the previously
   frozen 192-entry charge slice; its three contributions are a local synthetic
   residual-square sum, charge sum, and absolute-charge sum. Residual-like entry
   i is `((i % 17) - 8) * 2^-12`. Each three-entry local sum uses explicit
   sequential FP32 operations starting at +0. This residual is synthetic; the
   charge slice does not define a 192-atom chemical system or accurate checkpoint.
2. `association_probe`: deterministic, finite, normal-or-zero contributions with
   large/small positive values and charge cancellation. It detects association
   changes that exact-integer-only fixtures could miss.
3. `zero`: all +0 contributions, checking reset after nonzero input.

Preserved source charge bits are column `q` of
`continuation_research_20260910/native192_compensated_v1/host/evidence-v1/arrays.npz`,
SHA-256 `9a1ba08d3076c099774994467beb814ed9c7b08c318a9ebd5845805d6ee01d18`.
Its manifest SHA-256 is
`09aecea930efa714498ee051c46143e768b63abf1e92cbde154081f559fc3f47`.
The builder freezes the selected bits, exact contribution arrays, source pins,
and independently reviewable expected reduction words before any device run.

Exactly ten entrypoint calls in one binary and one simulator session:
wrapper(A), scalar(A), packed(A), scalar(B), packed(B), scalar(zero),
packed(zero), scalar(A), packed(A), wrapper(A), where A/B are the first two cases.
No timing-dependent choice, warmup exclusion, changed sequence, or retry.

## Numerical and protocol contract

The authenticated reduction source starts each row accumulator at x=7 and adds
x=0..6 in sequence. The column accumulator starts at y=7 and adds y=0..6 in
sequence. Each addition rounds to FP32; broadcast copies the result. Every
lane of the vector call has the same source order as its scalar call. Independent
saved-output replay must establish exact words on every PE for every work call.
An exact-arithmetic sum or `numpy.sum` is not a substitute for that order.

Require exact input/config echoes, epoch progression, per-lane completion once,
expected scalar/packed invocation counts, poison replacement, sticky error=0,
zero-case reset and bitwise repeatability. Preserve all attempted raw records,
including partial readbacks and failures. Protocol PASS precedes independent
arithmetic audit and does not alone qualify a numerical result.

## Timing and resources

Use the same root PE (7,7) for READY-release and DONE-gather timestamps. The
interval includes common preparation, module initialization, diagnostics,
collective hook overhead and completion. PRECHECK and host movement are outside.
Wrapper-only intervals are separately reported, never subtracted to manufacture
pure-kernel time. Two repeats are descriptive, not a statistical uncertainty
estimate. No cross-binary speedup claim or extrapolation to 3000 atoms.

Freeze the package, exact driver/kernel/runner/launcher/fixture identities and
current UTC deadline only after local implementation, tests and independent
reviews pass. Use one fresh namespace
`/home/ubuntu/qeq-reduction-packing-20260911-v1`, one execution SSH connection
with ConnectionAttempts=1, one compile <=180 s, one conditional simulator
session <=240 s, whole runner <=540 s and bounded evidence/transport <=720 s.
All process termination/reap paths must be bounded. No automatic retry.

Fresh remote identity, package, helper/image SHA-256, >=2 GiB available RAM and
>=1 GiB free disk must pass before compilation. Suppress full simulator traces;
monitor 16 MiB trace and 1 MiB simulator-log thresholds as sampled safeguards,
not hard quotas. Stop only this operation's owned processes on a bound failure.
Preserve failed attempts and all existing files. No installation, remote cleanup,
shutdown, scope expansion, Run003/G16 activation, or physical WSE execution.
