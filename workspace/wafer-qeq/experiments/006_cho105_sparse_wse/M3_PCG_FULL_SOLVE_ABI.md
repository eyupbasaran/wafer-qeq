# M3 Gate C: same-image full-solve PCG ABI

Gate C is the full-solve continuation of the accepted Gate B one-update
ablation.  It asks one narrow question: on the frozen CHO105 frame-zero solve,
does replacing every `gather_p` ADD allreduce with the accepted exact 2-D
`mov32` route preserve the complete PCG/QEq execution, and what happens to
source-counted traffic and Fabric Simulator cycles?

## Frozen scope

The publication run is fixed before execution:

```text
dataset                  lammps-reaxff-cho105-exact-v1
source timestep          0
program rectangle        15 x 7, one atom per PE
N                        105
MAX_DEGREE               66
REPLACE_INTERVAL         8
MAX_GATHER_RECORDS       128
initial s/t              source-exported frame-zero predictors
rtol                     1e-5
atol                     1e-7
maximum updates          128
total charge Q           0
target                   WSE-3 Fabric Simulator
```

The normalized `t` predictor contains `-0.0`.  Gate C deliberately retains
the frozen ADD-allreduce path for every `gather_x`, including the initial
predictor, reliable replacements, and mandatory final residual.  Only
`gather_p` changes.  This keeps signed-zero behavior in the unchanged common
path and prevents an `x`-exchange change from being folded into the result.

The frozen M1 execution observed 43 synchronized updates, RHS stopping updates
41 and 43, replacement counts six and seven, 43 `gather_p` calls, and nine
unchanged `gather_x` calls: initial `x`, seven union refresh events, and final
`x`.  These values are semantic regression anchors.  Convergence within the
declared mathematical gates remains the solver acceptance condition, while an
identical control/exact path is additionally required for an isolated
exchange comparison.

## Matched image and entrypoints

One compiled image contains both full-solve entrypoints:

```text
solve_control(i16 max_iters, f32 rtol, f32 atol, f32 total_charge)
solve_exact(i16 max_iters, f32 rtol, f32 atol, f32 total_charge)
```

`solve_control` selects the frozen 210-lane, zero-filled f32 ADD allreduce for
every `gather_p`.  `solve_exact` selects the accepted 20-stage row/column
`mov32` allgather-store.  Mode selection occurs before the whole-solve start
timestamp.  Both arms share the same input validation, `gather_x` operations,
scalar collectives, ELL traversal, f32 arithmetic order, active-mask state
machine, reliable replacement logic, final residual, charge reconstruction,
outputs, and timestamp code.

The two paths rejoin immediately before the unchanged ELL SpMV and `pHp`
reduction.  The exact route always carries two owner words per PE, including
explicit `+0.0` for an inactive RHS; it does not conditionally shorten the
schedule after one RHS converges.

The legacy `solve()` entrypoint remains the ADD control for compatibility.  It
is not a publication arm.  The historical M1 full solve is a semantic and
planning anchor, not the Gate C performance denominator; timing comparisons
use `solve_control` from this same image.

## Additive host-visible audit ABI

All frozen M1 symbols retain their meanings.  Gate C adds the following
per-PE outputs.  `MAX_GATHER_RECORDS` is exactly 128.

| Symbol | Per-PE type and length | Meaning |
|---|---:|---|
| `fresh_r_local` | `f32[2]` | mandatory final fresh residual `b-Hx` for `s,t` |
| `path_audit` | `u32[5]` | selected mode and gather-path completion counters |
| `gather_trace_words` | `u16[6*128]` | local 48-bit start/end words for every `gather_p` |
| `p_trace` | `f32[2*128]` | local owner `p_s,p_t` presented at each `gather_p` |
| `ap_trace` | `f32[2*128]` | local `Ap_s,Ap_t` produced from that gathered vector |
| `active_trace` | `u32[128]` | active-RHS mask at each `gather_p` |

`path_audit` has this fixed layout:

| Index | Meaning |
|---:|---|
| 0 | mode: `0` control, `1` exact |
| 1 | number of `gather_p` operations started |
| 2 | number completed through the control callback |
| 3 | number completed through the exact exchange completion task |
| 4 | overflow or invalid-mode failure flag |

For the frozen successful path, every PE must report:

```text
control path_audit = [0, 43, 43, 0, 0]
exact   path_audit = [1, 43, 0, 43, 0]
```

For trace event `k`, slots `2*k:2*k+2` in `p_trace` and `ap_trace` are the
local two-RHS values.  `active_trace[k]` is a bit mask: bit zero is `s`, bit
one is `t`.  The frozen path therefore expects mask `3` for the first 41
events and mask `2` for the last two.  Inactive owner values must be raw
`+0.0`.

Slots `6*k:6*k+3` and `6*k+3:6*k+6` in `gather_trace_words` are the local
start and end timestamps.  Only the first `path_audit[1]` events are
meaningful.  Every unused trace slot must remain raw zero.  Trace overflow is
fail-closed and cannot produce an accepted result.

`fresh_r_local` is the residual from the mandatory final `Hx`, not the final
recursive `r_local`.  The host must independently rebuild it from the exact
uploaded operator and returned `x_local`.  The `gathered_p` alias is not a
full-solve audit output because the reusable global buffer is overwritten by
later `x` gathers.

For every recorded event, the host reconstructs the two global owner vectors
from all 105 `p_trace` records, evaluates the ordered-f32 sparse product, and
checks each PE's `ap_trace`.  Control and exact traces, final scientific
arrays, replicated metrics, stats, and statuses are compared as raw uint32
bit patterns.  The independent ordered-f32 and dense-f64 KKT oracles remain
necessary; agreement with the control is not correctness evidence by itself.

## Fail-closed correctness contract

An arm is capture-ready only after all of the following pass:

1. All 105 PEs report completion `2`, the correct rank and row length, one
   common nonzero final phase, RHS statuses `0,0`, and Q status `0`.
2. `path_audit`, trace count, active-mask sequence, unused-zero slots, and
   timestamp capacity satisfy this ABI; there is no overflow or wrong-path
   completion.
3. All scientific and trace f32 values are finite.  Every inactive `p` owner
   word is exact `+0.0`.
4. Each traced `Ap` agrees with an independent ordered-f32 SpMV of its traced
   owner `p`; final `fresh_r_local` agrees with an independent `b-Hx`.
5. The independently reconstructed final squared residuals do not exceed
   `(atol + rtol*||b||_2)^2` for either RHS.
6. Returned `q` agrees with `s-lambda*t`, and independent neutrality error is
   at most `2e-5 e`.
7. Maximum charge errors versus the f32-rounded KKT solution and LAMMPS source
   are each at most `1e-4 e`; stationarity infinity norm is at most
   `5e-4 eV/e`; scaled KKT backward error is at most `5e-6`; energy error is
   at most `2e-4 eV`; and dipole error is at most `5e-4 e Angstrom`.
8. The same-image control reproduces the frozen M1 scientific path, including
   `stats = [43,41,43,0,0,0,6,7]`.  Within each pair, exact and control have
   identical updates, stopping decisions, refresh/restart decisions, traces,
   final state, and chemistry result.

Status, stats, metrics, path audit, and trace metadata are checked before the
host interprets `x`, `q`, or timings.  A child invocation may emit only a
lossless capture-ready artifact.  A separate aggregate process reloads all
captures with pickle disabled and repeats the shape, dtype, status, path,
trace, oracle, chemistry, timing, and provenance gates before it may emit the
sole publication-level `status=passed` result.

### Bitwise and exceptional-value interpretation

Every active `p_trace` owner word is scanned by raw bits before the
control/exact comparison.  Nonfinite state is a hard failure even if both arms
fail identically.  If no active `-0.0` occurs, finite control and exact
scientific arrays and traces must be uint32-bitwise identical; a tolerance
fallback is not permitted for a finite nonzero mismatch.

An active `-0.0` must be reported rather than normalized silently.  The exact
`mov32` route preserves its bits, while adding one owner value to zero-filled
lanes is not an arbitrary-bit allgather and may canonicalize its sign.  A
secondary comparison may canonicalize only `+0.0/-0.0`, but such an outcome is
classified as numerical value equivalence, not bitwise replacement.  NaNs,
infinities, NaN payloads, and arbitrary bit patterns are outside Gate C.

## Timing contract

Each child executes the frozen sequence:

1. H2D the common sparse rows, RHSs, and source-zero predictors.
2. `enable_timer()`, `sync()`, and `reference_timestamps()`.
3. Invoke exactly one of `solve_control(128,1e-5,1e-7,0)` or
   `solve_exact(128,1e-5,1e-7,0)`.
4. D2H and validate status, path, trace metadata, and replicated audit state
   before copying and interpreting the scientific payload and timestamps.

The primary metric is the reference-corrected cross-PE whole-solve envelope.
It includes device validation, initialization, all updates and reliable
refreshes, the mandatory final residual, Q reconstruction, and device charge
validation.  It excludes H2D/D2H, timestamp-reference and synchronization
launches, compilation, simulator startup/shutdown, and host validation.

For gather event `k`, the nested metric is the cross-PE envelope from the
earliest corrected start to the latest corrected end.  Every event must have a
positive duration, lie within the whole-solve interval on every PE, and occur
in order without overlap.  Report all 43 event envelopes, their sum and
minimum/median/maximum, the complete-solve envelope, and exact-minus-control
deltas and ratios.  The sum of nested envelopes is not a network-only time;
it includes the implemented task schedule and completion behavior.

The Gate B observation gives a pre-run planning prediction of about
`43*974 = 41,882` additional nested-gather cycles, or `43*985 = 42,355`
additional whole-update-equivalent cycles.  Neither value nor its sign is an
acceptance criterion.  A correct repeatable slowdown is a successful negative
performance result.  Historical M1's 1,185,126 cycles and process-level
`sim_stats.json` cycle counts are diagnostics, never the matched denominator.

## Four-invocation publication protocol

One publication record requires two matched pairs and four fresh
`cs_python` invocations from one compiled tree.  Run order is counterbalanced:

```text
pair A: pair-a-control, then pair-a-exact
pair B: pair-b-exact,   then pair-b-control
```

Every invocation receives identical input bytes and H2D order and owns a
fresh, initially empty artifact directory.  Pair membership is encoded by the
invocation ID, not by a container-local PID.  Within an arm, both replications
must have identical scientific and trace manifests and identical corrected
timings.  Within each pair, control and exact must be bitwise identical under
the exceptional-value rules above.  These are deterministic reproducibility
replications, not statistically independent trials or a timing distribution.

The aggregate record pins and recomputes the scientific, build, and runtime
provenance available before it closes:

- chemistry payload, source evidence, frame, and every uploaded input buffer;
- layout, PE, runner, wrapper, ABI, preprocessor, oracle, and vendored
  allreduce sources;
- SDK artifact digest, compiler output, and complete compiled-tree digest;
- child captures, `simconfig.json`, `sim.log`, and `sim_stats.json` for every
  invocation.

After `aggregate.log` closes, the wrapper writes `ARTIFACTS.sha256` over every
other regular file in the completed results tree and immediately verifies it
with `sha256sum --check --strict`.  That final manifest therefore pins the
compile/SDK/child/aggregate logs, child JSON records and captures, simulator
artifacts, and aggregate `result.json`; the SHA-256 of `ARTIFACTS.sha256` is the
publication-bundle root.  The manifest excludes only itself.

The wrapper refuses pre-existing build, result, and child-artifact paths.
Scientific output is not accepted if any invariant provenance field differs
across the four invocations.

## Source-counted traffic model

For the frozen identical 43-update path, the control has 52 packed 210-lane
vector collectives and 643 scalar lanes.  The vendored route carries each
payload lane across 1,154 links:

```text
control = (52*210 + 643) * 1,154
        = 13,343,702 payload word-hops.
```

Gate C replaces only the 43 `p` gathers.  The nine `x` gathers and all scalar
collectives remain unchanged:

```text
exact p exchange = 43 * (2*105*(105-1))
                 = 939,120

unchanged        = (9*210 + 643) * 1,154
                 = 2,923,082

exact total      = 3,862,202 payload word-hops
saved            = 9,481,500 payload word-hops
reduction        = 71.055993306805%.
```

The existing 1,877,702-word-hop model replaces all 52 vector collectives and
does not describe this p-only gate.  If either arm follows a different update
or refresh path, traffic must be recomputed from its observed counters and the
whole-solve timing cannot be interpreted as an isolated same-work exchange
comparison.

These are source/topology-derived payload-link traversals.  They exclude
headers, routing/control wavelets, completion, queueing, backpressure, task
activations, arithmetic, and teardown.  They are not measured bytes, network
bandwidth, energy, or a sufficient latency model.

## Result classification and claim boundary

- If all correctness and path gates pass, a faster exact arm is a fixed-input
  Fabric Simulator speedup and a slower exact arm is a valid negative result.
- If both arms converge but updates, masks, or refreshes differ, Gate C shows
  functional behavior but not an isolated exchange-latency comparison.
- If equality holds only after signed-zero canonicalization, the claim is
  numerical value equivalence, not bitwise equivalence.
- Any nonfinite state, breakdown status, chemistry-gate failure, trace/path
  failure, or finite-nonzero mismatch fails Gate C.

A passing Gate C establishes only that, for CHO105 frame 0 at this tolerance
and fixed 15x7 mapping, the implemented exact `gather_p` route preserves the
audited full solve while changing modeled payload traffic and Fabric Simulator
cycles.  It is not physical WSE-3 performance, wall-clock latency,
throughput, power, or energy; not a trajectory, scaling, or chemically
distinct-system result; and not a network-only, diameter-only, or
arbitrary-bit communication claim.
