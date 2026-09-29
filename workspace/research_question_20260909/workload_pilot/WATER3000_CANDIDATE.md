# A concrete larger QEq workload: the official water example

The best immediate benign source candidate found is LAMMPS's existing
**3,000-atom water example**, containing 1,000 O and 2,000 H atoms in a periodic
31.0430456-Angstrom cube. All 3,000 atom records and unique IDs were checked;
this count is from an existing public structure, not a proposed target size.

The three example files exist at the same LAMMPS commit already supported by
the exporter, `c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`. The stock input uses
ReaxFF, its water parameter file with O/H mapping, assembled `qeq/reaxff`,
cutoffs 0 and 10 Angstrom, and a 300-K NVT setup. It has no electric field,
dual-CG option, or matrix-free mode. Source compatibility is therefore
plausible without an exporter version port; it is not yet execution-verified.

## Captured candidate sources

Small public files were saved only in
`acquisition_candidates/water3000-c4fe7a5b/`. They are a private candidate
cache, not qualified chemistry exports. `acquisition_metadata_v1.json` gives
URLs, sizes, SHA-256 hashes, parsed structure checks, and missing validation.

| File | Bytes | SHA-256 |
|---|---:|---|
| data.water | 316,016 | 6838a18d795410012ddc4810c4efdf615154de9eff75d807ed481f4a697f7f3f |
| in.water.qeq | 687 | 65f498f8c5f0490bd8f71c221c4a133460da93329f454afef5606ce92673fc87 |
| qeq_ff.water | 6,737 | 526dea2d55d748caed94734139dda66064e194f74f46eee9b0f511eead38b7d1 |
| LICENSE | 17,712 | be38e38d9482c2beae35408e413045b4363e0e067b0d9f31549047948637a7ed |

[Input](https://raw.githubusercontent.com/lammps/lammps/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/examples/reaxff/water/in.water.qeq),
[structure](https://raw.githubusercontent.com/lammps/lammps/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/examples/reaxff/water/data.water),
[force field](https://raw.githubusercontent.com/lammps/lammps/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/examples/reaxff/water/qeq_ff.water).

The repository GPLv2 license and source notices were retained. The force field
has an academic citation header. Separate item-level redistribution permission
has not been established here; a citation is not a license. Recipes and hashes
can be shared while the existing per-item review remains open. No legal
clearance or chemistry-domain validation is claimed.

## Sparse reconstructed-matrix feasibility check

As a separate bounded CPU-only operation, the pinned QEq matrix formula and
ReaxFF parameter parsing were inspected. Effective eta is twice the force-field
eta entry; gamma and chi use their source fields unchanged. The sparse
constructor was first compared against **all 16 exact CHO105 Hessians**:
all patterns matched, with maximum entry error `2.017e-14`.

The constructor then produced a water starting-structure candidate. It used
the minimum-image interaction graph only because this orthorhombic box exceeds
twice the cutoff in each dimension. No diagonal adjustment or coordinate change
was made beyond periodic wrapping.

| Candidate property | Value |
|---|---:|
| Rows | 3,000 |
| Total nonzeros including diagonal | 1,259,866 |
| Density | 13.9985% |
| Mean / maximum row nonzeros | 419.955 / 445 |
| Minimum pair separation | 0.882545 Angstrom |
| CSR storage, FP64 values and 32-bit indices | 15,130,396 bytes |
| Estimated minimum eigenvalue of D^-1/2 H D^-1/2 | 0.24511747 |
| Estimated maximum eigenvalue | 14.01483429 |
| Estimated condition number | 57.176 |

The extremal eigenvalue estimates came from bounded `eigsh` calls (1,382
matrix applications total); Ritz residual norms were `1.79e-9` and `1.41e-11`.
These support numerical feasibility, but they are **not spectral bounds or an
SPD certificate**. The inexpensive Gershgorin lower bound is negative, so it
does not supply the missing certificate. The water Hessian is **reconstructed,
not exact-exported**. Agreement on CHO105 does not establish exact water
neighbor behavior or physical trajectory validity.

Candidate files:

- `water3000_reconstruction_v1/candidate_hessian_csr.npz`
- `water3000_reconstruction_v1/candidate_vectors.npz`
- `water3000_reconstruction_v1/reconstruction_metadata_v1.json`

The vectors contain canonical atom IDs, types, positions, cell, chi, diagonal,
both right-hand sides, and neutral total charge. No candidate charge solution
or future frame is included. Formula-source files and their hashes are saved
beside the result. The separate CHO105 pilot's results remain unchanged.

## Actual next extraction steps

1. Inspect the VM's existing pinned LAMMPS build and exporter identities, or
   build that exact commit plus the existing GPL-separated overlay in a fresh
   namespace. No existing qualification/launch wrapper needs to be reused.
2. Run the unchanged base water input and an exporter-derived input at the
   same coordinates and settings, initially for a single setup frame. Change
   only the fix style for the exporter comparison. Compare sorted charges
   and verify that matrix export does not perturb the source result.
3. Compare the exact exported H, both right-hand sides, and charges against
   this reconstructed candidate. Verify source convergence independently;
   default example tolerance alone is not a high-accuracy oracle. If stricter
   reference tolerance is needed, version and disclose that change.
4. Use a sparse source-evidence path and sparse independent residual/oracle
   checks before extending the trajectory. The current dense dataset contract
   uses 72 MB per 3,000-by-3,000 FP64 Hessian, or 1.152 GB for 16 frames before
   other arrays. Existing pure-Python dense checks are not a suitable scaling
   path. An exact sparse converter/validator is real implementation work.
5. Only after the source check, select longer independent trajectories and
   frame cadences for the intended QEq use. The stock 20-step example is a
   short execution example, not an equilibrium or chemical-accuracy study.

The existing 105-atom oxide examples are additional chemistry candidates, not
larger ready workloads. The HNS benchmark was inspected earlier as a scalable
example, but water is the preferred benign first workload. Water replication
can later provide 6,000 or 24,000 atoms from the same source; those sizes are
not acquired/exported here and remain one chemistry family. Neither matrix
tiling nor periodic replication creates independent chemistry evidence.

## Research implications

Water3000 is substantially larger but still has about 420 nonzeros per row.
It is not automatically in a hypersparse regime. It stresses coefficient
storage and communication differently from CHO105. Full replication of two
FP32 vectors alone costs 24,000 bytes per PE, before matrix rows, index arrays,
solver state, code, and diagnostics. The current fixed-N/fixed-row device
implementation must change; replacing the dataset file is insufficient.

This is a feasible route to a substantially stronger input regime. It is not
evidence of a scalable implementation, an achieved performance improvement,
or readiness for a conference submission. No SSH, LAMMPS/MD, simulator, or
physical hardware execution occurred during these local candidate checks.
