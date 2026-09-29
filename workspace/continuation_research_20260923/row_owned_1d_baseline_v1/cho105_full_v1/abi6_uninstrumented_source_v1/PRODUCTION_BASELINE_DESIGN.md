# Minimal production-baseline cleanup: design only

No candidate, source preview, compiler, simulator or scientific run is created by this note. The parent is the frozen uninstrumented ABI6 candidate `ba325c014398fae2f67e1a1b45cb9c0a8274136730d66dbfdff1059b7b3037b8`, kernel `175545bcef8d613e413a4bbef711cbb730c4dbfdb43ab7e8104ccb64e974b4bf`.

## Recommended isolated changes

**1. Check immutable CSR on the first H only.** Keep the current epoch/mode/lifecycle and three input-word checks in `validate_input_matrix` (kernel lines96–101). Immediately before the existing CSR block, add a return when `operator_lifecycle[0] != 1`. Leave the complete CSR block, including all four `error()` sites, unchanged. No new array, flag, function, collective or counter is required.

`start_operator` increments and validates the monotonic epoch before calling this validator (lines544–562). A cold valid first call has epoch1, whether it is Hp or a zero-RHS Hq. Invalid or stale epochs set the existing error before the return, and PRECHECK/READY prevents the gather/arithmetic from proceeding cleanly. The first matrix check stays inside the original whole-solver timing interval and outside READY-to-DONE. A solve that terminates before its first H incurs no new CSR cost. Error-path tests must confirm this reasoning; it is not an execution proof.

There is already a reviewed source-only alternative at `../../csr_startup_validation_source_v1`: it moves the CSR block to a new function after `pilot_clock_at(0)`, before phase100, and routes failures through `pilot_error()`. That preview targets the former3000-row ABI5 source. The epoch1 guard above is a smaller adaptation to the current cold resident ABI6 and retains the existing first-H error path. Do not create another general hoisting framework or claim that the old preview qualified this new variant.

**2. Replace the scalar positive-zero fill with the existing synchronous DSD fill.** Add one N-word contiguous descriptor, then replace the scalar loop at line508 by `@load_to_dsr(dst, descriptor)` and synchronous `@fmovs(dst, @as(f32,0))`. Retain owned-word insertion/canonicalization, every check, gather callback, arithmetic and timestamp. The existing DSR2 is phase-exclusive here; READY has completed on DSR1, and subsequent gather sends reload DSR2 before use.

This is already implemented and natively qualified for the3000-row standalone diagnostic in `../../vector_fill_source_v1` and `../../vector-fill-profile-final-audit-v2`, receipt `606797125da13233047bd8bac25f156ee0db6786811bd460784dff47bc99c1f6`. The source follows the retained official SDK2.10 [WSE3 stencil reset](https://github.com/Cerebras/sdk-examples/blob/4866cf330333446cb5e529e10f36be4600d1df29/benchmarks/benchmark-libs/stencil_3d_7pts/wse3/pe.csl), lines312–318, local SHA `70254202cc17742aa1e2a798dc09a5b31022de6367d2e7d880e59da1a5ea0879`. This does not establish CHO105 compiled fit or solve behavior.

**3. Separately consider omitting the full replica regularity scan.** Remove only the N-word `regular(global_q[j])` loop in `finish_gather` (line170). Preserve the three owned-word bit echoes, canonical signed-zero handling, gather completion/stage counts, exact-copy schedule and all checked multiply/add results. No collective is removed.

The normal-input argument is specific: every owner's three source words are screened on every H; PRECHECK MAX and READY SUM distribute the error/census before exchange; the qualified source schedule copies those words without arithmetic; zero initialization and signed-zero canonicalization produce normal/zero words. Under that contract, a repeated regularity test of the replicas cannot reject a new arithmetic value. The old scan does not establish routing completeness: a missing write that leaves positive zero passes it too. Source/route correctness and actual output qualification remain separate obligations.

## Fault-detection policy must be explicit

Changes1 and3 retain numerical endpoint gates but weaken checks against mid-solve memory or copy faults. First-H CSR validation no longer catches a corrupted coefficient/column before every later product. Initial/final full-CSR reads catch persistent mutation, not a transient mutation restored before readback. Removing the replica scan can miss corruption of an unused replica slot; checked arithmetic still rejects invalid values actually consumed, and three owner echoes remain, but these are not an equivalent replacement for every-slot screening.

A legitimate production policy can assume authenticated immutable matrix storage, no host/device matrix mutation, retired exact-copy tasks, and no spontaneous hardware memory fault. It must say so. This is not equivalent fault coverage, and neither unchanged endpoint accuracy gates nor complete final readback proves no transient fault occurred. Keep the diagnostic baseline available.

## Guards that remain

Keep all three per-H collectives: PRECHECK MAX, READY SUM and DONE SUM. Keep the zero-valued phase30/31 pilot SUMs: they also carry owner census and sticky arithmetic errors. Keep all source status/epoch checks, the replicated input's three owner echoes, arithmetic regularity checks, cap/error/zero-RHS handling and full initial/final CSR readbacks. Preserve the original pilot and final-H clock boundaries exactly.

## Minimal falsifiers

Before compiling, prove the inverse of the selected exact edits restores the frozen kernel and every other source stays identical. Test first-H invalid CSR row pointers, bounds/order and coefficient NaN/subnormal rejection; first-call Hp and zero-RHS Hq; stale/skipped epochs and invalid inputs on later H; no gather or arithmetic after any globally propagated error; no extra SUM or success-counter change. An explicit after-first-H CSR mutation test must be labelled outside the production immutability assumption, not incorrectly required to have identical detection.

For DSD fill, test N105, stale poison/NaN/signed zeros, all35 owner spans, and two consecutive epochs. For scan removal, show all105 slots are covered by the unchanged exact-copy transfer model and invalid owned inputs cannot bypass PRECHECK/READY. Introduce an unused-slot fault as a negative coverage example: the production variant intentionally need not detect it.

A later actual cold solve must pass the unchanged independent residual/charge/neutrality gates and complete CSR persistence checks. Compare its full q, fresh residual, captured scalars and work counters against the newly accepted uninstrumented baseline, not historical fixed iterations. Unexpected bit differences or changed work counts stop a claim that the change preserved the numerical trajectory, even if both endpoints pass. No output words or reference charges enter device inputs.

## Work and timing headroom

For H completed calls, first-H validation removes `(H-1)*4239` active-entry loop visits and `(H-1)*105` row checks across35 PEs. Replica-scan omission removes `H*35*105` regularity checks. Vector fill replaces H scalar loops of105 stores per PE; it does not remove the stores or copy traffic.

As an illustration only, the preserved instrumented ABI6 run had H53:220,428 repeated active-entry visits,5,460 row checks and194,775 replica regularity checks are candidates for removal. Its observed3,267,531 whole-solve cycles are not an uninstrumented comparison baseline.

The3000-row profile measured median CSR/input validation93,456 cycles, replica validation93,151, and row arithmetic117,436; vector fill reduced the fill/insertion phase from90,144 to863 in that standalone diagnostic. These measurements do not price N105 phases, and sums of cross-PE phase maxima must not be presented as a critical-path saving. CHO cycle headroom is currently unmeasured. The correct outcome is the matched accepted cold-solve interval, with setup paid, and a separate final-H interval; CSR hoisting cannot be credited to READY-to-DONE because its work lies outside that interval.

## Attribution and research value

Prefer a correctness-equivalent DSD-fill variant and a separately named production-validation-policy variant. If time permits only one combined cleanup, report the combined full-solve difference and the fault model; do not attribute separate cycle savings to each edit. Do not combine this cleanup with RHS centering, recurrence changes or new stop tolerances.

These are conventional implementation optimizations and validation-policy choices. A substantial improvement would strengthen the competence of the baseline and make later algorithm comparisons fairer. It would not by itself establish a novel solver or publishable research contribution. If the cleanup changes the ranking against the paired auxiliary method, the earlier ranking was implementation-dependent; retain that counterfactual explicitly.
