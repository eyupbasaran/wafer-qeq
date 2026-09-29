# Existing dense resident solver: 28 September feasibility

Decision at 14:26 UTC: **NO-GO for a complete accepted 3,000-row solve within
the remaining window ending 21:00 UTC.** This is a scheduling decision from
retained measurements, not a claim that the source cannot converge.

No compiler, SDK, simulator, network operation or new scientific run was
performed by this review. No existing file was modified.

## What exists

- Source: `continuation_research_20260926/resident_integration_v1/candidate-v2/dense`.
  Manifest SHA-256 `885fe7371ac39b627291964b5394a04ba851fc425fe98e7e962b6c5e39b1e609`.
- Compiled tree: `continuation_research_20260926/resident_integration_v1/dense_compile_v1/retrieval-v1/retrieved/build`.
  Successful compile receipt `02960bda7f5b4b86fabb5898da66182d686a88443fe860bc96def394a616074b`.
  The actual acknowledgement says all jobs received and shutdown unarmed.
- Static proof: `continuation_research_20260926/resident_compile_static_audit_v1/result-v1/result.json`.
  SHA-256 `11e8fe754d99d9d643c7102e18a528019f226e9dcc01a626db76a43cb4cb8d86`.
  All 1,000 owner images, 4,000 initialized objects, 7,982,000 initialized bytes;
  maximum section/load endpoint 46,000 B, below reserved limit 48,128 B.
  This does not prove dynamic stack safety or runtime placement/liveness.
- Portable harness: `continuation_research_20260926/resident_integration_v1/portable-v1`.
  Driver SHA-256 `a9815d1d09a761d5224d9b60f1e805085d20b55cb757d43cf61f11de9e61c67a`.
- Independent endpoint auditor: `continuation_research_20260926/resident_integration_v1/endpoint_audit.py`.
  SHA-256 `4c4f9973723de37364b630cfbc4f2277c0ee2ee5d549ecae75bdc93d702c9e13`.
- Raw-transfer join: `continuation_research_20260926/resident_integration_v1/raw_audit.py`.
  SHA-256 `254f3eb2bb497b8d3ef2c907241f32e8e7af6471ee575e2f55d2b762d6234e76`.

## It really is a cold solve

The only uploaded method input is `pilot_input_bits`, containing original chi
and Jacobi B. The source explicitly initializes q and p to zero. No supplied
q48/q55 or reference endpoint is an input. It performs constrained Jacobi PCG,
two-pass projections, period-16 explicit-residual checks and all-Neumaier H
products, bounded at 200 updates and 400 products.

Online success requires projected residual at most 5e-7 and scaled neutrality
at most 2^-24. Independent endpoint acceptance additionally checks the actual
final q against original H/chi and the FP64 KKT reference: residual and maximum
charge error at most 1e-6, neutrality at most 2^-24. Reason 2 (iteration cap) and
reason 3 (error) are never accepted. The endpoint audit checks exact first-Hp
from captured actual p and final-Hq from captured actual q; it does not replay
every intermediate product. Runtime readback proves only fixed static prefixes.

## Why the window does not credibly fit

The closest retained native measurement uses the same natural dense operator:
`continuation_research_20260926/dense_natural_runtime_v1`.

Its successful runtime wall duration is 2,200.027926414 s. The first post-start
`final_input_bits` read waits 1,817.220716813 s. It includes the asynchronous
two-H compute, cold setup and that transfer; it is not a pure device latency.
Other startup/readback operations total about 383 s.

The independently audited clocks show:

| Interval | Cycles |
|---|---:|
| Common cold setup plus two H | 877,803 |
| Root local setup through first H entry | 89,050 |
| H1 entry through H2 entry | 394,442 |

For a **57-H planning scenario**, keeping measured simulated-cycle throughput
and removing repeated setup gives `(89050 + 57*394442) / 877803 * 1817.220716813`
= 46,728.9 s = **12.98 h**, before resident scalar reductions and terminal
readbacks. Simple scaling of the whole wait gives 14.39 h. Neither is a proven
runtime lower bound or a native convergence prediction. The 57-H case is only
a planning scenario, not evidence that this native solver will use 57 H.

The setup accounts for approximately 10% of the measured clock. Removing its
repetition cannot plausibly explain a reduction from roughly 13 h to under
6.5 h. No measured simulator speedup establishes such a reduction.

## Missing launch and release components

1. Fresh ABI27 compile admission joining the existing complete static proof,
   exact build inventory, cold-input provenance and actual compile ACK.
2. Source-specific runtime transport/supervisor adaptation with current window,
   namespace and full bounded duration. Existing two-H adapters must not be used
   unchanged to launch this dynamic solver.
3. Outer source/build/raw/session/receipt/actual-ACK release joining the existing
   endpoint auditor. Portable `PASS_RESIDENT_READBACK_ABI27_ONLY` is insufficient.
4. A credible complete-operation budget, including retrieval and independent
   validation, fitting the authorized window.

The eventual driver invocation, inside a correctly authenticated package, is:

```
cs_python -B driver.py --build build --fixture fixture --output output \
  --admission admission.json --admission-sha256 ACTUAL_ADMISSION_SHA --arm dense
```

This is a prospective invocation, not a ready launch command. The admission
does not yet exist. No shortened cap, supplied checkpoint, relaxed threshold or
partial-progress observation should be reported as a completed solve.

Recommendation: preserve this build for a sufficiently long future experiment.
Do not spend tonight on a likely window-limited full run merely because the
binary already exists. A short progress probe could test callback liveness,
but would only establish feasibility/failure evidence, not the desired result.
