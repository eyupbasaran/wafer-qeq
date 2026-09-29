# Experiment 009 — fixed-grid CG/BiCGStab SPD scaling

This experiment measures how the SDK's host-driven f32 CG and BiCGStab
examples scale as the local vector length grows while the physical PE grid is
held fixed at 4 rows × 6 columns (24 PEs).

It is a controlled continuation of experiment 008.  Both solvers receive the
same symmetric positive-definite matrix, right-hand side, zero initial guess,
tolerance, architecture, PE rectangle, and compiler/runtime arguments.  Only
`z_dim=pe_length` changes across the four cases.

## Controlled cases

| Case | PE grid | z values/PE | Matrix order N | Nonzeros |
|---|---:|---:|---:|---:|
| `fixed_4x6_z4` | 4×6 | 4 | 96 | 544 |
| `fixed_4x6_z8` | 4×6 | 8 | 192 | 1,136 |
| `fixed_4x6_z16` | 4×6 | 16 | 384 | 2,320 |
| `fixed_4x6_z32` | 4×6 | 32 | 768 | 4,688 |

The z=8 case is a fresh regression anchor for the previously tested 4×6×8
problem.  Its independently reconstructed fingerprint is
`1b3e947792d5b38873b4e2492fac7f0427e27499a589e781a8f54d3e5f89cf57`.

## What this study can and cannot answer

It measures **local-length/problem-size scaling at a fixed 24-PE rectangle**.
The full-rectangle collective route and PE count are constant.  Local SpMV,
AXPY, and dot-product work grows with z, while iteration count may also change
slightly as the finite 3D problem changes.

It does not measure PE-count scaling, PE-grid aspect-ratio scaling, physical
wafer performance, or run-to-run variability.  Device cycles are the primary
performance evidence.  Compile time, host wall time, and total wall time are
recorded for provenance but are not used to rank the solvers: the Python
drivers perform dense diagnostic eigenvalue/solve work outside the device
timer, and this cost grows strongly with N.

## Shared numerical contract

- float32 data;
- 7-point stencil with six `-1` neighbors and center `6+j`, where `j` is the
  PE column;
- deterministic SDK right-hand side `arange(N)+1`, transferred using the
  example's column-major HWL mapping;
- all-zero initial guess;
- `tol = 1e-3 * ||b||_2` and at most 20 iterations;
- WSE-3, one memcpy channel, block size 2, fabric 13×6, offsets 4×1, and zero
  east/west buffers;
- unmodified official SDK CSL kernels and shared allreduce/stencil libraries.

The independently specified contract and all four expected A/b/x0 hashes are
in `input_contract.json`.  `compute_input_contract.py` reconstructs those
hashes without importing either solver driver.  Each fresh CG/BiCGStab pair is
invalid unless both runtime hashes equal the pinned expected hash.

## Work model

For `k` completed solver iterations, this harness reports the algorithmic work
represented by the SDK drivers:

| Solver | SpMV calls | solver-region dot-product reductions | vector-update passes |
|---|---:|---:|---:|
| CG | `1+k` | `1+2k` | `3k` |
| BiCGStab | `1+2k` | `1+5k` | `6k` |

Every listed reduction is a logical allreduce across the full 4×6 rectangle.
The library implements it in row-reduction, last-column reduction, upward
broadcast, and westward-broadcast phases; it is not a set of independent
row-only or column-only collectives.

The reduction formulas and summary columns exclude one additional
rectangle-wide `f_sync` allreduce executed immediately before `f_tic`. That
synchronization is outside the measured device region and is not part of
`total_global_reductions`, `device_cycles`, or `device_runtime_us`.

## Files and evidence

- `cases.tsv` — exact run matrix;
- `input_contract.json` and `compute_input_contract.py` — independent input
  oracle;
- `make_scaling_drivers.py` — guarded derivation of matched, instrumented
  Python drivers from the official SDK drivers;
- `setup_remote.sh` and `validate_setup.py` — source staging, hashing, and
  byte-level static checks;
- `run_solver_case.sh`, `run_pair.sh`, and `run_all.sh` — immutable paired
  compile/run records with collision and concurrent-simulator protection;
- `summarize_results.py` and `validate_results.py` — raw-log reconstruction,
  solver/pair tables, and strict numerical/provenance validation.
- `package_evidence.sh` — packages all compact source, command, log, metadata,
  summary, ELF, and simulator evidence while leaving multi-GiB raw trace
  streams intact on the remote machine.

Results are stored as:

```text
results/<case_id>/<pair_id>/
  pair.json
  cg/
  bicgstab/
```

Each solver directory preserves compiler/runtime commands, separate compile
and run logs, timings, exit codes, hashes, metadata, and the SDK artifact.

## Remote procedure

From the experiment directory on the Linux SDK host:

```bash
chmod +x setup_remote.sh run_solver_case.sh run_pair.sh run_all.sh
./setup_remote.sh
./run_all.sh
```

`setup_remote.sh` does not compile or start the simulator.  `run_all.sh`
refuses to start if another `cs_python` process is active and refuses to mix a
new batch into an existing result tree.  Solver order alternates by case to
reduce systematic ordering bias, but only device cycles—not host wall time—are
used for the scaling comparison.

## Completed run

The July 20, 2026 run completed all eight solver cells and all four matched
pairs successfully. CG used 15.70% to 23.36% fewer device cycles than
BiCGStab across `z={4,8,16,32}`. See [SCALING_RESULTS.md](SCALING_RESULTS.md)
for the validated interpretation and the
[portable technical report](report/Fixed_Grid_CG_BiCGStab_Scaling_report.html)
for the interactive chart and exact tables.

The frozen portable evidence is under
`final-scaling-results-13.60.206.210-20260720/`. The compact archive is
`009-cg-bicgstab-spd-scaling-evidence-20260720T135025Z.tar.gz`, with SHA-256
`81d3578dbf6f93e7241c74d4c22d2c160456afa02f15ca8141a2303624c8972a`.
