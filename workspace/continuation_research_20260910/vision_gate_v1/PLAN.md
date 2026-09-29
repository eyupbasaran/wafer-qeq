# Accuracy-aware mapping: mechanism and standard-control gate

10 September 2026. User requested continued experiments with a broader research
vision. The scientific target is total work/cost to an independently accepted
solution, accounting for layout, numerical accuracy and communication. Generic
mixed precision, compensation and residual replacement are established methods;
no novelty or device performance is assumed here.

Before investing in another specialized kernel, test how much of the present
effect a standard compensated FP32 checkpoint can explain. This is a new local
diagnostic, separate from completed policy operations. It does not retune or
rerun them, alter the six-snapshot protocol, or claim a new unseen test set.

## Fixed diagnostic population

Use ALL54 saved projected checkpoint charges from the accepted R1_1000 traces:
40 CSR,7 full-row pairwise,7 blocked. Preserve duplicates across trajectories.
Bind each source result/vector and passing independent audit, the represented
H32 solver-only bundle, and its newly qualified reference/audit. Compare methods
at identical charges, so checkpoint evaluation is separated from changed solver
trajectories. No iterative solve, source run, new reference or timing claim.

Evaluate the unchanged CSR, full-row pairwise and40x75blocked Hq associations,
standard Kahan accumulation of FP32 products, and Kahan accumulation seeded with
chi to form the gradient directly. Also evaluate FP64 Hq rounded once to FP32
before the original gradient addition; this is a higher-precision Hq control,
not an FP32-only implementable control. Truth uses stored H32/chi interpreted in
FP64 and the already qualified KKT charge reference.

For every state/method save raw gradient, FP32 two-pass projected fresh residual,
online residual/neutrality decision, and error relative to the FP64 evaluation.
Check the matching original method's Hq/fresh residual/online metrics bit-exactly
against its saved trace. Retain failures and every tested state; no selection of
favorable checkpoints. Report online-decision disagreements and independent
charge-error/true-residual/neutrality criteria separately. A residual estimate
is not a max-charge-error certificate without a verified inverse/spectral bound.

Report conventional worst-case Hq/gradient roundoff proxies using gamma_k times
the sum of absolute products, with operation-depth bounds for each association.
These host-computed FP64 proxies are diagnostic, not outward-rounded certificates
or production selection machinery. Check the range of exact input products;
this does not validate every intermediate arithmetic value's normality. Measure error
concentration (top1/5/10/25 percent rows) to judge whether selective row correction
has plausible scope; this is an oracle diagnostic, never a deployable selector.

## Process and interpretation

Root reviews code and independent analytical tests before one actual diagnostic
under the existing local_once.py120second whole-child CPU/wall watchdog. Use
single-thread libraries and exclusive output directories; preserve all failures.
Each small test/review component has a10second computational allowance. No
automatic retry, installation, remote operation, compiler, simulator, hardware,
cleanup, old report/presentation edit or new trajectory is included.

If ordinary compensation explains the accuracy improvement, promote it to a
required stable control in a separate future changed-trajectory plan. It does
not become our novel algorithm. If worst-case proxies are too pessimistic or
error is spread across most rows, weaken or reject selective certified stopping
as the next implementation target. Native SRAM/communication feasibility and
full accepted-solve cycles remain necessary before a research performance claim.
