# M3 Gate C result: exact exchange through the full PCG/QEq solve

## Result

Gate C passed its frozen correctness protocol and produced a negative
performance result.  On CHO105 frame 0, replacing all 43 `gather_p`
ADD-allreduces with the exact 2-D `mov32` exchange preserved the complete
audited PCG/QEq execution bitwise in both matched pairs.  Modeled complete-solve
payload traffic fell from 13,343,702 to 3,862,202 source-counted word-hops, a
71.055993% reduction.  The exact arm was nevertheless slower: 1,237,495 versus
1,196,301 corrected Fabric Simulator cycles, an increase of 41,194 cycles or
3.443448%.

| Corrected Fabric Simulator envelope | Control | Exact 2-D | Exact minus control |
|---|---:|---:|---:|
| complete full solve | 1,196,301 | 1,237,495 | +41,194 (+3.443448%) |
| sum of 43 nested `gather_p` envelopes | 255,162 | 295,883 | +40,721 (+15.958881%) |
| each nested `gather_p` envelope | 5,934 | 6,881 | +947 (+15.958881%) |

Every value repeated exactly in pair A and pair B.  The result demonstrates
that the much smaller payload model does not, by itself, predict lower latency
for this implemented task and completion schedule.

## Frozen matched experiment

One compiled 15x7 image contains both `solve_control` and `solve_exact`.
Mode is selected before the whole-solve timestamp.  Both arms receive identical
CHO105 frame-zero bytes and use `N=105`, `MAX_DEGREE=66`, replacement interval
8, at most 128 updates, f32 `rtol=1e-5`, f32 `atol=1e-7`, and total charge zero.
They share all nine `gather_x` operations, scalar reductions, ELL traversal,
active-mask state machine, reliable replacements, post-gather f32 arithmetic,
mandatory final residual, charge reconstruction, outputs, and timing code.
Only the 43 `gather_p` operations differ:

- Control uses the frozen 210-lane zero-filled f32 ADD allreduce.
- Exact uses the accepted 20-stage 2-D row/column `mov32` allgather-store,
  carrying both owner words even after one RHS becomes inactive.

Both paths executed 43 synchronized updates.  The two RHSs stopped on updates
41 and 43; replacement counts were six and seven; replicated stats were
`[43,41,43,0,0,0,6,7]`.  The active mask was `3` for the first 41 gathers and
`2` for the last two.  Every PE reported path audit `[0,43,43,0,0]` in the
control and `[1,43,0,43,0]` in the exact arm.

## Gate B prediction versus observation

Gate B supplied a predeclared planning estimate, not an acceptance threshold:

| Delta estimate | Predicted from Gate B | Observed in Gate C | Observed minus predicted |
|---|---:|---:|---:|
| sum of nested gathers | +41,882 (`43*974`) | +40,721 | -1,161 |
| whole-update equivalent | +42,355 (`43*985`) | +41,194 | -1,161 (-2.741117%) |

Thus the whole-solve delta was within 1,161 cycles, or 2.7411%, of the
pre-run whole-equivalent estimate.  The arithmetic residual between the
whole-envelope delta and summed nested-envelope delta was 473 cycles; Gate B's
two estimates differ by the same 473 cycles (`43*11`).  This identity is an
arithmetic consistency observation, not a causal assignment of those cycles
to a particular mechanism.

The nested timings are not directly interchangeable across the Gate B and
Gate C binaries.  Gate B measured one update at 5,935 control and 6,909 exact
gather cycles; Gate C's trace-instrumented full-solve image measured 5,934 and
6,881 at each event.  The prediction was deliberately approximate and its
value or sign was never a pass/fail condition.

## Fail-closed parity and trace evidence

The counterbalanced protocol used four fresh `cs_python` invocations from one
compiled tree: pair A control then exact, and pair B exact then control.  A
separate aggregate process reloaded the captures with pickle disabled and
repeated shape, dtype, path, trace, oracle, chemistry, timing, replication,
and provenance gates.

Within both pairs, these rank-major arrays were uint32-bitwise identical:
`x`, `r`, `z`, `p`, `Ap`, `fresh_r`, `q`, `diagnostics`, `metrics`, `stats`,
`status`, `p_trace`, `ap_trace`, and `active_trace`.  Pair A and pair B had
identical scientific manifests within each arm, with no first mismatch.
All 43 reconstructed global `p` vectors produced exactly the recorded `Ap`
under the independent ordered-f32 SpMV (`maximum_ap_error = 0`).  Unused trace
records were raw zero, and every PE's gather intervals were contained inside
the whole solve and ordered without overlap.

All active `p` words were finite, and the raw-bit scan found no active
`-0.0` in either arm.  Inactive owner words were raw `+0.0`; therefore strict
uint32-bitwise parity applied without signed-zero canonicalization or any
tolerance fallback.  This does not establish equivalence for active signed
zeros, NaNs, infinities, NaN payloads, or arbitrary bit patterns.

The shared scientific manifest, including all final and 128-slot trace arrays,
is recorded in `M3_PCG_FULL_SOLVE_RESULT.json`.

## Chemistry validation

Agreement between arms was not treated as correctness by itself.  The host
independently reconstructed every traced SpMV, the final fresh residual
`b-Hx`, `q=s-lambda*t`, neutrality, and the ordered-f32 and dense-f64 chemistry
oracles.  Both pairs produced the same diagnostics and passed every frozen
gate:

| Chemistry diagnostic | Observed | Acceptance ceiling |
|---|---:|---:|
| fresh residual squared, RHS s | 3.8278904e-7 | 4.0051864e-7 |
| fresh residual squared, RHS t | 9.2095291e-9 | 1.0520504e-8 |
| neutrality error (e) | 1.4193356e-6 | 2e-5 |
| max charge error vs f32-rounded KKT (e) | 7.6740377e-5 | 1e-4 |
| max charge error vs source (e) | 7.6885079e-5 | 1e-4 |
| stationarity infinity norm (eV/e) | 2.0954689e-4 | 5e-4 |
| scaled KKT backward error | 3.8728694e-6 | 5e-6 |
| energy error vs rounded KKT (eV) | 9.0545562e-6 | 2e-4 |
| dipole error vs rounded KKT (e Angstrom) | 4.2757929e-4 | 5e-4 |

Charge RMSE versus the rounded KKT solution was `2.1040682e-5 e`.
Maximum absolute differences from the independent ordered-f32 host solve were
`4.4330955e-7` for `x` and `7.0035458e-7 e` for `q`.  Metrics, stats, and
final phase also reproduced the frozen M1 record bitwise.

## Traffic arithmetic

The vendored SDK 2.10 allreduce route carries each payload lane across 1,154
links.  The frozen control path has 52 packed 210-lane vector collectives and
643 scalar lanes:

```text
control = (52*210 + 643) * 1,154
        = 13,343,702 payload word-hops.
```

Gate C changes only 43 `p` gathers.  Nine `x` gathers and all 643 scalar lanes
remain on the allreduce:

```text
exact p exchange = 43 * (2*105*(105-1)) =   939,120
unchanged path   = (9*210 + 643) * 1,154 = 2,923,082
exact total                                  3,862,202
saved                                         9,481,500
reduction                                       71.055993%.
```

The control therefore carries 3.454947x the exact arm's modeled payload
traffic.  `gather_p` alone falls from 10,420,620 to 939,120 word-hops, a
90.987868% reduction.  The older 1,877,702-word-hop model replaces all 52
vector collectives and does not describe this p-only experiment.

These counts are source/topology-derived payload-link traversals.  They omit
headers, routing/control wavelets, completion, queueing, backpressure, task
activations, arithmetic, and teardown.  They are not measured bytes,
bandwidth, latency, energy, or power.

## Timing and historical-M1 interpretation

The primary values are reference-corrected cross-PE envelopes.  The full
envelope includes device validation and initialization, all updates and
reliable refreshes, the mandatory final residual, Q reconstruction, and
device charge validation.  H2D/D2H, clock-reference and synchronization
launches, compilation, simulator startup/shutdown, and host checks are
outside it.  The nested sums include the implemented tasks and completion
behavior and are not network-only latency.

Historical M1 recorded 1,185,126 cycles.  Gate C's control is 11,175 cycles,
or 0.942938%, higher, but that is not the matched comparison: Gate C adds
per-event value traces, nested timestamps, path auditing, and A/B selection.
Historical M1 is a semantic and planning anchor.  The valid timing denominator
is the instrumented 1,196,301-cycle control in the same Gate C image.

For completeness, process-level `sim_stats.json` cycle counts were 2,051,692
and 2,051,685 for the two controls and 2,092,887 and 2,092,878 for the two
exact runs.  These include simulator setup, host interaction, transfer, and
idle shutdown, so they are provenance diagnostics rather than kernel metrics.
Raw absolute timestamp words were retained but were not required to match
across invocations.

## Reproducibility and bundle roots

- Compact publication record: `M3_PCG_FULL_SOLVE_RESULT.json`, SHA-256
  `275ccb88b1032aae038484217dfb718ac1ed985c303fafad31665beba5a064d1`.
- Passing raw aggregate `result.json`: SHA-256
  `7f671fa1c822b215ffa8324ef0d8339bc91c7a9623461033b32975b7ca5fe31a`.
- Publication-bundle root, the SHA-256 of `ARTIFACTS.sha256`:
  `c21d872e7fd5850debf308f3a9e99c80c90ffac52120009851c17d2eaa00093d`.
  All 28 manifest entries were reverified after download.
- Four lossless capture hashes, in A-control, A-exact, B-control, B-exact
  order: `732cf1dac4a68c515944066f999128dd3eeaf83558af9a60a90b4335324898d7`,
  `aec2e9fd3678e6e43dc7c019d58338081bb3b66786223063a74a8e99146b7b2a`,
  `390da60febb6e64c227170583d5f1b261908d9255c1e300d17f01fb5d1d9bb5a`,
  and `fccdaff8d61c1d02e9fa00d8def96763edd77d1798aab8b49a6f93e520b8412e`.
- Compiled tree / compiler `out.json`:
  `b55851c88eb8ceafdf5f61133c1fea671d0f449ba424b5cadd74e0f6739e2d7b`
  and `21cf3f7ff8e83c2e8919d45d30f649ce8599604b40672da49fdb1ca020016795`.
- SDK 2.10 SIF:
  `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`.
- Layout / PE / runner / wrapper / ABI:
  `a0c01b2e7f121e9d50006b68a97a493bb69bb28b38185b060144b3a471ad41a9`,
  `d96bc008ad785034f5c9f78572afd0778fb7b016173e844b1ab7e476b0ab5411`,
  `9c35c6e24a2e1598c6e328b51cdf08d90f45a5c48e23edd97def509c84144097`,
  `fe3e04ca00fa193a3963a5a564f5a444329135f5face5ec8039fd89631e33a10`,
  and `8b40842be731a14d915e800a4abd93cace63d2eb5ab150bcb980a951675d1fe6`.

The compact JSON pins every input, source, scientific array, capture, child
record, compile/SDK log, simulator log/stat/config, raw aggregate, compiled
tree, and the complete 28-entry artifact manifest.  All four invocations used
the same `simconfig.json` hash,
`ac8861b1a0ab97042fb33484d83a4d3ef124877e9bef550a89a5efe1f6da2be3`.

## Claim boundary

This result establishes one narrow statement: for finite CHO105 frame-zero
data, the frozen `rtol=1e-5`, `atol=1e-7`, max-128, `Q=0` solve, and this fixed
15x7 WSE-3 Fabric Simulator image, replacing only all 43 `gather_p`
ADD-allreduces with the implemented 2-D `mov32` exchange preserves the audited
complete PCG/QEq path and final chemistry bitwise, reduces source-counted
payload word-hops, and is slower in the matched corrected simulator envelopes.

It does not establish physical WSE-3 performance, wall-clock latency,
throughput, power, or energy; behavior for another frame, molecule, system
size, rectangle, tolerance, or trajectory; scaling; network-only or
diameter-only latency; arbitrary-bit communication equivalence; or a causal
traffic-to-latency model.
