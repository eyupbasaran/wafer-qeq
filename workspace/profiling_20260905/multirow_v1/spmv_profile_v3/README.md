# Call-site SpMV profiling v3

This narrowly scoped follow-up supports the unsent adviser report. It does not
start the separate 48-hour research effort. All previous experiments and report
versions remain preserved. See PLAN.md for the frozen scientific scope, metric
definitions and predeclared acceptance gates.

## Launch state

Local source qualification passed 116 tests. The independent arithmetic checker
passed 56 synthetic checks. Two cross-reviews found no source-level blocker.
Neither compiler inlining nor reduced timing perturbation is assumed.

One deployment succeeded on 9 September 2026, starting worker 11101 under the
fresh remote namespace `/home/ubuntu/qeq-spmv-profile-20260909-v3` on the
authorized host. `launch-intent-v1.json` and `deploy-v1.json` retain the exact
transport record. Do not call package or deploy again.

Package: 668 files; 13,104,116 compressed bytes.

- Manifest SHA-256: `25a6f1243c8ebb24f7117e800635fc749b9f88e53c5a77f63fd5d5504d02b271`
- Archive SHA-256: `6fcd8720a23dd1bf7c725404abc08b527bf6327323854ba621031f1e2ae4d445`
- Generated PE SHA-256: `757fb8ea80cb158dfb0c7a0ea0fe9003217fe34dd5c77e2451252266e82b425a`

The four builds and eight matched simulator captures completed successfully.
All science, exact-repeat and predeclared calibration gates pass. The primary
assessment is `share-with-caveats`, confirmed by the separate independent
raw-data checker. No new campaign or automatic retry was started.

## Final result

| Whole-solve envelope | R1 | R3 |
|---|---:|---:|
| OFF, both repetitions | 832,521 | 988,499 |
| ON, both repetitions | 825,338 | 975,087 |
| Signed ON/OFF change | -0.862801% | -1.356805% |

The OFF R3/R1 slowdown is 18.735623%; ON is 18.143960%. The absolute shift is
0.591663 percentage points, inside the fixed two-point limit. The previous v2
shift remains 2.465433 points and diagnostic-limited. No threshold changed.
OFF/original shifts are 0% R1 and 0.001113% R3. All 22 non-timing scientific
fields match each same-geometry parent bitwise, with exact normalized profiles
and timings in all four repeat pairs.

| Same-capture mean local cycles per physical PE | R1 ON | R3 ON |
|---|---:|---:|
| All 55 local SpMV call envelopes | 79,931.428571 | 268,542.371429 |
| All 46 P-gathers | 271,446 | 154,652 |
| Other local elapsed time | 473,940.561905 | 551,883.285714 |
| Local whole duration | 825,317.990476 | 975,077.657143 |
| SpMV / summed PE-local duration | 9.684925% | 27.540614% |

The ON images are faster than OFF. This is instrumentation-induced execution
perturbation, not a newly qualified solver optimization. Compiled-code changes
are confirmed, but their detailed causal timing contribution is unresolved.
Small whole-run perturbation does not bound individual-region error.

The main practical improvement is a matched SpMV readout that now satisfies the
unchanged comparison gates. The 48-hour effort remains deferred. Scalar-only,
pure-network, external SDK runtime, scale and physical-hardware conclusions are
not established by this campaign. Other time includes computation, collectives,
checks, recording and waiting; it is not a chemistry/MD fraction.

## Preserved evidence

Retrieval authenticated 536 files. No remote or previous evidence was modified.

- Evidence archive SHA-256: `c0a0216a3f7a718f2bc72239dd02dcb3bd55eb47acd378fe1b764f5aa249f476`
- Primary analysis SHA-256: `36f7994db2b9f7d2daf817fc3dbde694d17f9f750ec6c127e42d350409a71b00`
- Independent check SHA-256: `4aacfe45e550aa4e498a7cbf58ad144a3dc0fae123a4165ddade061fcd0eaefa`
- Compiler inspection SHA-256: `6acf113cdbfe819b119603d353d5ea3de70a106493818890ef9885b49be8903a`

`compiler-inspection-v1.json` authenticates all 560 v2/v3 ELF inputs against
their retrieval manifests. All 140 OFF .text payloads match byte-for-byte across
versions. Every v2 ON image has an exact fused_spmv function symbol; every v3 ON
image lacks it. V3 ON .text is larger. These observations are consistent with
changed compiler organization; they do not prove a particular inlining decision,
stack behavior or cycle cost.

`figures-v1` and `figures-work-v1` contain independently checked PNG/SVG figures
and exact chart-data JSON. Both rendered figures were visually inspected.
The updated adviser report is `../../../report_20260909_latex_v7/report.tex`.
The remote campaign has completed and all analysis inputs are local. No automatic
VM shutdown or external report sending was performed.

## Analysis procedure

After a terminal campaign record, retrieve once using the existing exclusive
manager. Run the packaged primary analyzer with local Python 3.11 to match the
remote host's summary arithmetic. Python 3.12 changed built-in floating-point
`sum`; this matters for exact same-analyzer derived-summary checks. Do not
alter measurement tolerances or evidence to work around a version mismatch.

Run the separately pinned independent checker against the original package and
retrieved evidence. It recomputes integers and uses its existing 1e-12 tolerance
for presentation floats. A passing independent check can confirm a failed
instrumentation gate; the campaign assessment remains authoritative.

Only completed and independently checked results may be plotted. Never stack
durations from the separate macro-profiler images into these SpMV captures.
