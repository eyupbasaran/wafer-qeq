# Independent multirow probe result review

2026-09-05. Local, read-only review of `analyze_probe.py`, retrieved `evidence-v1`, `analysis-v1/analysis.json`, and preserved `host-numerics-v1.{json,npz}`. Only this review file was created. No remote connection, compiler, SDK runtime or PCG solver was executed by this reviewer.

## Overall assessment: Share with caveats

**Both device probes are independently validated.** The R=1 and R=3 simulator captures support the stated input-transfer, ownership, full-vector ADD gather, ordered SpMV and grouped scalar-dot claims. They do not qualify a complete R=3 PCG solve or establish a performance improvement. The preserved R=3 host prediction fails the unchanged chemistry acceptance gate.

The validation and data-quality workflows kept three decisions separate: evidence integrity, the bounded device-probe result, and full-solver numerical acceptance.

## Evidence integrity

- All **224** retrieval-manifest paths are unique, relative, present, and match recorded byte counts and SHA-256 values. The retrieved directory contains exactly those files plus `retrieval_manifest.json`; no extra regular files were present.
- The evidence archive contains exactly **225** unique regular-file members. Each member's bytes equal the corresponding extracted file. Its SHA-256 is `50ab86d79ed1405373a68f6ce91cdf329e883d426018ac4f6afa452c4d12964e`.
- All **147** packaged-file entries match their package manifest. The local and retrieved package manifests are identical. The reference, probe driver, campaign driver, offline qualification and memory-inspection source agree between package and retrieval; available corresponding working copies agree too.
- Both compile records and both probe records report exit 0. Each record's log hash matches its retrieved log. No campaign failure record is present. The fixed reviewed driver launches only `probe_spmv`; no full-solver launch appears in this campaign.
- Both raw captures and prelaunch input-echo archives match their recorded hashes. All seven uploaded fields are byte-identical after H2D/D2H echo. All **105 negative-zero predictor values** are retained in each prelaunch echo.
- Every pre-runtime compiled file is unchanged in the post-runtime inventory. The only added compiled-tree files are the three declared `generated/{MEMCPY_XY_ROUTES,coord,default}.elf` files.

These checks bind the returned evidence to the reviewed operation. They do not assert facts about unrelated remote paths or operations outside the campaign.

## Numerical checks

| Check | R=1, 15x7, 105 PEs | R=3, 7x5, 35 PEs |
|---|---:|---:|
| Frozen input echo | Bitwise equal | Bitwise equal |
| Identity ownership and status | Passed | Passed |
| Replicated 210-word vector | Bitwise reference equal on every PE | Bitwise reference equal on every PE |
| Ap versus ordered FP32 row traversal | Bitwise equal | Bitwise equal |
| Maximum absolute Ap error versus FP64 uploaded-matrix product | 0.0022116382751846686 | 0.0022116382751846686 |
| First RHS p^T Ap | 28,773,564 | 28,773,566 |
| Second RHS p^T Ap | 7,193,391 | 7,193,391.5 |
| Dot versus local-plus-mesh FP32 reference | Bitwise equal | Bitwise equal |

The declared elementwise FP64 comparison also passes. Its absolute error is reported in the scale of this synthetic-vector probe; it is not a charge error or a solver residual.

In addition to rerunning `reference.validate_input_echo` and `reference.validate_probe`, the reviewer independently recomputed Ap from the captured, authenticated ELL arrays. Each row starts with its diagonal product and visits every stored active slot in original order. Every multiplication and addition is explicitly rounded to FP32.

The reviewer independently recomputed dot products using this order:

```text
term[row,rhs] = f32(p[row,rhs] * Ap[row,rhs])
local[y,x] = term[first owned row]
for remaining owned rows in order: local[y,x] = f32(local[y,x] + term[row])
row_partial[y] = local[y,W-1]
for x=0..W-2: row_partial[y] = f32(row_partial[y] + local[y,x])
dot = row_partial[H-1]
for y=0..H-2: dot = f32(dot + row_partial[y])
```

Every device PE returns the resulting two dot values exactly. The two geometries produce identical Ap and different scalar sums because their FP32 summation grouping differs. The differences are 2 and 0.5 in the two RHS dot values. They are not evidence of an SpMV mismatch.

All nine canonical fields checked by `analyze_probe.py` (`diag`, `row_length`, `columns`, `values`, `rhs`, `x`, `p`, `ap`, `row_ids`) have matching dtype, shape and bytes across geometries. The actual gathered vector on one PE also matches across geometries; the full gather arrays have different PE counts and therefore different whole-array hashes.

## ELF boundary check

The reviewer parsed the ELF64 section headers independently, rather than relying only on the saved section summaries.

| Quantity | R=1 | R=3 |
|---|---:|---:|
| PE ELF files | 105 | 35 |
| Allocated low-address sections examined | 630 | 210 |
| Maximum low-address section end, bytes | 26,336 | 37,600 |
| Distance from that maximum end to 49,152, bytes | 22,816 | 11,552 |

All examined sections stay within `[0,49152]`. Positive-length low-address section ranges do not overlap within any PE ELF. Recomputed maximum ends agree with the original inventories and analysis. There are 1,680/560 allocated high-address configuration sections outside this low-address accounting; these are explicitly excluded.

The distances in the last row are **not established stack headroom**. This check does not establish maximum live stack, dynamic resource usage, timing behavior or hardware qualification.

## Full-solver host evidence remains a failed gate

All **34** preserved host-array entries match their reported dtype, shape and SHA-256; the NPZ and source provenance hashes also match. The reviewer recomputed the stationarity vector and scaled KKT metric directly from the saved FP32 charges/auxiliary solutions, the uploaded rounded Hessian and the saved multiplier. No PCG trajectory was rerun.

| Host prediction | R=1 | R=3 |
|---|---:|---:|
| Synchronized updates | 43 | 44 |
| RHS stopping updates | 41 / 43 | 41 / 44 |
| Scaled KKT backward error | 3.8728693994185786e-6 | 5.523302872453959e-6 |
| Unchanged limit | 5e-6 | 5e-6 |
| Chemistry acceptance | Passed | Failed |

The R=3 scaled KKT error exceeds the limit by **10.466%**. Both auxiliary fresh-residual stopping tests pass in that host prediction. Therefore those stopping tests alone do not guarantee this final charge-stationarity gate for every reduction grouping.

At R=3's worst stationarity row (63), the two auxiliary-residual contributions are approximately `1.469486e-4` and `1.519909e-4`; they add. The charge-rounding contribution there is approximately `-9.512845e-8`. The preserved stationarity decomposition reconciles to within `3.24e-15`. The saved diagnostic FP64 charge/multiplier reconstructions also remain above the scaled KKT limit. These observations support investigating the accuracy/stopping contract; they do not justify relaxing the limit or identifying a single implementation defect from this probe.

## Review of the analyzer and remaining limits

`analyze_probe.py` answers the bounded probe question correctly. Its status concerns both probes, and its recorded cross-geometry booleans are all true in the present evidence. The independent review additionally checked manifest uniqueness/exhaustiveness, archive-member correspondence, exact compiled-tree inventory coverage, low-section overlap, and the reported high-water summary. No material discrepancy was found.

Required caveats:

1. One finite synthetic-vector probe was run per geometry. Inactive masking, one-update termination, full-PCG traces, refresh logic and timing remain unqualified by this campaign.
2. Bitwise Ap agreement demonstrates the tested local row arithmetic and transfer mapping. It does not imply bitwise scalar reductions or PCG trajectories across geometries.
3. Full R=3 science remains paused under the unchanged KKT gate. Probe success is not a converged-solver result.
4. No performance claim follows from compiler or simulator process durations. No physical-hardware result is established here.

No visualization artifact was part of this review. The small tables above retain exact units, geometry denominators and acceptance limits.

## Source identifiers

Paths are relative to `profiling_20260905/multirow_v1/device_v1`.

| Artifact | SHA-256 |
|---|---|
| `analyze_probe.py` | `dc80583409b1e3484059cd1c687907d69bfba2fb60c64da2251fd0924c407f71` |
| `analysis-v1/analysis.json` | `57afe2b9cc5ebb612fab8dc4dad5241671c64e71a3427faa5f1aa1c36b14059f` |
| `evidence-v1/retrieval_manifest.json` | `9e5ac5235b15c35526c7dbb44bf8d2b54fdfa165d48be14876cf6a25fa8eafda` |
| `package-v1/package_manifest.json` | `4a0a9fa28c5814ce93ceae5bf57a13df81b1ff054152e4f31037b46d79f1ee68` |
| `host-numerics-v1.json` | `3d24179e6ec4c1f3d5e3d6c5b090be10a1d74489727a46343325975296c6431b` |
| `host-numerics-v1.npz` | `d62cdb4324d519666be5063aacecaab0326ce0cf9d994512c40619449b814012` |

Reproducible reference calculations reside in `analyze_probe.py`, `reference.py`, `host_numerics.py`, and the frozen `package-v1/repo/experiments/006_cho105_sparse_wse/m1_reference.py`. Independent checks were performed in two `python -B -c` read-only sessions recorded in this review task; the calculation order and extra integrity/boundary checks are specified above. Existing analysis and evidence files were not regenerated or overwritten.
