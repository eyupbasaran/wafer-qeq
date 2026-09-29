# Matched R1/R3 local-SpMV profiling

## Final result: diagnostic-limited

The campaign completed all four builds and eight captures on 9 September 2026
at approximately 11:42 UTC. Retrieval verified 536 files. The unchanged primary
analyzer under Python 3.11 and the independent raw-evidence checker both
validated the data, scientific parity and exact repeats. **One predeclared
instrumentation gate failed. This is not a fully qualified matched attribution.**

| Whole-solve envelope | R1: 105 PEs, one row/PE | R3: 35 PEs, three rows/PE |
| --- | ---: | ---: |
| Original control | 832,521 cycles | 988,488 cycles |
| New profiling OFF, both repeats | 832,521 cycles | 988,499 cycles |
| New profiling ON, both repeats | 837,246 cycles | 1,014,751 cycles |
| ON/OFF overhead | 0.567553% | 2.655744% |

Both OFF/original comparisons pass the 1% gate and both ON/OFF comparisons pass
the 5% gate. However, R3's slowdown relative to R1 changes from 18.735623% with
profiling OFF to 21.201057% with profiling ON. The change is **2.465433 percentage
points**, exceeding the predeclared two-percentage-point limit. The failure is
confirmed by exact integer/rational arithmetic. No threshold was relaxed, no
failed data was discarded, and no replacement campaign or automatic retry was
launched.

The separate raw_timeline_v1 macro profile passed all of its gates and remains
usable with its documented caveats. This failed matched-SpMV attribution gate
does not invalidate those separate measurements.

## Descriptive measurements of the ON images

The values below describe the instrumented captures. Their cross-geometry
comparison remains diagnostic-limited. They are not an uninstrumented
whole-solve decomposition or a quantitative explanation of the OFF slowdown.

| Same-capture PE-local region | R1 mean cycles/PE | R1 share | R3 mean cycles/PE | R3 share |
| --- | ---: | ---: | ---: | ---: |
| Local dual-RHS SpMV, 55 calls | 86,497.71 | 10.3315% | 292,023.29 | 28.7781% |
| P-vector gather, 46 calls | 271,446 | 32.4221% | 154,652 | 15.2405% |
| All other local work and waiting | 479,282.28 | 57.2465% | 568,066.37 | 55.9814% |
| Mean PE-local whole duration | 837,225.99 | 100% | 1,014,741.66 | 100% |

Shares divide summed region cycles by summed PE-local whole cycles in the same
capture. Every PE's three regions add exactly to its local whole duration. The
denominator is not the synchronized envelope in the first table. The nine
X-gathers and all scalar collectives are included in Other, together with
arithmetic, guards, recording, scheduling and waiting. SpMV excludes vector
gathering and includes its timestamp-boundary overhead. No fixed timer cost is
subtracted and no numbers from the macro campaign are combined into this stack.

Local work is uneven: R1 owns 10 to 66 stored off-diagonal slots per PE (mean
39.505), while R3 owns 61 to 193 (mean 118.514). Measured SpMV totals range from
23,210 to 143,330 cycles in R1 and 155,925 to 468,105 in R3. These are physical-PE
work distributions, not independent repeated timings. Slots count the stored
loop work, including numeric zeros; they are not numerical nonzeros or network
traffic. The scatter is descriptive and contains no fit or causal inference.

The R3 ON raw and profile NPZ hashes exactly reproduce the accepted earlier
R3-only pilot. The new campaign adds R1 observations and exposes differential
measurement overhead. The earlier pilot did not contain that matched R1/R3
gate. Its per-geometry conclusion is not retroactively expanded into a passing
matched comparison.

## What passed and what remains open

- All 22 non-timing scientific fields match the same-geometry parent bitwise.
  All unchanged chemistry, host-oracle, stopping-path and input checks pass.
- All eight captures retain 46 updates and stats [46,45,46,0,0,0,6,7].
- Four matched repeat pairs have identical normalized timing/profile data.
- All 55 local SpMV intervals per ON PE are positive, ordered and contained in
  the whole interval; they are disjoint from the 46 P-gather intervals.
- The independent checker confirms raw U48 clocks, evidence bindings, per-PE
  sums and the failed cross-geometry interpretation gate. Its `status: passed`
  means the recheck passed; it does not mean every interpretation gate passed.
- The measured ON images spend substantial time outside the local SpMV loop.
  Precise attribution of the uninstrumented R1/R3 difference remains open.
- No new solver speedup, improved partition, sparse-halo result, external SDK
  runtime baseline, larger-system result or physical-hardware result was created.

## Evidence and figures

- Archive: evidence-v1.tar.gz, SHA-256
  3a5a0b6cb98dbd1e6ec7a38c4b95abc402c91c414775ba9b2fe9ebc1b0d9f301.
- Primary: analysis-v1/analysis.json, SHA-256
  745d5d1dceb51e8aaab2bad2dad5274e950d0536707d2281d453b641b420e57e.
- Independent: analysis-v1/independent-recheck-v1.json, SHA-256
  4cca741008f0f5c3f0575b68f54f0dfd8d09e1eff9c6c9c6b9df8596ae969a11.
- Read-only independent result review: INDEPENDENT_RESULT_REVIEW.md. It confirms
  the diagnostic-only interpretation and recomputes the main raw timing totals.
- Package manifest SHA-256:
  9898c2721fa3d4e07aa234766d32e149699d1f015502e1f837e440f7fe3b1d70.
- The independent checker has 56 local self-checks. The frozen campaign passed
  107 offline tests before launch; no offline test suite ran remotely.
- Preferred figures: figures-v2/spmv_and_other.png and .svg, and
  figures-work-v2/work_distribution.png and .svg. Their chart_data.json files
  contain exact values, denominators, all 140 PE points and source hashes.
- All four rendered figure versions were visually inspected. The preferred v2
  figures place the exact failed gate prominently below the title. Labels,
  zero-based scales and non-color distinctions are readable without clipping.
  Earlier figures-v1 and figures-work-v1 are preserved.

The fixed campaign has stopped. Further profiling would require a separately
reviewed design that reduces differential perturbation; changing the threshold
after measurement would not supply new evidence. The 48-hour research effort
has not started. Existing report/presentation versions and all remote evidence
are preserved. The VM is no longer required for this completed campaign; it has
not been shut down automatically.

## Preserved preparation and launch notes

The earlier inactive scaffold note is preserved as README.scaffold-v0.md. Its
source copies are now being generalized for both geometries. The accepted v1
source/evidence remains unchanged in ../spmv_profile_v1.

Preparation and deployment prerequisites passed. ../raw_timeline_v1 completed
all eight captures with primary and independent validation and all fixed
instrumentation gates. This campaign was launched on 9 September 2026 in
/home/ubuntu/qeq-spmv-profile-20260909-v2 on ubuntu@13.48.56.68, worker PID 8878.
launch-intent-v1.json and deploy-v1.json are preserved. Do not redeploy.

At approximately 11:08 UTC all four builds have passed and the first capture is
running. The eight-capture analysis is not yet available; no result is claimed.
The frozen package contains 668 manifest-bound files and 13,099,818 archive
bytes, following 107 offline checks. Archive SHA-256:
b3b19a6cb5731813e1f3262cbaf937e9cb81eb789fe129a912f36a1311316ed8.

The aim is to measure local SpMV versus all other local solve time in both the
R1 and R3 controls. Four fresh builds and eight balanced captures are planned.
The generated CSL must be byte-identical to the accepted R3 pilot's CSL; host
shapes, clock corrections and denominators are generalized for R1. See PLAN.md.

This is the last planned basic profiling comparison. Detailed scalar/vector
subdivision is optional, and the separate 48-hour research effort has not begun.

After retrieval, run the unchanged packaged primary analyzer under Python 3.11.
The independent raw-evidence checker (56 local self-checks) can run under the
bundled Python 3.12. Do not modify or relax source, evidence or acceptance gates
if a check fails. The plotting scripts are outside the frozen package and
require both successful analyses before generating a fresh figures directory.
