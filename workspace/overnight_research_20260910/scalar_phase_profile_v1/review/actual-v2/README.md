# Independent actual phase-profile audit

The completed single simulator operation passes the independent audit. All 282 returned files (6,685,133 uncompressed bytes), package/source identities, 162 raw records / 171,008 words, 192 host operations and 392 host-stage receipts reconcile. Every old nonclock field is bitwise identical to the corresponding preserved scalar-control capture. All 768 numerical outputs also pass the independently reconstructed exact-dyadic source bound and split-FP32 reference.

The first local audit failed only because its exact file inventory omitted the final driver's source-declared `runtime-environment.json`. That original script and failed result remain in `../actual-v1`. The parent approved this fresh local-only correction. Eight synthetic controls passed, including missing/altered environment fields. The corrected auditor ran once; no compiler, simulator, solver, SDK driver or SSH was invoked by either audit.

- Corrected auditor SHA256: `19803fca7efeac425ce9a1ef5ad194f3d4a81dae6dd7698949a19d09e05ca271`
- Successful result SHA256: `9cf4434cf0329f354a9200b8666abbf8ba4e74b23d1435001f4ef61176a08a2a`
- Operation package SHA256: `80ae7573e8ac633b2e61ea1f70dde0136add0dbc87bd0661663fcfb7db2740da`

## Root-clock totals

| Ordinal call | Control cycles | Profile cycles | Difference |
|---|---:|---:|---:|
| Reset-only 1 | 7,621 | 7,665 | +44 (0.577%) |
| s, first numerical call | 164,859 | 166,016 | +1,157 (0.702%) |
| t | 161,770 | 162,926 | +1,156 (0.715%) |
| s, repeated | 161,770 | 162,926 | +1,156 (0.715%) |
| t, repeated | 161,770 | 162,926 | +1,156 (0.715%) |
| Reset-only 6 | 7,621 | 7,665 | +44 (0.577%) |

These are ordinal within-arm control comparisons. The measured difference includes instrumentation and any resulting schedule effects. The first-call difference is preserved, not discarded or explained speculatively. No-op subtraction is not exact pure-kernel time.

## Observed stage windows

The root endpoints have the exact required masks, u16 staging, ordering and READY/DONE equality. Adjacent differences telescope exactly to each total. Every PE's local arithmetic interval precedes its remote interval; the root arithmetic intervals are enclosed by the specified root phase boundaries.

For each of the last three numerical calls, the ordered root windows are:

`5863, 28679, 33000, 13721, 17205, 10097, 9451, 6821, 5616, 4645, 4716, 3154, 18198, 1760` cycles.

They correspond to READY→INIT, INIT→phase0, phase0→phase1, through phase10→phase11, then phase11→DONE. The largest observed window is phase0→phase1 (33,000 cycles); INIT→phase0 is 28,679 cycles. The first numerical call differs only in those two windows: 28,573 and 36,196, respectively. All other stage-window values are identical across the four numerical calls.

READY→INIT includes reset, staging, runtime MP initialization and collective gathering. INIT→phase0 includes local arithmetic. The phase10→phase11 window includes final traffic, coverage checks, remote arithmetic and combination. Other phase windows also include callback/validation/collective work. They are checked protocol-stage windows, not isolated network-transfer times.

Per-PE arithmetic durations are identical across all four numerical calls:

| Interval | Minimum | Median | Maximum |
|---|---:|---:|---:|
| Local contribution | 352 | 786 | 797 |
| Remote contribution plus combination | 1,217 | 6,934.5 | 11,364 |

These local intervals include the timer helper boundary overhead. Different PE clock origins are not compared. Their sums or maxima cannot be subtracted from the root total to produce communication percentages or critical-path shares.

## Environment and memory scope

Both subprocesses completed with exit0; no timeout, trace/log limit or monitoring/termination error occurred. Compile and runtime orchestration durations were 30.167 and 322.113 seconds, respectively; these are not device-cycle measurements. Trace inventory has zero files/bytes.

Recorded metadata is Python3.11.8, x86_64, glibc2.38, NumPy1.25.0, SciPy1.15.3 and typing_extensions4.15.0. Distribution metadata is not independent import or ABI qualification.

All 81 final stored ELFs were inspected: 64 compute, 14 I/O/memcpy and three runtime-generated configuration/initialization images. Compute allocated low-memory ends range from25,856 to26,912 bytes. The maximum among allocated program sections is35,952 bytes in I/O images. The generated default initialization image has a bounded full48KiB low-memory load; it is not an additional application static allocation. High device-configuration segments are reported separately. This is a static image check, not runtime-stack or complete-PCG fit certification. The pre-runtime memory gate sees78 images; the three generated images are checked by this final audit.

The result characterizes one192-row principal matrix kernel on64 simulated PEs. It does not qualify a complete physical192-atom system, fullwater3000 execution, a complete solver, SDK speedup, physical frequency, novelty or publication readiness.
