# Independent result review: matched raw SpMV profiling

The eight-capture experiment is complete. Scientific validation and repeat checks pass. The campaign's attribution assessment remains **diagnostic-limited** because the predeclared cross-geometry perturbation gate failed. This review does not change any gate or authorize another run.

## Evidence and checks

- [Primary analysis](analysis-v1/analysis.json): SHA-256 `745d5d1dceb51e8aaab2bad2dad5274e950d0536707d2281d453b641b420e57e`.
- [Independent raw-number recheck](analysis-v1/independent-recheck-v1.json): SHA-256 `4cca741008f0f5c3f0575b68f54f0dfd8d09e1eff9c6c9c6b9df8596ae969a11`.
- The independent recheck binds the primary analysis and checker source, authenticates package/retrieval files and archives, and checks 22 scientific fields against each geometry's preserved parent. It does not repeat chemistry or ELF/resource qualification; those remain separate primary-analysis checks.
- This additional read-only review independently decoded all eight whole clocks and all four ON captures' 55 raw SpMV intervals per PE. Raw hashes, duration arrays, sums, local-share denominators, and normalized paired reports match the recorded analysis.

## The failed gate

| Geometry | OFF whole cycles | ON whole cycles | ON/OFF increase |
|---|---:|---:|---:|
| R1: 105 PEs, 15 by 7 | 832,521 | 837,246 | 0.5675532509% |
| R3: 35 PEs, 7 by 5 | 988,499 | 1,014,751 | 2.6557437084% |

Both ON/OFF changes pass their 5% limit. OFF/original changes also pass the 1% limit: R1 is unchanged; R3 differs by 11 cycles from 988,488.

R3's extra whole cycles relative to R1 change from **18.7356234858% OFF** to **21.2010567981% ON**. The difference is **2.4654333123 percentage points**, exceeding the 2-point limit by **0.4654333123 points**. The exact difference is `286411391950 / 116170812861` percentage points. This failure is numerical and remains unchanged by successful scientific validation or exact repeatability.

## Descriptive measurements within each instrumented geometry

These numbers describe the ON images. Shares use summed physical-PE local whole duration, not the cross-PE whole envelope or an OFF denominator.

| Measured quantity | R1 ON | R3 ON |
|---|---:|---:|
| SpMV cycles per call, min to max across PEs | 422–2,606 | 2,835–8,511 |
| Mean SpMV cycles per call per PE | 1,572.685714 | 5,309.514286 |
| Sum of 55 calls per PE, min to max | 23,210–143,330 | 155,925–468,105 |
| Mean sum of 55 calls per PE | 86,497.714286 | 292,023.285714 |
| Share of summed PE-local whole duration | 10.3314654908% | 28.7780918088% |
| Individual PE local-share range | 2.7722502646–17.1196307807% | 15.3659747995–46.1304449801% |
| Union ELL row slots per PE, min to max | 10–66 | 61–193 |

Every PE's 55 measured calls have the same local duration in this frozen run. This agrees with the fixed loop schedule; it does not establish behavior on a changing chemistry workload. The slot counts are executed union-schedule row slots, including zero-valued slots, rather than current-frame nonzero counts.

The maximum local call cost is 1.6570 times the mean in R1 and 1.6030 times the mean in R3. The largest SpMV cost occurs on PE 86 in R1 and PE 23 in R3. PE 0 finishes the whole solve last in both layouts. Its measured SpMV local share is 6.1028775913% in R1 and 16.7969300480% in R3. Therefore, identifying the PE with the largest local SpMV duration does not identify a causal whole-solve bottleneck.

## Permitted interpretation and closure

Per-geometry descriptive observations remain usable when explicitly labeled as instrumented, diagnostic measurements. They show local work variation worth understanding. Passing each geometry's whole-overhead limit does not qualify the campaign's failed matched attribution test, establish zero phase-specific bias, or justify assigning these fractions to uninstrumented execution.

Do not claim that the measured R3/R1 SpMV ratio explains the uninstrumented solver slowdown. Do not subtract these durations from the separately instrumented macro timeline: the images and measurement effects differ. The complement of local SpMV time contains communication, checks, other arithmetic and waiting; it is not communication-only time. Local fractions also provide no direct Amdahl ceiling because changes in one PE's work can affect other PEs' waiting.

The [macro-timeline campaign](../raw_timeline_v1/analysis-v1/analysis.json) remains qualified under its own predeclared interpretation gates. The matched local-SpMV attribution remains diagnostic. The planned experiments have finished; calling all basic profiling fully qualified would overstate the outcome. No source/evidence changes, new experiment, gate relaxation, or remote connection was made during this review.
