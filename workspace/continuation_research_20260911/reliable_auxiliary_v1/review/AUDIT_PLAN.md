# Independent saved-output audit

This is a new audit of the fixed charge-controlled pure-auxiliary policy, not a
candidate implementation, solve, or reference generation. It does not import the
new kernel or driver. The pinned earlier independent source-dual auditor supplies
only provenance, reference-equation checks, elementary FP32 operations, the
independently arranged canonical Kahan product, and quality definitions.

The new audit checks the entire ordered event stream: private four-slot source
prediction; each initial/correction PCG call and every terminal beta/direction;
fresh canonical-Kahan auxiliary residuals; explicit zero/budget skips; FP32
auxiliary commits; and each common charge checkpoint. It enforces the first
inner target before the 400-update cap, the fixed relative-rho predicate, at most
eight rounds, and the first online charge return before terminal failure rules.
There is no beta carried between correction calls and no hidden projected Krylov
trajectory. Unknown arrays, missing/duplicate events, wrong shape/dtype, extra
files, stale endpoints, changed hashes, or incomplete successful ledgers fail.

Only online-accepted raw s/t endpoints enter this sequence's own histories. An
offline false acceptance makes that frame and all dependent frames ineligible
even when their local arithmetic replay passes. Correctly captured nonacceptance
is adverse scientific evidence, not a cheaper accepted result. Unsupported
partial arithmetic receives an explicit incomplete-proof disposition rather than
being promoted to success.

Online acceptance is the unchanged FP32 eta <= 5e-7 and xi <= 2^-24 checkpoint.
Saved endpoints are also checked independently against the existing represented
H32 reference: true projected eta <= 1e-6, max charge error <= 1e-6 e, and scaled
neutrality <= 2^-24. Absolute neutrality <= 1e-10 remains a separate diagnostic.
These residual thresholds do not alone certify maximum charge error; none is a
demonstrated chemistry, force, energy, or coupled-MD acceptance condition.

Candidate cost is reconstructed from events, including rejected checks, initial
CSR H products on non-skipped zero-start calls, all direction products, fresh
auxiliary Kahan products, Kahan charge products, projection/reconstruction,
preconditioning, reductions/scalars, zero fills and copies/history. Bootstrap,
evaluation and full totals remain separate; no failed window is a winning
denominator and no microkernel-cycle multiplication is a device-runtime result.

Audit-only H products are reported separately: one CSR product per saved initial
Hx or direction, one Kahan product per fresh residual or charge checkpoint, one
canonical FP64 product per checked charge, and four saved-reference-equation
products per frame. No factorization or additional reference solve occurs.
Bitwise host CSR/sum replay requires the recorded NumPy/SciPy versions.

Parent binds final source/plan/producer/outer identities, reviews this audit, and
owns the sole actual invocation. The audit requires a 180-second one-child outer
watchdog, at most 170 seconds inner CPU/active wall, sampled RSS/output bounds,
and a forced post-write resource check. Synthetic tests use only tiny constructed
arrays and must not load actual frame arrays or import candidate code.
