# Validation record: current-host BiCGStab runs

## Verdict

Both prepared f32 BiCGStab cases compiled and ran successfully on the Cerebras
SDK 2.10.0 WSE-3 fabric simulator on July 20, 2026. Both converged at iteration
6 under the implementation's exact stopping rule, emitted `SUCCESS!`, exited
zero, and passed an independent raw-log validator locally and remotely.

## Provenance

- Public endpoint used: `13.60.206.210`
- Remote user: `ubuntu`
- Hostname observed over SSH: `ip-172-31-47-234`
- Setup time: `2026-07-20T09:29:30+00:00`
- Validation capture time: `2026-07-20T09:46:44+00:00`
- SDK image: `sdk-cbcore-2.10.0-sdk-202604101435-4586d3f0d8.sif`
- Architecture and arithmetic: WSE-3 simulator, f32
- Driver: official `benchmarks/bicgstab/run.py`
- Remote experiment root:
  `/home/ubuntu/cerebras-lab/experiments/007_official_bicgstab_f32`

## Validated results

| Metric | `square_5x5_z5` | `rectangle_4x6_z8` |
|---|---:|---:|
| Run ID | `20260720T093009Z` | `20260720T093031Z` |
| PE rectangle | 5 x 5 | 4 x 6 |
| PEs | 25 | 24 |
| Local z length | 5 | 8 |
| Matrix shape | 125 x 125 | 192 x 192 |
| Nonzeros | 725 | 1,136 |
| Condition number | 7.939842224 | 8.678956985 |
| Maximum iterations | 20 | 20 |
| Completed iterations | 6 | 6 |
| `tol^2` | 0.6588750424 | 2.377759859 |
| Iteration-5 `xi` | 2.778257370 | 14.386563301 |
| Final `xi` | 0.280983359 | 1.127769947 |
| Recursive `sqrt(xi)` | 0.530078634 | 1.061965135 |
| Recursive relative L2 residual | 6.5303848e-4 | 6.8869394e-4 |
| Recomputed L-infinity residual | 0.133586884 | 0.317873001 |
| Relative backward error | 1.4200453e-4 | 2.3441850e-4 |
| Host/WSE solution discrepancy L-infinity | 7.6293945e-6 | 1.5258789e-5 |
| Timed device cycles | 69,223 | 77,222 |
| Device runtime | 81.4388235 us | 90.8494118 us |
| End-to-end wall time | 22.010625 s | 22.934508 s |
| Process exit / SDK marker | 0 / `SUCCESS!` | 0 / `SUCCESS!` |

Iteration 5 is above `tol^2` in both cases, while iteration 6 is below it.
Therefore the six-iteration result follows the stopping rule exactly rather
than merely falling below the threshold at some earlier unreported point.

## Validation gates

The reusable `validate_results.py` program checks:

1. configured cases match run metadata and recorded commands;
2. the matrix order equals `height * width * zDim`;
3. compilation and SDK success markers are present exactly as expected;
4. process exit codes are zero and no NaN/infinity values occur;
5. device iteration indices are contiguous and agree with the reported count;
6. final `xi <= tol^2` and `sqrt(xi)` matches the recursive residual print;
7. residual, backward-error, discrepancy, cycle, device-time, and wall-time
   values are finite and nonnegative;
8. device cycles and microseconds agree at 850 MHz; and
9. every summary CSV field agrees with the corresponding raw evidence.

The validator reported:

```text
rectangle_4x6_z8: converged in 6 iterations; xi=1.12776995; relative_recursive_L2=0.000688693942; backward_error=0.000234418505; device_us=90.8494118; wall_s=22.934508
square_5x5_z5: converged in 6 iterations; xi=0.280983359; relative_recursive_L2=0.000653038478; backward_error=0.00014200453; device_us=81.4388235; wall_s=22.010625
Validated 2 run(s) across 2 configured cases.
```

## Integrity hashes

Remote and locally retrieved copies produced identical SHA-256 values:

| Record | SHA-256 |
|---|---|
| `setup-manifest.txt` | `11112e6ba1945c2470ae67c6dff43b7d351ea0b8f64cd884a734069e64341b44` |
| `results/summary.csv` | `88bc42d8dda46eb7d6b72c90c5ead15db7d23a86b2e456bb0fb20bb0b2f64fb8` |
| square raw `run.log` | `9cf73b79c89514fb09293b896ea014e18dc28f52cca7af8645428b5ce72cb05c` |
| rectangle raw `run.log` | `1e3470b030f9566aa19fc50dc9e714836ea8ef7cb205564a9055f44ecd3149e3` |
| compact evidence archive | `b0cdbbc4533affa6bd796b3a700d9b5853c0252aca0958f5be0166fa2a336872` |

## Evidence retention

The extracted compact record is in
`fresh-results-13.60.206.210-20260720/`. It contains the raw logs, commands,
metadata, setup manifest, summaries, compiled ELF files, and simulator
configuration/statistics. The compressed archive is retained beside it.

Only `simfab_traces/stream0` was omitted from the local compact record because
the two files total approximately 1.5 GB. They remain intact under the remote
result directories.

## Interpretation boundaries

- The 4-by-6 success is runtime evidence that independent width and height are
  accepted by the full-rectangle collective implementation.
- The generated matrices are SPD. These runs validate BiCGStab execution and
  topology, not genuinely nonsymmetric-matrix behavior.
- Device cycles/runtime cover the timed solver region. Wall time covers a much
  broader host workflow and should not be compared as though it were kernel
  time.
