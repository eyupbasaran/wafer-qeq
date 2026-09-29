# M3 Gate D result: planar dual-RHS transfer batching

## Technical summary

Gate D passed its frozen correctness, chemistry, provenance, and deterministic-
timing protocol. On CHO105 frame 0 in one fixed 15x7 WSE-3 **Fabric
Simulator** image, batching each direction's separate 15-word `S` and 15-word
`T` exact transfers into one planar 30-word `S`-then-`T` transfer reduced the
preregistered primary endpoint by **51,643 corrected cycles** relative to the
split exact arm: 264,837 versus 316,480 cycles for the sum of all 43
`gather_p` envelopes, a **16.317935% reduction** using split as the denominator.

The preregistered full-solve secondary endpoint also improved by **53,922
cycles**, from 1,258,006 to 1,204,084, a **4.286307% reduction**. The batched
exact arm nevertheless remained slower than the same-image ADD-allreduce
control by 9,675 gather-sum cycles and 7,869 full-solve cycles. The
predeclared outcome is therefore **`batching_helps_exact_deficit_remains`**.

This is a corrected device-timestamp result from the Fabric Simulator, not a
physical WSE-3 speedup or a host-wall-clock result.

## Batching removes most of the matched split-arm deficit

The preregistered primary endpoint was
`median_r(G[B,r] - G[S,r])`, where `G` is the sum of the 43 corrected nested
`gather_p` envelopes in one invocation. The complete-solve secondary was
`median_r(F[B,r] - F[S,r])`.

| Corrected Fabric Simulator endpoint | Control `C` | Split exact `S` | Batched exact `B` | `B-S` | `B-C` | `S-C` |
|---|---:|---:|---:|---:|---:|---:|
| sum of 43 `gather_p` envelopes (primary) | 255,162 | 316,480 | 264,837 | -51,643 | +9,675 | +61,318 |
| complete full-solve envelope (secondary) | 1,196,215 | 1,258,006 | 1,204,084 | -53,922 | +7,869 | +61,791 |

Relative to split, batching reduced the gather sum by 16.317935% and the full
solve by 4.286307%. Relative to the matched control, batched remained 3.791709%
slower at the gather-sum endpoint and 0.657825% slower at the full-solve
endpoint. Batching descriptively recovered 84.221599% of the split-minus-
control gather deficit and 87.265136% of the full-solve deficit. Those
recovered fractions are not an additive causal decomposition.

Every one of the 43 events was 5,934 cycles in control, 7,360 in split, and
6,159 in batched. Thus every event had the same `B-S` difference of -1,201
cycles. The 43 events are a retained consistency vector, not 43 independent
statistical samples.

## Frozen three-arm experiment and balanced order

All arms coexisted in one compiled image and differed only as frozen in the
[Gate D preregistration](M3_DUAL_RHS_BATCHING_ABI.md):

- `C` / control: SDK 2.10 zero-filled 210-lane f32 ADD-allreduce.
- `S` / split exact: the accepted 2-D `mov32` exchange with separate 15-word
  `S` and `T` vertical transfers.
- `B` / batched exact: the same exchange with one planar extent-30
  `S`-then-`T` vertical transfer.

The retained cohort used nine fresh `cs_python` invocations, three per arm, in
the preregistered balanced Latin order:

```text
block A: C, S, B
block B: S, B, C
block C: B, C, S
```

The experiment used CHO105 frame zero (`H60/C25/O20`), `N=105`, a 15x7
rectangle, at most 128 updates, replacement interval 8, f32 `rtol=1e-5`, f32
`atol=1e-7`, and total charge zero. It required exactly 43 `gather_p` calls,
stats `[43,41,43,0,0,0,6,7]`, active mask `3` for the first 41 gathers, and
active mask `2` for the last two.

## All replications were cycle-identical

The Fabric Simulator produced identical corrected values in every replication:

| Endpoint and arm | Block A | Block B | Block C | median | min | max |
|---|---:|---:|---:|---:|---:|---:|
| gather sum, control | 255,162 | 255,162 | 255,162 | 255,162 | 255,162 | 255,162 |
| gather sum, split | 316,480 | 316,480 | 316,480 | 316,480 | 316,480 | 316,480 |
| gather sum, batched | 264,837 | 264,837 | 264,837 | 264,837 | 264,837 | 264,837 |
| full solve, control | 1,196,215 | 1,196,215 | 1,196,215 | 1,196,215 | 1,196,215 | 1,196,215 |
| full solve, split | 1,258,006 | 1,258,006 | 1,258,006 | 1,258,006 | 1,258,006 | 1,258,006 |
| full solve, batched | 1,204,084 | 1,204,084 | 1,204,084 | 1,204,084 | 1,204,084 | 1,204,084 |

These replications are a deterministic drift and provenance gate, not samples
from a physical-hardware population. No p-value or confidence interval is
defined. Concurrent host work can affect simulator wall-clock throughput, but
host elapsed time and process-level `sim_stats.json` cycles do not enter either
Gate D endpoint.

## The scientific path and chemistry passed fail-closed gates

All three arm pairs were uint32-bitwise identical in all three blocks for
`x`, `r`, `z`, `p`, `Ap`, `fresh_r`, `q`, diagnostics, metrics, stats, status
semantics, `p_trace`, `ap_trace`, and `active_trace`. Deliberately different
path-audit fields and raw absolute timestamps were excluded. There was no
first mismatch.

Every invocation produced exactly 43 traced gathers. The independent ordered-
f32 ELL reconstruction gave maximum traced `Ap` error zero; unused records
were raw zero; every nested interval was ordered, nonoverlapping, and contained
inside its whole solve. All arm-specific path audits reached their required
terminal states. The active-value raw-bit scan found no `-0.0`, so strict
uint32-bitwise parity applied without a signed-zero fallback. Metrics, stats,
and final phase reproduced the frozen M1 record bitwise.

Agreement between arms was not used as a substitute for chemistry validation.
Every retained capture passed the independent gates:

| Chemistry diagnostic | Observed | Acceptance ceiling |
|---|---:|---:|
| fresh residual squared, RHS `s` | 3.8278904e-7 | 4.0051864e-7 |
| fresh residual squared, RHS `t` | 9.2095291e-9 | 1.0520504e-8 |
| neutrality error (e) | 1.4193356e-6 | 2e-5 |
| max charge error vs f32-rounded KKT (e) | 7.6740377e-5 | 1e-4 |
| max charge error vs source (e) | 7.6885079e-5 | 1e-4 |
| stationarity infinity norm (eV/e) | 2.0954689e-4 | 5e-4 |
| scaled KKT backward error | 3.8728694e-6 | 5e-6 |
| energy error vs rounded KKT (eV) | 9.0545562e-6 | 2e-4 |
| dipole error vs rounded KKT (e Angstrom) | 4.2757929e-4 | 5e-4 |

Charge RMSE versus the f32-rounded KKT solution was `2.1040682e-5 e`.
Maximum absolute errors versus the independent ordered-f32 host solve were
`4.4330955e-7` for `x` and `7.0035458e-7 e` for `q`.

## Split versus batched is a fixed-traffic schedule ablation

The valid causal comparison is `S` versus `B`. Both exact arms preserved the
same planar layout, all 210 input and output bits and locations, source and
destination address order, `S`-then-`T` wire order, physical routes,
direction order, stage barriers, 20-stage dependency depth, completion point,
and source-counted payload word-hops.

| Frozen structural quantity per complete exact exchange | Split `S` | Batched `B` |
|---|---:|---:|
| horizontal transmit launches | 1,470 at 2 words | 1,470 at 2 words |
| vertical transmit launches | 1,260 at 15 words | 630 at 30 words |
| total transmit launches | 2,730 | 2,100 |
| dependent stages | 20 | 20 |
| state-machine task executions per PE | 164 | 140 |
| source-counted payload word-hops | 21,840 | 21,840 |

For the frozen full solve, both exact arms have the same modeled payload:
3,862,202 source-counted f32 word-hops, versus 13,343,702 for control, a
71.055993% reduction. These are topology/source counts, not measured bytes or
network latency.

The intervention changes the DSD-transfer boundary, memory-DSD shape,
fabric-DSD extent, DSR setup frequency, message/completion count, task
re-entry count, and within-stage scheduling together. Therefore the observed
cycle reduction belongs to the complete **planar dual-RHS DSD-transfer-
batching package**. It is not a measured pure task, packet, header, DSR,
memory, completion, bandwidth, diameter, or traffic-to-latency coefficient.

## Reproducibility and sealed evidence

- Compact publication record:
  [M3_DUAL_RHS_BATCHING_RESULT.json](M3_DUAL_RHS_BATCHING_RESULT.json), SHA-256
  `e69340341d7de9ca72b1f41470acc9bf110204a0c75e748f9eab7666acb932a6`.
- Passing sealed aggregate:
  [result.json](../../evidence/gate-d/m3-dual-rhs-batching-gated-20260720a/result.json),
  SHA-256 `e0d51a309fff35df9290edefc50dd848b875a5cd83b1845cf09949448dcaddfe`.
- Sealed artifact manifest:
  [ARTIFACTS.sha256](../../evidence/gate-d/m3-dual-rhs-batching-gated-20260720a/ARTIFACTS.sha256),
  SHA-256 `285280e1e2f4d94c0a0f964622942bab9c7077c59f221a2615e1d547e352cffe`.
  All 98 listed entries reverified locally with zero failures; the copied
  bundle has 99 files including the manifest.
- Frozen ABI / layout / PE / runner / wrapper SHA-256 values:
  `9b41f68bba47adc154b10f6d2b5bb8c8cffe89aeb3d1e4fb18f25672429ef6c3`,
  `1607eb96d5e3a0127b431ae238af0ddaac28cc1428d1e6645c4c65f95be5a8e5`,
  `9b4340bcfec1b0a8721bdc814ca5153dc9528533d914c2e54e4579eef205a8d8`,
  `e7a0b5202082b9c2fff02b0a67642d88bbffc41d6626bb5c23d7fb16d961dbc7`,
  and `a4ecd911ed6ff45c1a968980927ea29c43031f6434e8ed2911523a679a9f5059`.
- Materialized compiled tree / compiler `out.json`:
  `bb868a7250c083af137ca3d9588dc9415b1290d6708d9ad449634d818331c88e`
  and `21cf3f7ff8e83c2e8919d45d30f649ce8599604b40672da49fdb1ca020016795`.
- SDK 2.10 SIF:
  `4700f1f4544e0e30b7751840394c517b18ceaf6f35847790ac0bf46f0bfa6b6a`.
- All nine invocations used `simconfig.json` SHA-256
  `ac8861b1a0ab97042fb33484d83a4d3ef124877e9bef550a89a5efe1f6da2be3`.

The compact JSON additionally pins all nine retained capture hashes, the
pre-run manifest roots, and the aggregate, independent-result-verifier, and
preflight log hashes.

## Claim boundary

This result establishes one narrow statement: for finite CHO105 frame-zero
data, the frozen solver settings, and this fixed 15x7 WSE-3 Fabric Simulator
image, combining each direction's split 15-word `S` and 15-word `T` exact
transfers into one planar 30-word `S`-then-`T` transfer reduced the corrected
sum of 43 `gather_p` envelopes and the corrected complete-solve envelope while
preserving the audited PCG/QEq path and final chemistry. The split and batched
arms held planar placement, payload address and word order, physical routes,
20 dependent stages, and source-counted payload word-hops fixed.

It does **not** establish physical WSE-3 latency, throughput, power, energy,
or wall-clock performance; behavior for another frame, chemistry system,
system size, rectangle, or tolerance; trajectory performance; scaling or a
crossover point; arbitrary-bit equivalence of the f32 ADD control; or a pure
mechanism coefficient. A physical-system claim requires a separately frozen
hardware experiment, and any scaling claim requires a new preregistered
scaling gate.
