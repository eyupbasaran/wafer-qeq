# Multirow device qualification

This new source groups the same 105 CHO rows as either one row per PE on 15-by-7 PEs, or three consecutive rows per PE on 7-by-5 PEs. The matrix, original ELL slot order, both RHS vectors and initial predictors are preserved. It retains the complete-vector ADD gather; a sparse halo is not implemented here.

## Current scope

The initial remote operation compiles both geometries, records each PE's allocated low-address ELF sections, and runs one transfer/gather/SpMV/dot diagnostic per geometry. Its driver can launch only `probe_spmv`. No full PCG entrypoint, performance comparison or physical hardware execution is included.

The independent source review and all 28 offline tests passed: 11 packing, 12 numerical-reference and 5 fake-SDK driver tests. `OFFLINE_QUALIFICATION.json` freezes the reviewed source hashes and test logs. Fake-SDK tests are host software checks, not device evidence.

The first package contains 147 inventoried files. Archive SHA-256 is `9682317c5489aa3e32c4acd72423891cc3c12b4b629e375c6a1bcb2f7b0f60a3`; package manifest SHA-256 is `4a0a9fa28c5814ce93ceae5bf57a13df81b1ff054152e4f31037b46d79f1ee68`. It was deployed into the fresh namespace `/home/ubuntu/qeq-multirow-device-20260905-v1`, worker PID 8881. `deploy-v1.json` preserves the successful launch response. Do not redeploy or overwrite this namespace.

Both compiles and both simulator probes completed successfully, without a retry. `evidence-v1` contains 224 hash-verified files; archive SHA-256 is `50ab86d79ed1405373a68f6ce91cdf329e883d426018ac4f6afa452c4d12964e`. `analysis-v1/analysis.json` revalidates the retrieved raw arrays, package identity, pre/post-runtime compiled-file preservation and ELF inventories locally. Do not redeploy, rerun or overwrite the completed campaign.

## Device probe result

| Check | One row/PE, 105 PEs | Three rows/PE, 35 PEs |
|---|---:|---:|
| Seven prelaunch input echoes | Bitwise match | Bitwise match |
| Ownership and all gathered lanes | Pass | Pass |
| Ordered FP32 SpMV maximum absolute difference | 0 | 0 |
| Ap bitwise equal across geometries | Yes | Yes |
| First RHS p-dot-Ap | 28,773,564 | 28,773,566 |
| Second RHS p-dot-Ap | 7,193,391 | 7,193,391.5 |
| Maximum low-address ELF section end, bytes | 26,336 | 37,600 |

Both dot values agree bitwise with their respective local-plus-mesh summation oracle. The difference between geometries is observed FP32 grouping behavior. The finite tagged-vector SpMV also passes the FP64 product check; its maximum absolute FP64 difference is approximately 0.00221 on these deliberately large tagged inputs. This is a diagnostic vector, not a charge solution. No solver-cycle value was collected or claimed.

## Numerical finding before full activation

The topology-aware FP32 host reference predicts 43 synchronized updates for R1 and 44 for R3. Both satisfy the existing auxiliary linear-solve tolerances. R3 fails the unchanged scaled KKT backward-error gate: approximately `5.5233e-6`, above `5e-6`. This is a host prediction, not a device solve result.

Full-solver qualification at the original tolerances is paused. The successful diagnostic establishes data placement and the tested SpMV/dot path only. The chemistry gate is preserved, and this mapping is not a validated scientific or performance improvement.

`host-numerics-v1.json` and `.npz` preserve both host trajectories and the unchanged acceptance results. R1 passes all gates; R3 fails only scaled KKT backward error, 10.466% above its limit. Diagnostic FP64 charge/lambda reconstruction still fails. The dominant stationarity contribution comes from the auxiliary residuals (about 2.9894e-4), while final charge rounding contributes about 3.3147e-7. No accepted result substitutes those diagnostic FP64 quantities for the FP32 candidate.

The separate `run_solve.py` is a future driver draft, outside the deployed package. It checks the host chemistry gate before importing the SDK and currently blocks R3. It has not been runtime-qualified. Any tighter-tolerance comparison needs a new, explicitly identified host reference and matched settings for both geometries; it must preserve the original failed result and unchanged chemistry limits.

## Bounded stricter-tolerance host pilot

The separate `tolerance-pilot-v1.json/.npz` tests exactly two predeclared stricter tolerances on both layouts. Every case passes the unchanged residual and chemistry gates; root reapplied the authoritative chemistry validator to all four saved candidates in `tolerance-pilot-local-recheck-v1.json`.

| Common rtol | R1 updates | R3 updates | R1 scaled KKT | R3 scaled KKT |
|---|---:|---:|---:|---:|
| 5e-6 | 46 | 46 | 1.9303e-6 | 1.8379e-6 |
| 1e-6 | 54 | 55 | 2.6139e-7 | 4.1339e-7 |

The next candidate setting is common rtol=5e-6, with unchanged atol=1e-7, maximum 128 updates, refresh interval 8 and total charge zero. It is the least stringent tested setting that passes both mappings. Equal update counts do not imply identical trajectories or identical work. This remains a host pilot, not a new device result or a general tolerance policy for other systems/frames. The existing `reference.py` and deployed package still use their original settings; do not silently edit them or invoke the future driver expecting it to use the pilot setting.

Pilot JSON SHA-256: `b665f4bbe47c960a5cfa0b4d2109c9800ae50542867b4f710def3024d9daccce`. Pilot NPZ SHA-256: `753ebcf27f0c18c1d18091ea91cefcbb727811ff5a0a664af7f8dd58788a854a`.

Next implementation step: create a separate parameter-aware qualification reference/driver using common rtol=5e-6; retain the exact compiled source; qualify one-update and complete PCG traces/chemistry before any repeated full-solve timing comparison. Retain original-tolerance R1 as a port-regression check where practical. No sparse halo should be treated as ready before the multirow full-gather control passes these gates.

The current model changes local FP32 summation grouping, reduction topology, PE count and local work together. Any later R1/R3 timing difference includes all those effects. The existing 34.6555% buffer-fill improvement and optimized control/exact measurements belong to their original sources and are not timings of this new port.

## Evidence limits

- The probe uses one distinct finite two-RHS vector. Inactive masks, reliable refreshes, solver traces and full convergence are not exercised.
- The input echo checks all seven uploaded arrays bitwise before launch, including the initial predictor's negative zero.
- The global gather is planar `[s0..s104,t0..t104]`; PE-local state is interleaved by local row/RHS. Gather and metadata have 105 or 35 physical PE records; canonical row state always has 105 rows.
- Ap is checked against ordered FP32 and FP64 matrix products with explicit tolerances. The dot must match the specified local and mesh summation order bitwise, using the separately qualified captured Ap.
- ELF section bounds are an allocated-storage inventory, not a stack bound or a hardware qualification.
- Original datasets, sources, prior evidence and presentation versions remain unchanged.
