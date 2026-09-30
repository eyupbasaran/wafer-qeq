# Residual acceptance does not imply charge accuracy

The fixed diagnostic found FP32 vectors for both preserved QEq problems that
pass even the stricter online residual threshold and the neutrality threshold,
but fail the componentwise charge-error threshold. A separate floating-point
audit and an integer/rational arithmetic check confirmed the classifications.
This establishes a reproducible limitation of a residual-and-neutrality-only
acceptance rule on these represented problems. Our historical three-part
acceptance rule already checks charge error separately, so no accepted run is
invalidated.

## Most relevant constructed counterexamples

These are the two one-shot FP32 roundings at the preregistered target eta of
4.5e-7. They are adversarial algebraic vectors, not solver iterates.

| Represented problem | Recomputed relative residual | Maximum charge error | Error divided by 1e-6 gate | Scaled neutrality |
| --- | ---: | ---: | ---: | ---: |
| CHO105 | 4.56733745e-7 | 2.90936757e-6 | 2.90937 | 6.52374308e-10 |
| Water3000 | 4.79477230e-7 | 9.93276305e-6 | 9.93276 | 1.01460820e-10 |

Both residuals are below 5e-7 and both neutrality values are below 2^-24.
The broader 1e-6 residual gate also passes. All eight fixed constructed
vectors pass the offline residual/neutrality gates and fail the charge gate;
the four at the lower target additionally pass the online residual gate.
All seven actual native endpoints still pass the original joint gate.

The table uses the independent floating-point recomputation for readability.
The exact check classifies all fifteen vectors with rational squared residual
ratios, charge differences and neutrality ratios, without floating-point
matrix multiplication. Classification also agrees for exact-decimal versus
binary64 threshold constants. Exact fractions are in
[exact-v1/result.json](exact-v1/result.json).

## What explains the counterexamples

The constrained inverse maps residual direction to charge error. Its maximum
row Euclidean norm is approximately 0.52057086 for CHO105 and 0.17926366 for
Water3000. After multiplying by the frozen norm(P chi) normalization, a
residual of a given relative magnitude can amplify to different maximum
charge errors in these two systems. The constructed vectors deliberately
align with the row of maximum sensitivity; no row or amplitude was retuned
after seeing the result.

For exactly neutral vectors, the diagnostic sufficient relative-residual
levels for a 1e-6 charge bound are about 1.55377e-7 for CHO105 and 4.52441e-8
for Water3000. These are not recommended new stopping thresholds. The inverse
norms are floating-point estimates, not certified bounds, and worst-direction
bounds are conservative for real iterates. Indeed the estimated charge bound
exceeds 1e-6 for every actual accepted endpoint: it is 4.25 to 7.14 times the
observed error on CHO and 20.51 times on Water3000. Blindly tightening the
residual threshold would discard useful information about residual direction.

## Verification and cost

The discovery script uses the already frozen endpoint reader for pinned
loading and metric computation. The separate audit imports neither that
reader nor the discovery script. It decodes raw terminal charges directly,
uses its own math.fsum-based products, and recomputes the constrained inverse
with a general LU solve instead of the discovery script's symmetric solve.
Five small analytic checks and three rational-arithmetic checks passed.
All three local children terminated successfully inside their 180-second caps.

The discovery child took 33.9652 seconds wall time; the independent audit took
7.61781 seconds; the exact-arithmetic child took 1.90455 seconds. These are
local diagnostic costs, not simulator performance measurements. The dense
3001 by 3001 inverse alone occupies 72,048,008 bytes; its first construction
took 21.6298 seconds, while the alternate LU check took 1.48152 seconds.
These are single observations under different numerical routines, not a
controlled benchmark or production-method comparison. Dense construction is
fully charged and no cheap native certificate is claimed.

## Research decision and limitations

Share with caveats as a verification finding. It supplies an executable
counterexample to residual-only charge acceptance and strengthens the reason
to report charge error independently. It does not yet supply a publishable
new solver or hardware speedup.

- All matrices and cases were already exposed development data; no holdout
  chemistry or failure probability is estimated.
- The reference-relative gate uses the saved FP64 KKT reference. The exact
  gate check does not prove that reference equals the exact physical solution.
- No new native solve, recurrence replay, force evaluation, molecular-dynamics
  trajectory, runtime matrix readback, or compensation-policy test occurred.
- The native accepted results, common-root timing limits, missing matched
  full-size baseline, and prior FSAI host-benefit failures remain unchanged.
- The residual-to-error relation is standard linear algebra. QEq tolerance
  sensitivity already appears in [Kocer et al. 2025, sections II.2 and III.2](https://arxiv.org/html/2502.07907v1).
  The cited work uses a different operator and units; it does not establish
  these counterexamples or validate our thresholds. Novelty is unresolved.

The actionable follow-up is to determine whether a *direction-sensitive*,
reference-free check can certify the successful ordinary endpoints without
the overly conservative global norm test, and whether its fully charged cost
can beat simply using the existing accurate control. This is a hypothesis,
not an admitted native campaign or a promise of publication. Any further
local test needs a frozen protocol; no numerical or timing gate may weaken.

## Reproduction

Run from the repository `workspace` directory with Python, NumPy and SciPy.
Choose fresh output directories because existing evidence is never overwritten:

```powershell
python -B residual_charge_diagnostic_20260930_v1/diagnose.py --bundle endpoint_reader_20260930_v1/bundle-v3 --output fresh-diagnostic
python -B residual_charge_diagnostic_20260930_v1/audit.py --bundle endpoint_reader_20260930_v1/bundle-v3 --diagnostic fresh-diagnostic --output fresh-audit
python -B residual_charge_diagnostic_20260930_v1/exact_gates.py --bundle endpoint_reader_20260930_v1/bundle-v3 --diagnostic fresh-diagnostic --output fresh-exact
```

For bounded single-thread reproduction, use the preserved `local_once.py`
wrapper as recorded in the three capture directories. The full first-stage
[protocol](PROTOCOL.md) precedes computation; the
[exact-check addendum](EXACT_GATE_PROTOCOL.md) explicitly records that it was
selected after discovery. Source evidence is identified by the unchanged
compact-bundle manifest SHA256
`31fb21bea5489b609adc752c12565c4140e9937823e11fe35a36a7b1217a922a`.
