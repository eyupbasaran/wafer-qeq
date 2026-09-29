# Independent staged multirow prelaunch review

2026-09-05. Local source and numerical-contract review only. No VM connection, compiler or SDK runtime is invoked by this reviewer. Existing device-probe source, compiled evidence and earlier reviews remain unchanged.

**Staged prelaunch source-review gate: passed.** No unresolved source blocker was found for the six declared staged simulator captures. The contract below is independently grounded in the unchanged, probe-qualified kernel and frozen M1 reference. This source-review result is not launch authorization or device qualification. The separate exclusive offline test/freeze record and each runtime stage gate remain required.

## Matched comparison contract

- Primary comparison: the same probe-qualified multirow source at R=1 on 15x7 and R=3 on 7x5, with full-solve `rtol=5e-6`, `atol=1e-7`, maximum 128 updates, refresh interval 8 and total charge zero for both. The six input fields, FP32 precision, ELL slot order, Jacobi operation and chemistry acceptance limits remain frozen.
- Tightening a stopping tolerance is a new numerical setting. Both geometries receive it. The old R=1 timing at `rtol=1e-5` is not a same-setting control and cannot establish a pure partitioning effect.
- Declared runtime order: one-update R1, one-update R3, then full R1, R3, R3, R1. Two exact copied postload build trees, one per geometry, are reused immutably across fresh simulator processes and output directories. Complete inventory checks run before and after each capture. There is no per-capture build copy. Both one-update gates must pass before the full phase.
- The reviewer independently ran the original frozen M1 host solver with only the declared grouped scalar reduction and common tighter tolerance. Both returned stats `[46,45,46,0,0,0,6,7]` and passed the untouched chemistry validator. Scaled KKT errors were `1.9302601146228707e-6` (R1) and `1.837897611639954e-6` (R3). These remain host predictions until the new-source preflight and device evidence confirm them. Equal update counts alone do not prove equal communication or local work. The R3/R1 ratio includes changed local granularity and reduction topology.
- Timing uses the existing whole-solve start/end envelope, with physical-PE timestamp correction at each geometry. Each full capture must independently pass numerical and timing validation. Two repetitions per geometry are a bounded repeatability check; do not infer broad performance distributions or hardware speedups.
- Build reuse requires exact postload-inventory binding before and after each runtime. No new compilation, old-image mutation or silent generated-file difference is part of this campaign.

## Exact one-update device contract

The diagnostic entry is the no-argument `one_update_control`, which invokes:

```text
start_solve(max_iterations=1, rtol=0, atol=1e-10, total_charge=0, diagnostic=true)
```

The full-solve common tolerance does not apply to this entrypoint. A call to `solve_control(max_iterations=1, ...)` is a different operation: it follows the mandatory final-residual/charge path and is not this diagnostic.

Define `p0 = z0 = f32(D_inverse * (b - H*x0))`, and let `p1` be the direction after the first beta update. The first scalar families use local row0-seeded folding followed by the vendored rightmost/bottommost-PE-seeded mesh order. The expected state at diagnostic return is:

| Export / canonical field | Expected content |
|---|---|
| `x_local` | Auxiliary solution after one alpha update |
| `r_local` | Recursive residual after that update |
| `z_local` | Jacobi preconditioned updated residual |
| `p_local` | `p1 = f32(z1 + f32(beta*p0))` |
| `ap_local` | Ordered `H*p0`, not `H*p1` or `H*x1` |
| `global_vector` | RHS-major ADD-gathered `p0` on every PE |
| `p_trace` / `ap_trace` | Event zero is `p0` / `H*p0`; remaining 127 events are +0 |
| `active_trace` | Event zero is 3; remaining events are zero |
| `fresh_r_local` / `q_local` | All +0; no final fresh-residual or charge reconstruction occurs |
| `status` | `[1, PE_rank, sum_of_owned_ELL_slots, 15]` |
| `stats` | `[1,1,1,7,7,5,0,0]` |
| `path_audit` | `[0,1,1,0,0]` |

The frozen `OneUpdateReference` exposes `x`, `residual`, `p_next`, `ap` and diagnostics. It does not expose `z`; obtain the expected `z` with explicitly rounded `f32(inverse_diagonal * updated_residual)`. Do not substitute the full solver's final-direction ABI, which differs from the diagnostic.

Diagnostics are 12 globally replicated FP32 words in the order `(rho0_s,t, pHp_s,t, alpha_s,t, recursive_r2_s,t, rho1_s,t, beta_s,t)`. Metrics are:

```text
[0, recursive_r2_s, recursive_r2_t, 0, 0, rhs_norm2_s, rhs_norm2_t,
 f32(f32(1e-10)*f32(1e-10)), f32(f32(1e-10)*f32(1e-10)),
 0, 0, 0, 0, 0, 0, 0]
```

The diagnostic threshold-squared words are `1.0000000490448792e-20` for both RHSs. RHS norm-squared values are `(4003.92138671875,105)` for R1 and `(4003.921142578125,105)` for R3. The different first-RHS norm follows the specified scalar grouping; it should not be forced equal.

### Independent exact-byte anchors

These anchors were computed read-only from frozen `m1_reference.one_update_ordered_f32` in a private imported module, changing only `_mesh_sum` to the declared local-plus-mesh order. Every hash is SHA-256 of canonical C-order FP32 array bytes, without an NPZ container header.

| Canonical array | R1 SHA-256 | R3 SHA-256 |
|---|---|---|
| `x`, `[105,2]` | `f3e7c5d16b870fe6b36aeb4fee83573a5fa1c3d900b473d59dc1c36358511010` | `737c9ec5b75f091fd7249159bf013660645012b9bd89f0cadd5d0a846483f785` |
| `residual`, `[105,2]` | `fbea3e103ea58f15e219d9f8e5dee73e9780c80fcd2d8522aabaaa10638fa788` | `38fe22ddfce07f03a714a036ff98c3c964681a5ef215391de105a83dd8046935` |
| `z`, `[105,2]` | `28ba5c4c799079db2514ca4d12a7aecb33cf43f7c7911f44a16bee3184887929` | `87a554fab2a26c5be6d36bb7eb9a690618ab69b3c1da5d3890a9ec773b2f496b` |
| `p_next`, `[105,2]` | `8a3fcb6911ff3bd93119cee7a7c7db8188ef6645ac0f51cff65bdc48b3800c7b` | `206368d0454b7736f1ae0b4ba4d69870a267e1dc555ef657b6ffc46397f9ad4c` |
| `p0`, `[105,2]` | `420143da4762f69c5cdf4677c843a850cf0b87f373c96f6dab843d6815a424d4` | Same as R1 |
| `ap`, `[105,2]` | `f37839228fe44dc2a8f11c92a84ee8c837b37e2f0d27c58e82d9b1a223e84b35` | Same as R1 |
| `diagnostics`, `[12]` | `1b6dae61158347d438ffa5aa539267633fb0371826cf81accf869126e2e1e476` | `861323cd938afd81d5632b8f942f0f65517dd65ce705f1efd56e44910a6a46aa` |
| `metrics`, `[16]` | `73d91e4fe042b285a54d30482c6873fbfd7ea135d5a63d902da90c6ba9f415b6` | `9471577be14cc67f44373414428c8e08e38960d54805be4f071136e489d2e858` |

## New-source review findings

The final review covers `reference_solve.py`, `run_solve.py`, `run_campaign.py`, `manage.py`, `analyze.py`, both new test sources and `PLAN.md`.

- **Reference separation:** `reference_solve.py` authenticates a private import of the old multirow reference and changes its full-solve RTOL in memory. Historical probe validation continues to use the unchanged old reference. The source files, chemistry limits and compiled images are not rewritten.
- **One-update gate:** the new oracle's x, residual, z, p-next, Ap, scalar diagnostics and metrics match the independently computed anchors above for both geometries. The gate checks all declared non-timing outputs bitwise, including p0 versus p-next, zero unused traces, physical-PE metadata, the retained gather and diagnostic statuses. The extra FP64 uploaded-matrix SpMV comparison is preserved. It makes no convergence/charge claim.
- **Full oracle:** new-oracle x, q and metrics match the independent original-M1 common-tolerance results exactly for both geometries. Both report `[46,45,46,0,0,0,6,7]` and pass unchanged chemistry limits. The full validator preserves the old trace/state/fresh-residual/chemistry gates, adds final gathered-x equality and compares exported diagnostics.
- **Full diagnostics contract:** the final diagnostics retain the last pHp/alpha and pre-refresh recursive norms, plus the preceding rho-new/beta reduction. The kernel computes and exports beta on a restart even though that beta is not used to update p; the frozen host leaves that unused beta zero. The new oracle reconstructs the exported ratio explicitly. Its interpretation has a pinned historical R1 device-diagnostics comparison in the test source. The oracle requires the reviewed final-convergence-refresh schedule rather than silently assuming it for an arbitrary schedule.
- **Driver gate order:** every stage authenticates the new package, historical probe evidence and exact postload build. Every full capture rechecks raw one-update evidence for both geometries, including image/source/settings bindings. The host oracle and, for full solves, chemistry gate run before the SDK import. The driver echoes all six inputs before any launch, then enables/synchronizes timestamps and dispatches only the requested diagnostic or full entrypoint.
- **Transfers and timing:** row outputs reconstruct 105 canonical rows; row traces use `[H,W,128,R,2]` before canonical unpacking. Scalars/masks/times retain physical-PE counts. Halfword times use the original uint32 host staging with explicit range checking. Whole/gather ordering and clock correction use the declared physical geometry. Failed capture/stop paths preserve available evidence and do not retry.
- **Controller and preservation:** `manage.py` authenticates the previous package, retrieval and local analysis, creates an exclusive new package/namespace, and copies the two exact qualified postload images. `run_campaign.py` declares exactly the two diagnostic and four full captures in the specified order. It has no compiler call, no physical endpoint and no retry loop. Full captures cannot begin before both one-update results pass. Full inventory checks bracket every runtime.
- **Analysis framing:** the analyzer revalidates all six captures and same-setting dynamic stats, compares within-arm non-timing bytes and relative times across the two repeats, and uses the new R1 timing as the denominator. It reports cross-geometry charge differences and the coupled granularity/topology caveat. It does not use the old 781717-cycle measurement as a matched control. Independent result review must still reconcile the final retrieved archive and actual captures.

Two small integration findings were corrected before this review closed: staged manifest paths now reject a single backslash, and the new package includes the analyzer and plan. No correction to the frozen kernel or prior evidence was required.

### Local verification and limits

The reviewer executed read-only host calculations comparing the new oracles against independently precomputed original-M1 anchors. Both geometries passed. Test-source review covers both stages and geometries, trace/halfword transfer shapes, missing/tampered one-step evidence, failure cleanup, no-clobber behavior, wrong settings, output corruption and diagnostic/full status separation. The root reports preliminary 9-reference-test and 17-driver-test passes. The exclusive offline qualification is intentionally created after this source-review handoff and remains a separate requirement; no device test has been performed as part of this review.

The original `rtol=1e-5` R3 failure remains preserved. The passing tighter-tolerance host predictions do not establish that the device passes, that R3 is faster, or that the mapping generalizes beyond CHO105 frame zero. Final acceptance requires all six actual captures and the declared repeatability checks.

### Reviewed new-source identities

SHA-256 values at source-review close:

| File | SHA-256 |
|---|---|
| `reference_solve.py` | `c41ce5946aa4c1bf9b3d1609db2fb53120e07a6b032beeff19ce6a2b6bf7ed66` |
| `test_reference_solve.py` | `1f5224ede749c15d3ad26352fb65fd53ec9c3f8a5f27831dddbc7cc652a671d5` |
| `run_solve.py` | `4e743a0e49b3f5e3fdfe6d115e187474af6ee687395fb2e0287f892ad16ac718` |
| `test_driver.py` | `8dd67418c637628fecaa6e57a8ae3c0cb2f2741941b6eea41307a01aba09db87` |
| `run_campaign.py` | `8d903831978c86da636115891c442d76ec5f2e5ae7eef28b62cf261f093c28fe` |
| `manage.py` | `2690a36065cf8c22e99fd134c02e8899fc066e9596648529209d587fdb099db2` |
| `analyze.py` | `5d4a223777dc2be8d801310b6f12c4e9db4dca66976ad0be7d4a654ca7daafb7` |
| `PLAN.md` | `115d0a389b4e56b6cd0875ca571167b05ae030dfee86bfb9179ebb6583c5b4dc` |

The unchanged PE/layout source hashes remain `f0d11f33759857b43f7ff41e41541f3a245d365a74f7c58ec5e186c08ae325ea` and `6d95092fec3e7de1ebfe7854138cc4e6c13fb815ed80dd950d4285c176800cab`, matching the independently reviewed probe campaign.
