# CPU-only block/preconditioner feasibility pilot

Date: 2026-09-09. Status: completed, with an independent block-action recheck. About 13 seconds of measured script execution in total; no SSH, compiler, SDK simulation, or hardware execution.

## Scope and validity

Input is the 3,000-atom water **reconstruction candidate** from `workload_pilot/water3000_reconstruction_v1`. It is not an exact LAMMPS trajectory export or a chemically validated dataset. Matrix SHA-256: `12b1c99034b8e9a6129cb8883f0bcc491c13878320d6df505b3aea21ff5d35bc`. The numerical tests use host FP64. Positive diagonal/block spectra and successful Cholesky verify the local preconditioners' SPD property; they do not certify the full matrix's global SPD property.

Ownership is held at 12 rows per logical owner (250 owners) while Jacobi or exact block-Jacobi subblocks of 3, 6, and 12 rows are varied. Thus the preconditioner-size sweep does not change ownership or owner count within an ordering. Alternative structural accounting at 6 rows per owner (500 owners) is also supplied for block sizes up to 6. Neither allocation has been compiled or proven to fit on device.

Both RHS start at zero and are solved separately using SciPy CG. Every solve must return success and satisfy an independently recomputed relative true residual at or below `5e-6`. Iteration counts below are individual RHS counts; neither simultaneous dual-RHS execution nor a combined device stopping schedule is measured.

## Main observation

| Ordering | Preconditioner block size | Iterations: -chi | Iterations: ones |
|---|---:|---:|---:|
| Input identity | 1 (Jacobi) | 37 | 29 |
| Input identity | 3 | 32 | 24 |
| Input identity | 6 | 31 | 24 |
| Input identity | 12 | 31 | 24 |
| Atom-coordinate Morton | 1 (Jacobi) | 37 | 29 |
| Atom-coordinate Morton | 3 | 40 | 28 |
| Atom-coordinate Morton | 6 | 37 | 27 |
| Atom-coordinate Morton | 12 | 34 | 26 |

At 12 rows per owner, Morton ordering reduces aggregate unique remote inputs per complete vector exchange from 389,402 to 214,281 (44.97%). At 6 rows per owner, the reduction is 484,112 to 344,507 (28.84%). These counts do not include routing distance, contention, headers, packing, or scheduling and are not communication-cycle estimates.

The same ordering makes the tested small block preconditioners less effective numerically. In particular, Morton block-3 requires more iterations than Jacobi for the -chi RHS. Identity block-12 provides no iteration advantage over identity block-6 at this tolerance. The candidate therefore contains a real numerical/locality tradeoff; there is no basis yet to select the fastest device policy.

This is supporting feasibility evidence for a convergence-aware cost model, not a new algorithm or a publishable result. A simple geometry-preserving grouping might remove the observed conflict; stronger partitioners and preconditioners have not been tested.

## Independent check and tighter tolerance

`independent_check.py` recomputes Morton keys using scalar bit interleaving and applies each block inverse through Cholesky solves, independently of the main pilot's cached dense inverse. It reproduces all checked `5e-6` iteration counts. Both methods use SciPy CG, so this is not a fully independent Krylov implementation.

At `1e-8`, identity block-3 uses (47, 39) iterations; identity block-6 uses (48, 41). Jacobi uses (58, 50). Morton block-3 uses (60, 48), block-6 (55, 45), and block-12 (51, 43). Thus increasing block size is not universally beneficial even within the identity ordering. All reported true residual checks pass.

## Memory limits

The estimates include FP32 matrix values, u16 global column indices, u32 row pointers, two-RHS remote halo values, and FP32 Cholesky-factor entries. They exclude code, routing/runtime state, local solver vectors, alignment, and additional scratch.

| Ordering and owner size | Block size | Maximum structural bytes/owner | Remaining from 48 KiB |
|---|---:|---:|---:|
| Identity, 12 rows | 6 | 48,134 | 1,018 |
| Morton, 12 rows | 6 | 40,116 | 9,036 |
| Identity, 6 rows | 6 | 28,082 | 21,070 |
| Morton, 6 rows | 6 | 23,892 | 25,260 |

Twelve-row ownership is incompatible with roughly 20 KB of unchanged solver code plus these retained buffers. Six-row ownership is a plausible range to investigate, but still lacks a device fit certificate. Streaming the halo instead of storing it could change the bound and must be evaluated as a different implementation.

## Molecule grouping was rejected

Sequential IDs and repeating OHH types did not authenticate molecular ownership: some consecutive triplets had distant hydrogen atoms. A separate periodic nearest-oxygen test also failed the requested strict grouping conditions: some oxygens had one or three assigned nearest hydrogens, and the minimum second-nearest O-H distance was 1.219 Angstrom. No molecule-preserving ordering was forced. These checks do not imply that the atomic configuration itself is invalid; they only reject the proposed unambiguous three-atom grouping inference.

## Files

- `run_block_pilot.py` and `results_v1.json`: main eight-configuration sweep.
- `run_group_control.py` and `inferred_group_results_v1.json`: rejected group-inference control, with no numerical runs under that label.
- `independent_check.py` and `independent_check_v1.json`: independent preconditioner-action check and selected tighter-tolerance solves.

Each numerical output records input/source hashes, actual true residuals, and host timings. Host timings must not be used as WSE speedups.
