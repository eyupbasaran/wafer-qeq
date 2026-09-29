# Independent native192 timing result

The actual gate passed. The independent auditor ran once after eight synthetic audit tests passed. It did not call the driver validator, SDK, compiler or a solver.

| Epoch | Work | Reference-PE cycles |
|---|---|---:|
| 1 | Wrapper-only | 1,780 |
| 2 | Native SpMV, s | 27,490 |
| 3 | Native SpMV, t | 27,490 |
| 4 | Native SpMV, s | 27,490 |
| 5 | Native SpMV, t | 27,490 |
| 6 | Wrapper-only | 1,780 |

These are simulator root `(7,7)` release-to-completion-gather intervals, including native initialization and the row-scratch copies. All root start timestamps were 2,949. Numerical end timestamps were 30,439; wrapper-only end timestamps were 4,729. Other PEs' endpoint arrays were exactly zero. No cross-PE timestamp comparison or baseline subtraction was used.

## Numerical and repeated-call checks

All 768 scalar outputs met the exact dyadic `gamma_34` bound. Maximum absolute errors were approximately `1.74753e-5` for s and `1.26842e-5` for t; maximum error/bound ratios were `0.08044` and `0.05139`. Each of the four output arrays was bit-identical to the corresponding already-qualified uninstrumented row-scratch output. Repeated s and t arrays also had zero differing words. These bit-equality observations were reported in addition to the independent bound checks.

Every wrapper field, root endpoint, collective record, input/configuration echo, wrapper-only sentinel and matrix echo passed. The exact protocol contained 91 raw records, 81,344 32-bit staging words, 119 H2D/D2H/start receipts, six start calls and 246 orchestration-stage markers. There were no incomplete records, SDK stop errors or extra runtime output files.

## Custody and resources

- Reviewed package: 123,869 bytes, SHA-256 `c177c29d82e395f0f5b2336423ecd4126e8080c1d441aa74762a57406f6c0f88`.
- All 18 packaged payload files, including the exact 13-file source closure and original matrix/vector bundle, matched their prospective identities.
- The retrieved manifest contained 220 files and 6,219,885 bounded-return bytes, with no omitted-file metadata entries. The archive, local files and preserved inventory reconciled.
- Exactly one compiler invocation and one simulator session completed successfully. Compile/runtime orchestration durations were 21.833 and 89.182 seconds; these are not device performance measurements.
- Outer timeout/forced-kill flags were false. Compile/runtime watchdog, trace, log, monitor and termination error flags were clear; owned-descendant lists were empty.
- There was no trace directory or trace file.
- Static allocated compute-image ends ranged from 22,608 to 23,008 bytes across 64 stored compute images. Fourteen I/O/support images and three runtime-generated configuration images were separately reconciled. The pre-runtime static gate contained 78 images. This establishes stored static bounds, not stack high-water usage or physical-device fit.

The complete machine-readable result is `evidence/result.json`, SHA-256 `4a0ba607107dea6d1f49175e7e90ce059ee075b1548bf6cc5604c934e2bda2d5`. Auditor source SHA-256 is `e48966d3db19c9d6e48cebad733dad7a284db5211cf9430383b0b8f1b8b5f9de`.

## Interpretation boundary

This kernel starts with native column-owned input and ends with the canonical row-owned output. Moving 168 input values per RHS from row ownership is excluded. Consequently, the result is a useful native-layout implementation baseline, not a solver-ready speedup or an integrated PCG comparison. The wrapper-only interval is not the native module's full reset cost, and subtracting it would not yield an exact pure-SpMV time.

The experiment uses one 192-row principal submatrix from the authenticated water3000 source matrix. It is not a full-water run, an independent chemical workload, physical WSE execution, a stock-SDK equivalence claim or evidence of research novelty.
