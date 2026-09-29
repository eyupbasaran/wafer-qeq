# Accepted CHO pair and development cohort

23 September 2026. Saved evidence only; no physical-wafer claim.

## Complete simulator pair

Both complete CHO105 frame0 runs passed the same independent represented-system
gates. ABI5 is the repeated-projection constrained solver; ABI6 uses the known
residual-update constrained recurrence. Matrix/gather code, input, mapping and
timing boundaries are matched. This compares two implementations of known
methods; it does not demonstrate a new CG algorithm.

| Measured quantity | ABI5 | ABI6 |
|---|---:|---:|
| Root resident interval, cycles | 3,742,514 | 3,267,531 |
| Completed updates | 49 | 49 |
| Accurate checkpoints | 4 | 4 |
| H products | 53 | 53 |
| Actual pilot SUM calls | 580 | 298 |
| Independent relative projected residual | 4.5727727e-7 | 4.6048865e-7 |
| Maximum charge error | 6.1774188e-7 | 5.9538337e-7 |
| Scaled neutrality error | 9.7856126e-10 | 2.2180723e-8 |

The cycle reduction is 12.691549%, or an ABI5/ABI6 ratio of1.1453645.
One instrumented pair supports this descriptive observation only. The clock
includes startup collectives and resident solution work; it excludes earlier
local initialization, host load/transfers, final print and command-stream unblock.
No uninstrumented, statistical-repeatability or hardware speedup is established.
The comparison audit retains `timing_benchmark_qualified=false`.

Optional QFP accounting is kept in its own clock domain. Summed H
launch-to-callback spans are2,697,385 and2,697,279 cycles; the remaining spans
are1,045,130 and570,252. This supports locating the difference outside the H
applications. It does not isolate pure collective latency from vector work,
checks, instrumentation or callback overhead. Actual pilot SUM counts exclude
the H operator's own collectives; they are not total collective counts.

Canonical records under `row_owned_1d_baseline_v1/cho105_full_v1`:

- `abi5-native-final-audit-v3/result.json`, SHA
  `e8045b3af1c39b478263adc51dcd539b09e18a897d548af7cccacf2eaba1eaaf`.
- `abi6-native-final-audit-v3/result.json`, SHA
  `904b4c0e7d7e62b7cfa20374dd9a7abeb6de6579647de9f5716ef2ce72cd59cc`.
- `matched_timing_v1/result-v1.json`, SHA
  `6d69cfca9d2f4988da10739cd28580552fc6389cd3c58dc0a282bd58fda6fd6d`.

ABI6 runtime receipt is
`60f2f4cfa1528b6e5bd2cadd04046304b94e1dc3f84e64a8cbb59c83a6e433ca`.
All121 files were retrieved, the exact receipt acknowledged, and shutdown
cancelled. ABI5 custody is likewise closed. Neither audit claims a complete
runtime matrix-persistence or all-PE full-replica proof.

## Fixed three-frame host cohort

Frames1,7,15 and all three cold policies were frozen before any reference or
solver solve. Nine of nine passed their unchanged endpoint gates. These frames
belong to the already used16-frame trajectory; they are development checks,
not held-out chemistry, size scaling or production MD evidence.

| Frame | Strict P2 H / logical SUM values | Residual update H / logical SUM values | Auxiliary H / logical SUM values |
|---|---:|---:|---:|
| 1 | 53 / 522 | 55 / 248 | 116 / 264 |
| 7 | 55 / 542 | 55 / 248 | 114 / 260 |
| 15 | 59 / 576 | 58 / 266 | 116 / 264 |

These are host work counts, not native timings. Projected auditing replays
checkpoint arithmetic and the full source ledger conditional on saved H
products; auxiliary auditing replays every saved H product and event arithmetic.
The reduced-reduction method can require extra H products, as frame1 shows.
The sequential auxiliary H totals must not be described as the latency of a
properly paired baseline. Frame0's audited prospective pairing reduces113
useful products to60 traversals and145 mathematical SUM phases; native paired
execution remains pending.

`additional_frames_v1/plan.json` SHA:
`9f1d80ad58cace9a1cbfe4d104ca58938178d716c56b8bf7763f55c8f3ae81a0`.
Separate audit contract SHA:
`3e2a8abee0fdb53369540f604fdc93b720feeb704f17aa38607b02607afd7402`.
`additional_frames_v1/audit-result-v1.json` SHA:
`cfa944cc4f09d9bbc3db0ff830af91334ffff2b19f6f70e3cef64a646f7137ac`.

## Current decision

There is now a verified complete-solve improvement over the strict P2
implementation. Publication readiness remains unestablished. Priority is the
properly paired auxiliary baseline, method-owned warm-start falsification,
and profiling/repair of the scalar large-H bottleneck. Established numerical
methods and baseline cleanup should not be relabelled as novelty.

The1000-PE ordinary-H profiling compilation is the sole active VM compute job:
`qeq-naive-hp-subphase-compile-v3-20260923`, namespace
`/home/ubuntu/qeq-naive-hp-subphase-20260923-compile-v3`.
Detached PID28212, launch-intent SHA
`484d3aed45d791ec6733ba9b696cab8065736750b423c833506e11bbbbfed477`.
It has a1200-second compiler limit and no retry. At the last observed360s mark,
RSS was approximately7.55GB, six live processes, no terminal receipt yet.
Observe before collection; do not relaunch or overlap VM work.
