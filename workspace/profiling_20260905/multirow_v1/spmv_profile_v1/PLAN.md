# R3 raw SpMV timing pilot

Question: can the local two-RHS SpMV region be measured with low enough overhead to distinguish it from the rest of the validated R3 solve?

The previous cumulative profiler preserved science but added 19.13% on R3. This separate pilot records only the original synchronous fused_spmv function's entry and exit timestamps. It starts from the same exact frozen uninstrumented control source, not from the cumulative profiler.

## Fixed experiment

Compile two fresh R3 images: three rows per PE, 35 PEs on 7 by 5, ENABLE_PROFILE=0/1. Retain all original computation, collective calls, input checks, audit traces, solver settings and chemistry criteria. Inspect the allocated low-address sections of all 35 PE ELFs per image for fit and overlap before scientific runtime.

Run exactly four fresh simulator captures in order: `0-r3-off, 1-r3-on, 2-r3-on, 3-r3-off`. The first OFF must pass before ON. Each arm reuses the same qualified image, allowing only the three known same-geometry SDK support ELFs on first load. There is no retry, cleanup, mapping sweep, numerical-policy change or physical endpoint. Stop on a command or correctness failure. Preserve every produced artifact.

Inputs and settings remain CHO105 frame zero, identity ordering, full-vector gather, two RHSs, FP32/Jacobi, total charge zero, rtol=5e-6, atol=1e-7, maximum 128 updates and replacement interval eight. Bind the qualified solve_v1 R3 parent repeats, both 988,488 cycles. Every new capture must match all 22 non-timing fields of its same-geometry parent and independently pass the unchanged host-reference and chemistry gates.

## Timestamp contract

Export 55 records of six uint16 words (raw 48-bit start/end) and four uint32 metadata words `[version,enabled,completed_records,overflow]`: 676 bytes per PE. Additional small internal timestamp scratch is allowed. Perform no device-side duration sums or sequence fingerprints. Profiling reset precedes the original whole-solve start; activation is limited to full solve, excluding probe and one-update diagnostics. Measurement is inactive after the original whole-solve end. An overflow records a profiling error without changing scientific decisions.

OFF contains all-zero trace and metadata `[1,0,0,0]`. ON must contain metadata `[1,1,55,0]` on all 35 physical PEs. The 55 calls are initial SpMV, 46 P-direction SpMVs with seven residual-refresh SpMVs after updates 8,16,24,32,40,45,46, and final SpMV. Validate positive, ordered, nonoverlapping intervals inside each PE's original whole interval and the preserved P-gather boundaries. Use independent host integer U48 arithmetic and retain PE-to-PE skew.

Report per-PE interval totals and distributions, PE-local fractions and a descriptive latest-finishing-PE value. Do not add maxima across PEs or events into a whole-solve breakdown. The local SpMV region includes boundary/timestamp overhead. The remainder includes all other computation, collectives, checks, preparation and waiting; it is not communication alone.

## Predeclared interpretation gates

- Absolute OFF/original whole-cycle shift at most 1%.
- Absolute ON/OFF whole-cycle shift at most 5%.
- Exact repeated science, normalized original timing and normalized SpMV traces within each arm.

The first two are pragmatic interpretation limits, separate from scientific correctness. Exceeding one produces a diagnostic-limited report; no adjusted threshold, constant-overhead subtraction or automatic replacement experiment follows. Passing them qualifies this bounded R3 measurement only. It does not establish R1 attribution, a speedup, larger-system behavior or publication novelty.
