# Validated macro-stage profiling

Completed on 9 September 2026. All eight simulator captures passed the unchanged
scientific checks, exact same-geometry non-timing parity, deterministic-repeat
checks and all five predeclared instrumentation gates. The primary analysis and
an independent raw-evidence checker both passed. Assessment: **share with caveats**.

This is a measurement result. It introduces no solver optimization or new
communication method.

## Experiment and scope

CHO105 frame zero, identity ownership, two FP32 PCG right-hand sides, total
charge zero, rtol 5e-6, atol 1e-7, 128-update limit and refresh interval eight.
Both geometries take 46 updates with the same accepted stopping path. R1 assigns
one row to each of 105 PEs on a 15-by-7 rectangle. R3 assigns three consecutive
rows to each of 35 PEs on a 7-by-5 rectangle. The 210-word full-vector ADD-AllReduce
gather and numerical operations are unchanged.

Four fresh builds provide profiling-OFF and profiling-ON controls for each
geometry. The capture order is R1 OFF, R3 OFF, R3 ON, R1 ON, R1 ON, R3 ON, R3 OFF,
R1 OFF. Both repetitions of every arm have identical normalized timing and
profile data. These simulator repeats test determinism; they do not estimate a
statistical timing distribution.

## Whole-solve duration

| Geometry | Historical control | New OFF | New ON | ON/OFF overhead |
| --- | ---: | ---: | ---: | ---: |
| R1 | 832,521 | 832,521 | 837,863 | 0.642% |
| R3 | 988,488 | 988,499 | 993,660 | 0.522% |

Values are synchronized whole-solve envelope cycles in the Fabric Simulator.
New OFF differs from its historical control by 0 cycles for R1 and 11 cycles
(0.001113%) for R3. R3 is 18.736% slower than R1 in the new OFF comparison and
18.595% slower with profiling ON. The change in this comparison is 0.141
percentage points.

The fixed acceptance limits are 1% for OFF versus historical control, 5% for ON
versus OFF, and two percentage points for the cross-geometry slowdown shift.
All pass. Low whole-run overhead supports the use of these instrumented
profiles; it does not bound every individual region's measurement error.

## Where local time is spent

The timestamps partition every PE's local solve duration into 101 positive,
non-overlapping intervals. Six named stages cover the entire local duration.
The existing 46 P-gather intervals are nested inside the P-update stage. The
table splits that stage into the gather and its same-PE, same-capture remainder.

| Region | R1 mean cycles/PE | R3 mean cycles/PE |
| --- | ---: | ---: |
| Setup and input checks | 5,017.02 | 10,244.77 |
| Initial x stage | 10,543 | 13,692 |
| P gather, 46 calls | 271,446 | 154,652 |
| Remaining P-update work | 299,227 | 558,743 |
| Residual-refresh x stages, 7 calls | 69,909 | 94,381 |
| Direction-update stages, 45 calls | 169,771 | 147,237 |
| Final x and charge checks | 11,930 | 14,701 |
| Sum: mean PE-local duration | 837,843.02 | 993,650.77 |

These additive local means have a different definition from the synchronized
whole-solve envelope above. They are never formed by summing maxima across PEs.
Exact numerators, denominators and values are in figures-v1/chart_data.json.

The P-gather interval falls by 116,794 cycles/PE in R3. The remainder of the
P-update stage increases by 259,516 cycles/PE. Consequently, the full P-update
stage increases by 142,722 cycles/PE and accounts for the largest observed
stage-level increase. Direction-update stages become 22,534 cycles/PE shorter.
The final matched local-SpMV campaign is needed to distinguish the local SpMV
intervals from the other work in each geometry.

## Interpretation limits

- Macro stages contain arithmetic, collective waiting, callback/control work,
  validation, trace recording and instrumentation. The P-update remainder is
  not pure arithmetic. The P-gather interval is not pure network latency.
- Fractions of ON local time are not fractions of the OFF or historical control
  envelope. No fixed timer-cost correction is subtracted.
- The results locate elapsed time. They do not reconstruct a causal critical
  path or prove which optimization would improve end-to-end performance.
- R1 versus R3 changes PE count, ownership grouping and collective geometry
  together. It does not isolate one of these changes.
- The evidence covers one 105-atom frame and two simulator configurations.
  It supports no larger-system, physical-hardware or general QEq speedup claim.
- The earlier R3 unroll-two optimization is outside this profiling campaign.

The source path includes 55 vector collectives, 55 dual-RHS local SpMVs and 193
scalar collectives for this accepted stopping path. Macro profiling does not
measure each scalar operation separately. These counts are source/path facts,
not measured cost fractions.

## Evidence and reproducibility

- Frozen package: package-v1/ and package-v1.tar.gz; 667 manifest-bound files.
- Package archive SHA-256:
  345ec2389b702b0d1a3ce3ef3c6c4e8e7130c8d9c81391573fd065bf40fe234e.
- Package manifest SHA-256:
  4354f9209c34cb56958abee5ccea7bb3376fe96b4ea59e9a3ff5c2fecc268f1f.
- Retrieved evidence: evidence-v1/, 535 manifest-verified files; archive SHA-256
  20fbf69ff85362f81ce5c66bf8ed5023a39ec4e8533ab47bf8a6aa0be4d79a7a.
- Primary result: analysis-v1/analysis.json; SHA-256
  9aeea5630945915a78e0e80361d53bc3bc42b5d4d15abdce240bba6998e9d5fd.
- Independent result: analysis-v1/independent-recheck-v1.json; SHA-256
  04ee07ab9684a6603392434bcf0e8aa7326e46ccf0da40f0121e3fcc2597d476.
- Offline qualification: 86 tests and 17 bound source/generated files.
- The independent checker has 44 local self-checks and verifies raw clocks,
  interval partition, parent-field parity, evidence bindings and exact integer
  acceptance gates. Chemistry and ELF checks remain the primary analyzer's role.

Run the unchanged packaged primary analyzer with Python 3.11:

```text
python -B package-v1/analyze.py --evidence evidence-v1 --output <fresh-analysis-directory>
python -B recheck_independent.py --package package-v1 --evidence evidence-v1 --analysis <fresh-analysis-directory>/analysis.json --output <fresh-check-file>
```

An initial local primary-analysis invocation under bundled Python 3.12 failed
the exact comparison of derived floating-point profile dictionaries. Python
3.12 changed built-in float summation behavior. Inspection found 66 last-bit
aggregate differences, with no raw clock, integer, structural or scientific
data discrepancy. The largest mean-share difference was approximately
1.57e-13 percentage points. The unchanged packaged analyzer under local Python
3.11.7 reproduced all eight remote dictionaries exactly and passed. The
independent checker then passed under Python 3.12.14 with its pre-existing
floating-point comparison policy. No evidence, threshold, packaged source or
remote execution was changed or retried to resolve this local runtime issue.

## Figures

figures-v1/whole_duration.png and .svg show the matched whole-run controls.
figures-v1/macro_regions.png and .svg show additive mean local stage costs.
Both PNGs were visually inspected after rendering: labels, units, source notes,
zero-based axes and non-color distinctions are readable without clipping.
CHART_CONTRACT.md and INTERPRETATION_GUIDE.md describe the figure contracts and
timestamp boundaries. The original report and presentation files are unchanged.
