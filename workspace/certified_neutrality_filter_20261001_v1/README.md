# Certified neutrality filter qualification

This prototype evaluates the exact neutrality predicate on finite FP32 charge
vectors without changing their values. An outward FP64 interval tree either
certifies the answer or requests exact integer fallback. The old QEq solver and
its acceptance gate remain unchanged. No H product or VM science is launched.

PROTOCOL.md fixes the domain, numerical operations, tests and limits.
CORRECTNESS.md gives the conditional arithmetic argument. This is an application
of established filtered-predicate and exact-accumulation methods, not a claim
of general numerical-method novelty or a completed publishable QEq contribution.
