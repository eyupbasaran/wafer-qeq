# Next native engineering gate: draft implementation contract

Read-only design review, 10 September 2026. No source modification, compilation,
SSH or simulator operation has been performed under this draft. The experiment
must be packaged and tested separately before launch; these are preparation
details for Stage 1 of RESEARCH_DIRECTION.md.

## Smallest discriminating implementation

Use the preserved native192 row-owned SDK 2D source, 8x8 PEs, 192 rows and 7,180
matrix entries. Keep ownership, routes, queues, microthreads, row-scratch
transfers, common AllReduce and transpose protocol. The candidate modifications
belong in a new source namespace, never in the qualified original.

Use standard Neumaier sum-and-correction accumulation, covering north/south
local products, the directional merge and final owner accumulation. Merge local
values in the explicit order [sumN, correctionN, sumS, correctionS], finalize to
one FP32 partial, and retain the existing one-word payload. This deliberately
exposes the remaining partial-rounding loss; it is not a distributed exact sum
or the complete-row Kahan path evaluated in today's host diagnostic.

Ordinary and compensated modes should execute in one binary with explicit
rounded multiplication and declared additions. Otherwise compiler FMA behavior
could confound the comparison. All compensation and finalization arithmetic
requires independent scalar binary32 tests and qualified CSL primitive use.

Proposed mode ABI: run_config=[epoch,work,arithmetic]. Encode work+2*arithmetic
in the existing PRECHECK lane and compare locally; use existing READY error
aggregation. This is a source-derived design requiring tests, not a verified
protocol. Old work/transpose/body counters still use work alone.

Likely modified CSL files: inner hypersparse_spmv/pe.csl, kernel.csl and layout
exports. Compensation arrays alone add 4*(2*24+3)=204 bytes per PE here. Logs,
scalar state, descriptors, code and stack are additional. Every ELF and resource
binding must be checked; no memory-fit conclusion follows from this component.

## Qualification and fixed calls to prepare

1. Analytical scalar tests: signed cancellation, zero/empty streams, correction
   reset, local-direction choice, directional merge and ordinary-mode bypass.
2. Stage-specific output capture: directional sums/corrections before buffer
   reuse, merged partials and bounded owner arrival logs. At most eight column
   contributions per owned row allow 24 owner entries per PE; verify this bound
   against the exact matrix and protocol before allocating or using the log.
3. Independently reconstruct all matrix coordinates and replay the recorded
   arithmetic order. Source-derived cross-PE order is not enough. Verify final
   Hx and resets on changed inputs, including empty coaches.
4. Prospectively freeze ten calls: wrapper-only; ordinary/compensated A;
   ordinary/compensated B; ordinary/compensated a charge-derived test vector;
   repeat that pair; wrapper-only. Freeze inputs and tolerances before launch.
   A 192-element charge prefix is an arithmetic vector, not a new chemical
   system or a complete QEq checkpoint.
5. Prepare one bounded compile and one conditional simulator session, with no
   retry inside that operation. Proceed only after source, test, package and
   resource preflight pass. Preserve all outputs and stop on any failure.

Measure root READY-to-DONE cycles, counters and numerical outputs. Diagnostic
logging is inside this interval and must be disclosed. If modes incur different
logging work, those timings cannot isolate production compensation overhead;
qualify a matched observer contract or later time a separately qualified
non-logging build. Earlier 34,564-cycle native results are a historical
code-version comparison, not an interchangeable denominator for this new gate.

This gate tests native arithmetic and instrumented kernel cost. Projection,
global norm, neutrality, decision and the resident recurrence remain subsequent
integration work. Do not infer full-solver cycles by multiplying host counts
without labeling and validating the model. Allow the gate to show that the
simple compensation method is insufficient or too costly.

## Consequence for the temporal candidate

The anchored formulation needs previous or delta coefficients and topology
correspondence. At an earlier maximum of 2,213 entries per PE, one extra FP32
coefficient array alone would cost 8,852 bytes per PE. This is a warning from
that allocation, not a measurement of the new full-water layout. Test real
consecutive-frame drift and costs before building that storage path. A small
delta coefficient does not automatically reduce network payload or edge count.
