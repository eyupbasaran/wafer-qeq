# Pinned water3000 source-qualification protocol review

Read-only source review, 2026-09-09. This note records implementation facts and recommended checks; it does not record a run or a successful qualification.

## Source and build boundary

- LAMMPS commit: `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`.
- Overlay: `waferqeq-lammps-export/src/REAXFF/fix_qeq_reaxff_export.{cpp,h}`.
- Current overlay SHA-256: cpp `c651e5e6fee3725a83ea79109aa5603f097bfa47beb10c0cb5bd29c33a404568`; header `7a50eaee195f578d83c4bbb0c57b5ade4b7f6c5ef507ca1f2498a82fe73e43a8`.
- `waferqeq-lammps-export/tools/install-overlay.sh` checks HEAD before installing these files. It writes source files and must only target a fresh build tree. Traditional make requires refreshing REAXFF after installation (`no-REAXFF`, then `yes-REAXFF`, then serial build). CMake uses `PKG_REAXFF=yes`, `BUILD_MPI=no`.
- A distinct pristine-source binary versus an overlay binary supports the existing base-versus-exporter regression design. Two fix styles in the same overlay binary support a narrower same-binary differential; label that precisely.

The public water inputs are already captured under `research_question_20260909/workload_pilot/acquisition_candidates/water3000-c4fe7a5b/`. There are 3,000 atoms: 1,000 O and 2,000 H. `pair_coeff * * qeq_ff.water O H` is the required type mapping.

## One setup frame, common input changes

Derive both arms from the captured `in.water.qeq`. Retain its chemistry, force field, box, neighbor settings, velocity seed, and native QEq settings (`1e-6`, `maxiter 400`). Replace `run 20` with `run 0` in both arms. Add the same dump before that run:

```text
dump charges all custom 1 ${charge_dump} id q
dump_modify charges sort id format line "%d %.17g"
```

The stock/export inputs then differ only in fix style: `qeq/reaxff` versus `qeq/reaxff/export`. A tighter tolerance or larger cap would be an additional common prospective experimental change, not an unchanged official example. `run 0` performs setup and the QEq solve, with no integration steps.

Preserving the official fix id `1` gives `waferqeq_1_0.wqeq`. The directory selected by `WAFERQEQ_EXPORT_DIR` must already exist; clear this variable for the stock arm. Use fresh private output directories. The exporter refuses a preexisting readable filename, but its check/open sequence is not an atomic no-clobber primitive. Do not run a second setup at the same fix id/timestep in the same directory.

## Exact raw algebra

`FORMAT.md` and the overlay define `WAFERQEQ_QEQ_SYSTEM 1`. Atom records carry global tag, type, chi, effective eta, gamma, coordinates, both RHS vectors, starts, final raw s/t, and charge. Edge records carry endpoint tags, exact displacement, and value.

- Initialize H's diagonal from exported **effective eta**; do not double it again.
- Accumulate every edge symmetrically. Multiple periodic images of the same tag pair remain separate contributions. A self-image edge contributes twice its value to that diagonal.
- Native RHS signs are `b_s=-chi`, `b_t=-1`. With raw `u=sum(s)/sum(t)`, source charge is `q=s-u*t`. A normalized `Ht=+1` convention requires `t_normalized=-t_raw`.
- A newly created fix has exactly zero initial `s0` and `t0` at the setup frame.
- Each native `matvecs_s/t` includes an initial residual product. Solution updates equal count minus one. Each count must be positive and strictly below `max_iterations` to establish an uncapped exit, followed by recomputed residual checks.
- Pinned CG's stopping metric is `sqrt(sum((b-Hx)^2 / eta)) / norm(b)`, not ordinary relative residual. The existing algebra validator uses `max(1.05*source_tolerance, 5e-14)` for the recomputed metric. Report ordinary residual separately. The CHO validator's fixed absolute KKT/charge thresholds should not silently become a water default-tolerance contract.

Required exporter restrictions: one MPI rank, all atoms in the group, assembled matrix, no dual CG, no external field, complete local neighbor index set and unique atom tags.

## Nonperturbation and conversion traps

`tools/run_nonperturbation_regression.py` has reusable `parse_charge_dump` and `compare_charge_dumps` functions. Compare exactly one timestep-0 frame, all 3,000 sorted IDs, finite charges, numerical equality, token mismatches, maximum/RMS difference and file hashes. Full dump byte identity is separately available. Its CLI is CHO-specific, requires `data.CHO`, `ffield.reax.cho`, `lmp_control` and `cho_dir`, and must not be reused unchanged for water. Its default `passed` checks only maximum difference against `atol`; it does not enforce byte identity.

`wafer-qeq/src/waferqeq/lammps_export.py:convert_qeq_exports` rejects fewer than two frames. Its individual-frame parser is usable. Do not add an MD step to satisfy a trajectory converter. `tools/validate_export.py` reconstructs a dense Python matrix and performs Python Cholesky; its complete validation path is unsuitable for this 3,000-row bounded check. A new sparse single-frame validator should retain the raw export and provenance, perform independent source algebra and dump comparisons, and explicitly distinguish numerical/source qualification from physical-trajectory validation. A Ritz eigenvalue estimate alone is not an SPD certificate.
