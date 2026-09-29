# R3 two-slot SpMV unrolling

Status: completed and locally validated on 2026-09-06. Two-slot unrolling reduces the measured R3 whole-solve envelope by 6.377113%, with unchanged scientific outputs. The independent raw-number check also passes.

This bounded comparison tests whether two-slot loop unrolling reduces validated whole-solve cycles. The source keeps ascending ELL slot order, the same two accumulators, matrix values, vector communication, numerical settings, checks and scientific traces. No new profiler is enabled. The [plan](PLAN.md) fixes two images and four captures in control/unroll2/unroll2/control order.

The existing kernel already shares each column index and matrix value across both RHSs. This change targets loop control and compiler scheduling, not new RHS fusion or a new communication algorithm. Extra code and register pressure may erase any benefit. No positive outcome is presumed.

The preceding statement records the prelaunch hypothesis. The measured outcome and its limits are below.

On 2026-09-06, a read-only VM check confirmed that the prior raw-SpMV campaign had completed, its worker PID was absent, the new namespace did not exist, and 9,142,824,960 bytes were free. The previous completion record SHA-256 was `ea6e11c96ae7420a400901afb184cf70ebe51568eea4479b00d844591a22544c`.

All experiment artifacts are new files here or in `/home/ubuntu/qeq-multirow-unroll2-20260906-v1`. Earlier sources, evidence and presentation versions are preserved. Physical hardware is outside this experiment.

## Launch checkpoint

All 61 offline tests passed: 11 generator/FP32-order, 17 comparison/evidence, and 33 fake-SDK driver tests. Independent prelaunch source review passed. The packaged host oracle and historical R3 capture were revalidated without SDK import: 46 updates, unchanged chemistry gates, 26 raw fields, and 988,488 historical cycles.

Deployment succeeded and started worker PID 17386. The fixed order remains control, unroll2, unroll2, control; no retry or further experiment is included. The package contains 664 manifest-bound files and its archive has 13,085,969 bytes. Archive SHA-256: `dbca1b45e067407ec2954bebb3880204a17284234c6bb6af37239e4d45d04fc0`. Manifest SHA-256: `707ec8f26987f06bcc1e0af44bcc63e45a86f413b6bbb52e27f82c451d5de965`.

## Completed result

| R3 variant | First capture, cycles | Second capture, cycles |
|---|---:|---:|
| Fresh control | 988,488 | 988,488 |
| Two-slot unroll | 925,451 | 925,451 |

The candidate saves 63,037 cycles, or 6.377113% of fresh-control latency; control/candidate speedup is 1.068115x. Both controls exactly reproduce the historical R3 raw capture, so the separate 1% baseline-drift gate passes with zero drift. Both candidate raw files also repeat byte-for-byte. Two deterministic repeats establish reproducibility here; they do not estimate a performance distribution.

This is a CHO105 frame-zero Fabric Simulator result: 35 PEs on a 7-by-5 rectangle, identity ownership, three rows per PE, and the existing 210-word full-vector gather. Both arms retain the original whole-solve and gather traces, with no added phase profiler. The measured envelope still includes the existing scientific checks and recording work.

All four captures pass the unchanged chemistry and PCG gates. All 22 non-timing fields match the historical R3 parent bitwise, including 46 updates and stats `[46,45,46,0,0,0,6,7]`. Scaled KKT backward error is `1.837897611639954e-6`, below the unchanged `5e-6` limit. Common settings remain rtol=5e-6, atol=1e-7, maximum 128 updates, replacement interval 8 and total charge zero. Scientific validity and timing validity are checked separately.

Both builds pass the 35-PE ELF inventory, fit and nonoverlap checks. Maximum low-address allocated section ends are 37,600 bytes for control and 36,544 for unroll2. These are allocated-section checks, not stack bounds. All two compiles and four captures completed without retry or a failure record; no physical device endpoint was used.

## Local analysis compatibility correction

The original frozen analyzer stopped locally at exact equality between local and remote science-report dictionaries. No `analysis-v1` output was created. Four derived FP64 rounded-KKT error summaries differ between host environments; the largest absolute discrepancy is approximately `8.88e-16`. The underlying 22 raw scientific fields are bitwise identical. The same four discrepancies occur in the historical parent reports; the exact numerical-library cause is unproven.

The separate [analyze_v2.py](analyze_v2.py) preserves the packaged analyzer and changes only two in-memory source anchors. It requires exact equality of each complete local report with the locally recomputed historical parent report, and exact equality of each complete remote report with the frozen remote parent report. Every original raw science, chemistry, package, image and timing gate remains active. No floating tolerance was introduced and no scientific acceptance threshold changed. The adapter's seven self-tests pass. The [correction record](analysis-v2/analysis-correction.json) binds the adapter, original analyzer, executed source and accepted analysis hashes.

The separate [raw recheck](analysis-v2/independent-recheck-v1.json) passes: 26-field schema, 22-field science parity, Python-integer 48-bit whole/gather timestamps, all 46 gather intervals per PE, normalized repeatability and exact comparison ratios. Its 17 self-tests pass. It imports no SDK, driver, main analyzer or solver; it does not duplicate the main analyzer's chemistry or ELF checks.

The [independent result review](INDEPENDENT_RESULT_REVIEW.md) also passes with the stated caveats. A final source-integrity check confirms that all 14 frozen files from this campaign and all 16 frozen files from the preceding raw-SpMV campaign remain unchanged.

## Interpretation and next decision

This is a validated local implementation improvement. Two-slot loop unrolling is a standard optimization; the result establishes neither a new SpMV algorithm nor a new collective. The unchanged source arithmetic and bitwise outputs support the measured comparison, but instruction-level attribution of the gain remains unverified.

The earlier matched R1 implementation still has lower latency: 832,521 cycles with 105 PEs versus this candidate's 925,451 with 35 PEs. The candidate therefore takes 11.162481% more cycles than historical R1. That is historical cross-geometry context, not a new interleaved R1/R3 trial. It does not establish a whole-application best result or a hardware resource-efficiency result.

The next narrow candidate is the same two-slot change in the faster R1 baseline, with a fresh same-geometry control and unchanged time-to-accuracy gates. No further remote campaign is scheduled by this completed experiment. A fair official SDK SpMV baseline and genuinely larger chemistry remain necessary research work; this single-case engineering gain alone is insufficient for a publication-level claim. The VM has not been shut down.

## Evidence identities

- Retrieved evidence: 204 verified files in `evidence-v1`; archive SHA-256 `f5cc6a359e8a652a4a8768cb895042d54813032f59d5a59d24548fa622f12241`.
- Retrieval manifest SHA-256: `4c398d5f7a22a824f4bc4a4d7642baf7318a71bdf215d51993ce35a9ac51be7d`.
- [Accepted local analysis](analysis-v2/analysis.json) SHA-256: `60e2149a4f8b7b35825a471f1fc94b0edd4bbced334690e8b11cb321f1d3a854`.
- Independent raw recheck SHA-256: `a478217661f263ce6f86293d3741a3667fb0829568eeb8543bb422756d2eb31c`.
- Original analyzer SHA-256: `66aefb79352965ebae6dbbca38a840596f3245d358c78bfd3689f1aaf244fc7e`; local adapter SHA-256: `4eee834725a5e1802448d81e51160f14e781ed04c85b4a9db83596ede641dab4`.
