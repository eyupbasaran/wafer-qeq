# Matched multirow phase profiling

Status: four builds and all eight captures completed. Local numerical validation, separate raw clock/counter verification and all within-arm repeats passed. Assessment: **diagnostic-limited**, because ON/OFF instrumentation overhead exceeds the predeclared 5% limit in both geometries. This campaign produced no new speedup.

The question is why the common-tolerance R3 control takes 988,488 cycles versus R1's 832,521 despite its shorter P-vector gather envelopes. The diagnostic adds low-memory local cumulative profiling, retaining all original scientific work, stopping rules, collectives and audit traces.

## Fixed scope

- Four fresh builds: R1/OFF, R3/OFF, R3/ON, R1/ON.
- Eight fresh simulator captures in the order specified in PLAN.md, with two repeats per arm.
- Frozen CHO105 frame zero; identity ownership; two RHSs; full-vector gather; common rtol=5e-6, atol=1e-7 and at most 128 updates.
- All 22 non-timing scientific fields must match the qualified same-geometry parent, and all unchanged chemistry checks must pass independently.
- No automatic retry, cleanup, broader sweep or physical execution.

The exported profiling arrays occupy 300 bytes per PE, with additional small internal state and code. All PE images passed allocated-section fit and overlap checks. Maximum section ends were 26,800/31,920 bytes for R1 OFF/ON and 38,080/40,480 for R3 OFF/ON; these are not stack bounds. The 15-category decomposition includes instrumentation work and cannot be applied directly to uninstrumented whole-solver cycles.

## Local qualification and custody

All 56 offline tests passed: 12 generator tests, 13 analyzer tests and 31 driver/guard tests. Independent source review passed. Packaged source identities and both historical full-solve anchors were rechecked locally without importing the SDK.

- Package: `package-v1`, 666 manifest-bound files.
- Package manifest SHA-256: `4bd32615b53e5358672892e64b9a0c6eb69f7e42fa79dd98353d4de194627682`.
- Archive: `package-v1.tar.gz`, 13,098,307 bytes.
- Archive SHA-256: `3161e1d0686c5a4b50198c30b46418e39edba8c91a44a85d506e2ac4f0419924`.
- Remote namespace: `/home/ubuntu/qeq-multirow-profile-20260905-v1` on the authorized VM.
- `deploy-v1.json` records successful package verification and worker PID 12472.

All earlier sources, results and presentation versions remain preserved. Runtime additions are restricted to the three known SDK support ELFs, matched against the same-geometry parent.

## Interpretation gates

Report OFF/original and ON/OFF differences before phase shares. The predeclared limits are 1% absolute OFF/original shift, 5% absolute ON/OFF shift and 2 percentage points of change in the R3-versus-R1 slowdown. Failure limits attribution; it does not relax numerical acceptance or trigger a new campaign.

Category totals are additive within each PE. Across PEs, use distributions or the latest-finishing PE plus its start skew. Do not add category maxima, interpret waiting as pure network latency or claim a causal critical path.

## Completed evidence

The completed capture order is the exact fixed order above. All eight command records have exit code zero, with no failure record or retry. `evidence-v1` contains 534 hash-verified files; archive SHA-256: `0aeb4ff9b5c8b650e96385f1d6962a388964916a0f0e974684e70cb8b9554eba`.

The packaged analyzer reran every unchanged full-solve/chemistry gate and reparsed all PE ELF memory inventories. `analysis-v1/analysis.json` SHA-256: `a4ff209dd53cb7da79d1b1fbd5d53cf52ea5399be71ea3c175fe811ab80acf9c`.

The separate local `recheck_independent.py` imports neither SDK, solver nor primary analyzer. It passed 37 in-memory checks and independently reconciled archive bytes, scientific-array parity, U48 clocks, cumulative totals, repeats and exact rational interpretation thresholds. Its output `analysis-v1/independent-recheck-v1.json` SHA-256 is `c81d6dc819a6225230af80eb47938282e6f81f98224ce4ee509888d314bd921c`. It does not rerun the chemistry oracle or parse ELF memory; those are the primary analyzer's separate checks.

## Final repeated results

| Arm | Whole cycles in both repeats | Observation |
|---|---:|---|
| R1/OFF | 832,520 | One cycle below the qualified 832,521 parent |
| R3/OFF | 988,498 | Ten cycles above the qualified 988,488 parent |
| R1/ON | 993,088 | 19.28698% above R1/OFF; fails the 5% interpretation limit |
| R3/ON | 1,177,621 | 19.13236% above R3/OFF; fails the 5% interpretation limit |

Every capture matches all 22 non-timing fields of its same-geometry parent. Both layouts still take 46 updates and pass unchanged chemistry gates. Raw and profile NPZ bytes repeat exactly within each arm. Profile counts, fingerprints, additive totals and P-gather trace reconciliation also pass.

R3 is 18.73565% slower than R1 with profiling OFF. Its relative slowdown with profiling ON is 18.58174%, a shift of 0.15391 percentage points. The cross-geometry 2-point gate passes, but this does not override the two failed 5% overhead gates. Detailed phase percentages remain instrumented diagnostics, not the original program's decomposition.

## Useful accounting without extra instrumentation

`analysis-v1/off-gather-accounting-v1.json` uses the existing 46 P-gather trace intervals in each OFF capture. Each interval is checked for ordering and containment, then subtracted from the same PE's local whole duration. Both repetitions agree.

| Mean local cycles per physical PE | R1/OFF | R3/OFF | R3 versus R1 |
|---|---:|---:|---:|
| P-gather intervals, summed | 271,446 | 154,652 | -43.0266% |
| All other timed work and waiting | 561,053.99 | 833,836.63 | +48.6197% |
| Whole local duration | 832,499.99 | 988,488.63 | +18.7374% |

The two regions are additive within each PE. These are means of PE-local durations, distinct from the whole-solve envelope in the preceding table. The remainder includes SpMV, other arithmetic, scalar and X collectives, preparation, checks, traces and control; it must not be labeled SpMV or communication alone. Per-event P-gather launch/completion skew is 20 cycles for R1 and 10 for R3.

This shows that lower P-gather time is outweighed by increased time elsewhere. Static slot counts in `SOURCE_COST_MAP.md` also show that R3 triples average local row work while slightly reducing relative slot-load imbalance. These observations narrow the next question without proving a detailed causal breakdown.

## Next bounded step

Use a SpMV-only raw-timestamp pilot if a sharper decomposition is needed: 55 start/end pairs require 660 bytes/PE, and duration arithmetic can run on the host. Retain the same correctness and overhead checks. This is a proposed follow-up; no new compiler/runtime campaign was launched. An official isolated SDK SpMV baseline and genuine larger chemistry remain necessary before broad performance or novelty claims.

The fixed experiment is finished. The VM remains on; no cleanup or shutdown was performed. Do not redeploy or rerun any completed capture.
