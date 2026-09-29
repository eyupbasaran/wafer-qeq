# Water3000 starting-frame source qualification

9 September 2026. This is a new execution record. Earlier research notes, reports,
presentations and experiment namespaces are preserved unchanged.

## Outcome

The 3,000-atom water starting frame passed the exact-source data checks. The
previous formula-reconstructed candidate has the same matrix sparsity pattern
as the captured LAMMPS operator, with maximum entry difference 3.20e-14. This
qualifies that candidate's numerical operator for this one source frame.

The stock and exporter programs produced byte-identical sorted atom-ID, type,
coordinate and charge dumps. An independent FP64 sparse-direct calculation
provides a higher-accuracy numerical reference on the captured operator.

This is a data-validity result. It demonstrates no optimization speedup, new
algorithm, chemical-model accuracy, equilibrated trajectory or publishable
systems contribution by itself.

## What ran

- Host: the user-supplied ubuntu@13.48.56.68, verified as ip-172-31-47-234.
- Existing preserved stock/exporter binaries matched the prior SHA-256 records;
  source HEAD and selected QEq/overlay files also matched. No rebuild was needed.
- Pinned LAMMPS source: c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf.
- Inputs: the pinned official water example, 1,000 O and 2,000 H atoms in a
  periodic cube of side 31.0430456 angstrom.
- Both inputs retain native QEq tolerance 1e-6 and maxiter 400. Both replace
  run 20 with run 0 and add the same full-precision sorted dump. The fix style
  and corresponding preserved binary distinguish the two arms.
- Exactly one stock run and one exporter run, each exit 0, no retries and no
  integrated MD steps. No Cerebras compiler, simulator or physical hardware ran.
- All remote writes are in /home/ubuntu/qeq-water3000-source-20260909-v1.
  Readback verified all 28 evidence files against their launch manifest.
- Sparse validation and independent reference solves ran locally after retrieval.

## Numerical evidence

| Check | Result |
| --- | ---: |
| Source-frame gates | 38 / 38 passed |
| Validator focused tests | 34 passed |
| Independent real-frame negative controls | All 8 rejected at their intended check |
| Source half-matrix records | 628,433 |
| Canonical CSR nonzeros, including diagonal | 1,259,866 |
| Repeated tag-pair / self-image records in this frame | 0 / 0 |
| Stock/exporter captured charge and coordinate differences | Exactly zero |
| Candidate matrix pattern | Exact match |
| Candidate/source maximum matrix-entry difference | 3.1974e-14 |
| Source charge algebra maximum error | 1.1102e-16 e |
| Source absolute total charge | 8.0436e-14 e |
| Source weighted relative residual, s / raw t | 7.4032e-7 / 8.6811e-7 |
| Source ordinary relative residual, s / raw t | 3.1589e-6 / 3.7183e-6 |
| Source matrix products, s / t, including initial residual | 39 / 31 |
| Source CG solution updates, s / t | 38 / 30 |
| Direct-reference ordinary relative residual, s / raw t | 2.5575e-15 / 8.7333e-16 |
| Separate augmented-KKT ordinary relative residual | 2.3504e-15 |
| Auxiliary/direct-KKT reference charge cross-check | 5.3291e-15 e |
| Source vs direct-reference charge maximum / RMS difference | 1.0184e-5 / 1.9563e-6 e |

The source stopping norm is sqrt(sum(r_i^2 / eta_i)) / norm(b). The ordinary
relative residual is different. The two source results pass the prospectively
specified weighted-residual limit of 1.05e-6; this does not make their charge
vectors an exact reference. Raw LAMMPS solves Ht=-1 and forms q=s-u*t. The
normalized Ht=+1 convention therefore negates raw t and uses lambda=-u.

The separate augmented system uses [H,1;1^T,0][q,lambda]=[-chi,0]. Its solution
agrees with charges reconstructed from direct solves of the two auxiliary
systems. Small backward residuals alone do not certify forward error without
conditioning information. No positive-definiteness certificate was produced.

## Remaining limits and warnings

Both LAMMPS logs contain the same force-field compatibility warning:
`Changed valency_val to valency_boc for X`. The pinned force field contains X,
while this example maps only O and H. The warning is preserved and was checked
against the pinned parser; it is not a QEq convergence-cap warning.

The input initializes velocities at 300 K. It does not establish equilibration.
The setup pressure is an instantaneous value. The run-0 timing table contains
no integrated work and must not be used for profiling or speedup comparisons.

The data are from one water starting configuration and one pinned serial source
version. This result does not establish trajectory transfer, MPI equivalence,
force/energy accuracy or cross-workload generalization. Payloads remain local
pending redistribution review.

## Next bounded step

Complete the per-PE memory feasibility for the exact sparse workload, including
code, matrix values/indices, route metadata, vectors, halo, block factors and
scratch. Compare the same feasible rows-per-PE budget across methods. The
six-row proposal remains unqualified until all of these fit together.

Then compare competent standard partitions/local blocks, and obtain held-out
source-generated frames with causal initialization before selecting a new
method. The existing strength-based control remains a required baseline.
No optimization or 48-hour campaign was launched here.

The remote source work for this step is complete. The immediate memory analysis
can run locally, so this task does not currently require the VM to remain on.

## Reproduction and evidence

- PLAN.md and prepared/protocol.json: scope and prospective settings.
- build-inventory-capture.json: source and executable identities.
- launch-capture.json and retrieved/run-result.json: process results.
- retrieval-verification.json: verified transfer manifest.
- validation-v1/validation.json: sparse source qualification and input/output hashes.
- reference-audit-v1/reference-audit.json: independent numerical reference.
- SPARSE_VALIDATION_PROTOCOL.md and test_sparse_validation.py: parser/helper tests.
- mutation-audit-v1/mutation-audit.json: unchanged real-frame baseline passed;
  corrupted charges, predictors, solution, cap, fix ID, coefficients, pattern
  and RHS sign were rejected. This is a finite test set, not an exhaustive proof.
- RETRIEVED_SOURCE_REVIEW.md: independent log/source caveat review.

Scripts refuse existing output namespaces. Reproducing the source pair requires
a newly named namespace and corresponding explicit script configuration; do not
rerun the original launcher into this preserved namespace.
