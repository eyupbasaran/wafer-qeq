# Independent periodic reconstruction

The reconstruction consumes the pinned accepted R1_1000 dump, accepted source
audit, force field and snapshot-preparation provenance. It never reads exported
edges, a previous matrix, reference charges, eigenvectors or solver outcomes.
The driver has no source-engine, compiler, simulator or network execution path.

Run `reconstruct.py --input-provenance ../input/prepared/snapshot-provenance.json
--input-provenance-sha256 5da5e6a5d18f6ce9c423428a94655b0ec39cdb6ae293df8ddf3aa2c7b690d4c8
--output <fresh directory> --allowance 120` with OMP_NUM_THREADS,
OPENBLAS_NUM_THREADS and MKL_NUM_THREADS all1. Resolve the provenance path from
the actual working directory. The root controls the sole real invocation.
Checks include full process CPU and elapsed wall since before scientific imports;
row-loop and I/O-boundary guards are cooperative. An external process timeout is
needed to bound a stalled native call. The maximum candidate output is128 MiB.
All partial files remain if a newly created output fails; a pre-existing output
is never modified by failure handling.

## Formula and complete dependency inventory

The cached exact c4fe7a5b source confirms `compute_H` accepts r_squared<=swb^2
(fix_qeq_reaxff.cpp714); r_squared has the source association
(dx*dx+dy*dy)+dz*dz. Shielding is(gamma_i*gamma_j)^(-1.5) at500.
The diagonal is effective eta at829. `calculate_H`744–759 evaluates the degree7
taper by separate Horner operations and divides taper*14.4 by
(r*r*r+shielding)^(1/3). Taper expressions are reused from the reviewed helper.
The exact force-field parser reads gamma in the first atom line, column6 after
including the symbol; chi in second-line zero-based column5 and effective eta
as twice second-line column6 (reaxff_ffield.cpp185,201–202). Type1 is O and
type2 is H; the force-field X record is parsed but not assigned to atoms.

Each coordinate is wrapped using the input builder's floor-image arithmetic,
independently applied to the accepted dump. The matrix reconstruction then
examines every one of N(N−1)/2 pairs in vectorized row strips. At N3000 this is
4,498,500 candidate pairs. Cell lengths must exceed twice the10 Å cutoff;
therefore at most one periodic image per distinct pair can contribute, and
self-image contributions cannot occur. Canonical pair IDs are retained before
zero elimination. No kd-tree pruning or exported-neighbor enumeration is used.

Boundary inclusion has no tolerance. The exact canonical exported pair inventory
must later match. Floating-order differences near the boundary can therefore
cause a gate failure; they are not resolved by changing the cutoff after seeing
data. Coefficient comparison tolerance remains2e-12 absolute. Neither source
comparison nor SPD is established by this reconstruction alone.

## Output ABI

- `candidate_hessian_csr.npz`: symmetric FP64 CSR, diagonal unchanged; duplicate
  reduction and exact-zero elimination occur only during final assembly.
- `candidate_vectors.npz`: atom_ids, atom_types, wrapped positions,
  original_positions, cell, origin, chi, diagonal, gamma, b_s=-chi, normalized
  b_t=+ones, raw source_b_t=-ones, total_charge0, and prior md_charges.
- `raw_pair_inventory.npz`: edge_rows int64[E,2], atom_id_pairs int64[E,2],
  displacements FP64[E,3], distance_squared, distances, values FP64[E].
  Each displacement points from lower ID to the nearest image of higher ID.
- `reconstruction_manifest.json`: schema independent-qeq-periodic-reconstruction-v1,
  status PASS_INDEPENDENT_RECONSTRUCTION, case_id R1_1000; provenance pins and
  outputs mapping the three NPZ names to bytes/sha256. Additional geometry,
  numerical conventions, resource receipts and scope limitations are explicit.

An exclusive intent and any failure receipt are additional control records,
not one of the three candidate numerical outputs. A successful reconstruction
is still a candidate operator pending the independent source-export comparison.
