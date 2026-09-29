# Results: exact 105-atom CHO export

## Outcome

The pinned exporter built and linked against LAMMPS commit
`c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`, then captured a deterministic
16-frame production sequence from the official CHO example. The run contains
105 atoms (`H60 C25 O20`) in a periodic 25-angstrom cube. Two independent
executions produced byte-identical `.wqeq` directories.

This is source-workload evidence, not a LAMMPS performance measurement. File
I/O occurs after the upstream charge calculation and is intentionally excluded
from any timing claim.

## Export and algebra checks

| Check | Result |
| --- | ---: |
| Frames / source timesteps | 16 / `0..15` |
| Atoms | 105 |
| Undirected off-diagonal entries per frame | 2,066--2,070 |
| Total raw size | 3,205,066 bytes |
| Maximum neutrality residual | `6.494804694057166e-15 e` |
| Maximum KKT stationarity infinity error | `9.64552882010139e-11` |
| Maximum `Hs-b_s` infinity error | `7.649614275351269e-11` |
| Maximum `Ht-b_t` infinity error | `1.206212907334248e-11` |
| Maximum `q-(s-u t)` error | `2.220446049250313e-16 e` |
| Maximum native `s` predictor recurrence error | `0` |
| Maximum native `t` predictor recurrence error | `0` |
| SPD certificate | Cholesky passed on all 16 frames |

The independent dense FP64 KKT audit of the converted systems found:

| Check | Result |
| --- | ---: |
| Maximum source-charge error versus KKT | `3.911949930657244e-11 e` |
| Maximum scaled KKT backward error | `1.096043830518003e-13` |
| Minimum Hessian eigenvalue | `1.360574426825514` |
| Maximum Hessian condition number | `79.38680816502853` |

LAMMPS returned 729 `s` matvecs and 743 `t` matvecs over the sequence. These
counts include the initial residual matvec, so the corresponding update totals
are 713 and 727. Per frame, `s` used 36--68 matvecs and `t` used 40--69.
The exact per-frame counts are emitted by `tools/validate_trajectory.py`.

## Non-perturbation regression

Experiment 002 ran the untouched base fix and the derived exporter fix with
separate binaries on the same deterministic five-frame CHO input. All 525
sorted `%.17g` charge values were byte-identical:

| Metric | Result |
| --- | ---: |
| Charge frames | 5 |
| Charge values compared | 525 |
| Textual mismatches | 0 |
| Maximum absolute charge difference | `0` |
| RMS charge difference | `0` |
| Charge-dump SHA-256, both runs | `2b06d8b6b08ae3c958bc71a03b4be0a50c9efa0d3cf2afecd4b79f5542a1e6ac` |

Executable identities were:

- untouched binary: `b1f50c8155c4150e7b1292796ae10d9f67ce0c0269df1dbdb540c09eb244319b`;
- exporter binary: `3b67d0883989aa798177fbeded777afc61863d93f4d19b343c9939bf7943e70e`.

Both were traditional serial builds on `x86_64` Ubuntu 24.04 with
`g++ 13.3.0` and glibc 2.39. Compilation used
`-g -O3 -std=c++17`; linking used `-g -O -std=c++17`.

The machine-readable evidence is generated as
`evidence/nonperturbation-002/result.json`; `evidence/` is Git-ignored.

## Converted WaferQEq payload

The deterministic converter produced the unchanged chemistry-trajectory v1
payload plus a separately versioned source-evidence payload:

- `arrays.npz`: `1303dd841cb78e24ce14300e4df5a538e0df7814da482f3f78cc1ebfe507ef83`;
- `source-evidence.npz`: `9f11bf576310804b3456802f37249a2e504bcb299e47447d96686a48f0d6df74`;
- `manifest.json`: `2e39c85718e8e5ce04aca92c3b80147a6d16f76b3bf7956e844ec5b93605d42b`.

A second conversion into a different output directory reproduced all three
files byte-for-byte. The source-evidence payload preserves raw LAMMPS
`Ht=-1`, predictor starts, final auxiliary vectors, sparse entries and
displacements, while also storing the explicit WaferQEq normalization
`t_wafer=-t_raw` and `lambda=-u`.

## Source provenance

- `data.CHO`: `c99bf5d142fc881d8bb80bc0f16360ec7d4a8f2abb81bc1897e78475f141f068`
- `ffield.reax.cho`: `c7f3893219a7808028c94ec8c3567c4f1c238f8a9d564ff788ff4a6f85949713`
- `lmp_control`: `c5fe45666e9e05b3572a027783249bd2404cbed0e040d2215525e931d601909c`
- production input: `b60b0de283f591273fa34d86819ad43da310c308c7cd2a2295e33ab99af78d5e`

The generated raw and converted datasets remain local-only pending a
redistribution review. The recipe, schemas, validators, hashes, and numerical
results are reviewable without publishing the force field or payload bytes.
The ignored machine-readable run record is
`evidence/cho105-export-001/run-provenance.json`; its SHA-256 is recorded below
after every provenance-field update.

`cd3e4cbd1a64d526f0d8e26ad5394c6688063a82f19f4ff934cdafb596787718`

## Claim boundary

These results establish an exact, deterministic, non-perturbing serial source
capture for one pinned CHO trajectory. They do not establish chemical accuracy,
LAMMPS performance, WSE-3 hardware performance, MPI equivalence, or transfer
rights for the generated dataset. Fabric Simulator work begins only after this
source boundary.
