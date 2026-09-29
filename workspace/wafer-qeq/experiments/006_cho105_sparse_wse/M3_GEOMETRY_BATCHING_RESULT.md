# M3 Gate E-A reciprocal-geometry batching result

Status: **passed and sealed**

## Primary result

All six preregistered nondegenerate CHO105 rectangles passed compile/resource
audit, 18 timer-free C/S/B qualification invocations, all 54 retained timed
invocations, within-geometry bitwise scientific parity, independent chemistry
checks, deterministic timing, and provenance verification.

The preregistered endpoint was:

```text
d_r     = median_b[(G_B-G_S)/K_r]
D_worst = max_r d_r
support iff D_worst < 0
```

The result was:

```text
D_worst = -335 cycles per implemented gather
worst geometry = R2, 35x3
outcome = supported_all_six_geometries
```

Thus batched exact planar transfer reduced corrected gather cycles relative to
split exact transfer in every one of the six preregistered rectangles.

## Per-geometry results

Negative percentages mean batched was faster than split. Positive `B-C`
values mean batched remained slower than the SDK allreduce control.

| ID | Rectangle | K | `(B-S)/K`, cycles | Gather B vs S | Full solve B vs S | Gather B-C, cycles | Solve B-C, cycles | Exact traffic reduction vs C |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| R1 | 3x35 | 51 | -7465.941 | -37.231% | -16.374% | +130104 | +125766 | 74.813% |
| R2 | 35x3 | 51 | -335.000 | -3.205% | -0.947% | +3417 | +2550 | 74.813% |
| R3 | 5x21 | 51 | -4417.000 | -34.813% | -12.597% | +66504 | +66351 | 72.912% |
| R4 | 21x5 | 51 | -737.000 | -9.379% | -2.528% | +7854 | +1326 | 72.912% |
| R5 | 7x15 | 51 | -3113.902 | -31.778% | -9.968% | +38306 | +38097 | 71.817% |
| R6 | 15x7 | 50 | -1201.000 | -16.318% | -4.359% | +11250 | +9150 | 72.757% |

The split and batched exact arms had identical source-counted payload
word-hops within every geometry. Exact-arm payload was 71.817–74.813% below
the corresponding control model, but batched remained slower than control on
every geometry. This demonstrates that source-counted payload traffic alone is
not an implemented-path latency model.

## Reciprocal orientations

The preregistered descriptive tall-minus-wide contrasts were:

| Pair | Contrast, cycles per implemented gather |
|---|---:|
| 3x35 minus 35x3 | -7130.941 |
| 5x21 minus 21x5 | -3680.000 |
| 7x15 minus 15x7 | -1912.902 |

All three tall layouts obtained a larger batching benefit than the reciprocal
wide layout. These are finite descriptive contrasts, not pure orientation
coefficients: reduction association, solver path, routes, message extents, and
scheduling co-vary.

## Evidence

Canonical archive:

```text
evidence/gate-e/campaign-v4/
  m3-geometry-batching-campaign-v4-final-a13b264c1878.tar.gz
SHA-256:
  d0f4f741c5fe6071ff7b55e1bd2544248d423a0fcc95976aa755a9e4839e297f
```

The authoritative machine-readable result is archive member:

```text
m3-geometry-batching-campaign-v4/result.json
```

The campaign result, all six geometry results, all six geometry verification
records, the complete retained ledger, compile/runtime evidence, and a full
artifact manifest are inside the archive.

## Post-run validator correction

After the retained campaign and six per-geometry verifications completed, the
original campaign combiner stopped on two deterministic compile-provenance
expectation defects. The correction required decimal-string compiler
parameters and the recorded repository-relative layout path.

The correction did not modify or rerun raw captures, timings, scientific
arrays, compiler output, per-geometry results, the hypothesis, endpoint, or
support rule. It is disclosed in:

```text
post_run_corrections/m3_geometry_batching_campaign_v4/
  validator_correction.json
SHA-256:
  f6aa1f1fab53f0e78a9ca1427e583bdfe92b2e74442e9acebdf8045a4a7d67a8
```

## Claim boundary

This is finite CHO105 frame-zero evidence over six factor rectangles on the
SDK 2.10 WSE-3 Fabric Simulator. It is not:

- physical WSE-3 latency, throughput, variability, power, or energy;
- system-size, trajectory, chemistry-family, full-wafer, or asymptotic scaling;
- a claim that batched exact transfer beats the SDK control; or
- a pure task, packet, route, DSR, bandwidth, or latency coefficient.
