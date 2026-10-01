# Every update acceptance comparison

This prospective host comparison closes one specific methodological gap:
Jacobi PCG, fixed FSAI PCG and MINRES now get the same opportunity to test the
unchanged online gate after every update. It does not establish a publishable
new method, a best CPU implementation, or a native Cerebras speedup.

All 576 planned endpoints completed online. Independent original-equation and
charge-reference checks accept **568 and reject 8**. Water3000 accepts all 320.
CHO105 rejects MINRES on frames 1 and 5 in each of four repeats; the other 248
CHO endpoints pass. The failed results remain in the complete archive.

## Observed full sequence host times

These are medians of four setup-inclusive method totals, in seconds. Each
method owns its cubic charge history. Fixed FSAI includes first-frame factor
construction and uses the same factor through the sequence. Direct Cholesky
includes a fresh factorization and two right-hand-side solves when its initial
check fails. Every actual online residual check is paid.

| Method | Water3000 20 frames | CHO105 16 frames | Independent acceptance |
| --- | ---: | ---: | --- |
| Jacobi PCG | 20.125550 | 0.285839 | All pass |
| Fixed FSAI PCG | 8.309618 | 0.190364 | All pass |
| MINRES KKT | 19.124628 | 0.156543 | Water passes; CHO fails on two frames per repeat |
| Direct Cholesky | 16.124710 | 0.059409 | All pass |

Water FSAI saves 58.71% against Jacobi, 56.55% against the revised MINRES and
48.47% against direct Cholesky in this specific instrumented implementation.
All three comparisons pass the preregistered four-repeat timing-consistency
gate. The large difference from prior campaigns must not be interpreted as an
improved production solver: checking every update is a deliberately expensive
diagnostic policy, and the old timings are not a paired counterfactual.

On CHO, direct Cholesky is the fastest independently accepted arm, saving
68.79% relative to FSAI. FSAI saves 33.40% versus Jacobi. MINRES timings are
retained but are **ineligible for accepted-solution performance comparisons**.
A timing-consistency boolean in the raw audit is not numerical acceptance;
the separate eligibility field governs those comparisons.

## A real residual versus charge error failure

For MINRES, all four repetitions reproduce each failure:

| CHO frame | Independent residual | Maximum charge error | Scaled neutrality |
| --- | ---: | ---: | ---: |
| 1 | 4.459521176e-7 | 1.225593812e-6 | 3.260887009e-9 |
| 5 | 4.373900667e-7 | 1.055490830e-6 | 1.950597636e-9 |

Both pass the residual and neutrality tests but exceed the unchanged 1e-6
charge-error limit. This is an actual solver-output example, not a constructed
residual vector. It corroborates the existing distinction between residual
and charge accuracy; that distinction and its conditioning explanation are
classical, not a new theorem. The two frames are not independent chemical
holdouts, and repeated identical failures are not eight independent cases.

The revised MINRES differs from the older control in both stopping opportunities
and initial KKT multiplier. Thus this study cannot causally assign the change
to either one alone. Its multiplier is minus the FP64 mean of the already-paid
initial FP32 gradient, using the actually projected initial charge. No reference
or future charge is used by any candidate. The failed CHO MINRES trajectory is
not an independently accepted sequence, including its later history-dependent
outputs, even where individual later endpoints pass.

## Measurement and audit limits

- All online thresholds, original H32 inputs, represented equations, final
  independent thresholds, degree32 factor and actual H/update caps stay fixed.
  PCG failed extra probes are non-mutating; the original periodic/recursive
  residual-replacement schedule remains. MINRES retains its standard recurrence.
- The PCG adapter parses and constructs its Python function inside each solve.
  That overhead is paid, not removed after the fact. It is especially relevant
  for CHO and must be hoisted and remeasured prospectively before a stronger
  CPU-performance claim. No guessed overhead subtraction is made here.
- The trace volume and precision differ among methods. Setup, loading, predictor,
  solver and history costs are included in the method sum; evidence serialization
  and orchestration are separately recorded. These are instrumented host times,
  not uninstrumented production throughput or device cycles.
- The auditor verifies all 576 endpoints, 8,656 saved checkpoint scalar/projection
  calculations, all own-history links and all disjoint timing ledgers. It does
  not replay every checkpoint H product or the full MINRES recurrence. It is a
  separate implementation by the same author, not external replication.
- No tuning sweep, fallback solve, selective omission, VM restart, new resource
  purchase or remote science occurred. The pinned VM was already running and
  remains unarmed for shutdown during the authorized window.

## Decision

Preserve the water result as a positive, case-specific host feasibility signal
and CHO direct-solve result as a strong counterexample to a universal FSAI win.
Do not promote CHO MINRES as an accurate fast control. The next useful work is
a prospectively cleaner measurement with adapter construction outside per-frame
solve, followed by a separately qualified charge-aware stopping control and
unseen-data assessment. This study does not authorize weakening the charge gate
or treating a posthoc threshold change as validation.

Native linked-memory failures, the missing matched full-size native comparison,
unseen chemistry and the absence of a distinctive validated new mechanism remain
publication gaps. The renewed window ends on 1 October 2026 at 09:00 UTC,
12:00 Istanbul; no extension is inferred.

Primary records: [water audit](audit-water-v1/result.json),
[complete CHO audit including failures](audit-cho-v2/result.json),
[prospective protocol](PROTOCOL.json), [source freeze](FREEZE.json), and
[evidence access](README.md). Standard MINRES callback and Cholesky APIs are
described in the [SciPy documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.linalg.minres.html)
and [Cholesky solve documentation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.linalg.cho_solve.html);
the installed SciPy 1.17.1 implementation is source-hash pinned in the freeze.
