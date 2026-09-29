# Local QEq feasibility pilot, 9 September 2026

## Decision relevance

The existing CHO105 sequence supports a small feasibility check of temporal
reuse. It cannot establish a general research contribution: all 16 snapshots
come from one 105-atom system over **3.75 fs**. The most important baseline
finding is that standard candidate-generated predictors substantially reduce
CPU FP64 iteration counts. A future method must be compared with those starts,
not only a cold solver.

No SSH, simulator, physical hardware, old governed wrapper, or LAMMPS process
was invoked. Only `pilot.py` was executed, using existing local matrices. Existing
project files and data were read only, with Python bytecode disabled. This is a
research-question diagnostic, not a qualified device campaign.

## Data and validation

Source directory: `wafer-qeq/data/generated/lammps-reaxff-cho105-exact-v1`.
The manifest and both payload hashes were checked. The pilot validated unique
atom IDs, 16 consecutive frames, finite symmetric Hessians, FP64 Cholesky on
every Hessian, fixed periodic 25-Angstrom cells, and exact agreement between the
minimum-image radius-10-Angstrom graph and every exported matrix graph.

`pilot_results_v1.json` records source identities, per-frame diagnostics,
parameters, and caveats. Its SHA-256 is
`5ba6f63926b441818ae8457bf078578f242d2d300abfa5787740d08b38eef527`.
An independent Boolean-array count check, separate from the script's set-based
calculation, reproduced every frame's edge count, the union, and intersection.

## Temporal graph reuse

- Frame zero has 2,067 undirected edges; the 16-frame union has 2,074 and the
  intersection has 2,061. The sequence adds seven edges and removes six.
- The largest adjacent graph change is four edges. Minimum adjacent Jaccard
  similarity is 0.998069.
- Maximum displacement from frame zero is 0.150939 Angstrom. Maximum relative
  Frobenius change in the full Hessian is 1.962995%.
- A frame-zero 10.5-Angstrom envelope contains 2,278 edges, 10.208% more than
  frame zero. It covers all later edges, and every stored frame passes the
  ordinary half-skin displacement check for a 0.5-Angstrom skin.
- A 0.1-Angstrom skin happens to cover all later edges using only 2,106 edges,
  but its conservative displacement condition fails from frame four. It must
  not be presented as a safe online policy based on this fortunate result.

This distinguishes a causal construction using frame-zero geometry from the
existing future-aware union. The half-skin principle is established neighbor-list
practice, not a novelty claim. A useful architecture contribution would have
to establish cheap runtime coefficient updates, route reuse and invalidation,
and end-to-end amortized benefit over a strong baseline on longer workloads.
No such timing result was measured here. The certificate is for a fixed cell
and the stored frames; deformed cells and arbitrarily long unseen paths require
additional handling.

## Predictor baseline probe

Existing `waferqeq.pcg.solve_dual_pcg` was used in FP64 with Jacobi scaling,
absolute tolerance zero, maximum 1,000 updates, and residual replacement every
eight updates. A replacement restarts the affected direction. Every method
owns its own prior candidate auxiliary vectors; no LAMMPS solution seeds it.
Every final residual was independently recomputed, and charge errors were
checked against the independent full KKT solve.

| Initial state | Total dual update rounds, rtol=5e-6 | Frames 4-15 only | Total dual update rounds, rtol=1e-10 |
|---|---:|---:|---:|
| Cold | 773 | 585 | 1,713 |
| Previous candidate | 370 | 252 | 1,329 |
| Linear candidate extrapolation | 261 | 172 | 1,190 |
| Native four-history formula applied to candidates | 308 | 112 | 1,121 |

Each dual update round advances the active independent right-hand sides
together. These totals exclude additional initial/refresh/final matrix
applications; they are **iteration counts, not total SpMV counts or timings**.
The first-four versus later split is descriptive, disclosed here to show the
large startup-history effect in a very short sequence; it is not a selected
primary performance window. The native predictor uses its documented
zero-filled startup history.

At rtol=5e-6, maximum charge differences versus the KKT reference range from
2.91e-5 to 7.25e-5 elementary charge, and maximum scaled KKT errors range from
2.31e-6 to 3.38e-6. The solves satisfy the common auxiliary residual bound, but
their charge errors are not identical. A future performance comparison needs
a shared full correctness contract. Nothing here claims FP32 device parity,
production chemical accuracy, or predictor novelty.

The frozen source LAMMPS run used a different solver policy and rtol=1e-12;
its recorded counts are included for provenance only and are not a matched
performance baseline for this pilot.

## Spatial controls on frame zero

Simple recursive coordinate bisection did not outperform the existing ordering
in unique halo input copies. At three rows per partition: identity needs 1,643
copies, RCM needs 1,665, and coordinate bisection needs 1,762. RCM lowers the
worst partition's count from 84 to 72, so volume and imbalance disagree.
At seven rows per partition, counts are 859/812/935; at 15 rows they are
448/431/502. These are structural controls, not simulator timing predictions.
The simple coordinate ordering ignores periodic seam optimization. No claim
about competent graph or hypergraph partitioners follows.

## Larger workload route

Only CHO105 and the smaller CHO17 trajectory were found installed. Existing
acquisition metadata lists CHO, ZnOH, water, RDX, FeOH, and HNS candidates but
does not make them qualified local data. Prior source, redistribution, and
chemistry-applicability concerns must not be silently marked complete.

One concrete publicly inspectable benchmark route is the official LAMMPS HNS
crystal benchmark. Its input explicitly supports x/y/z replication; its base
data has 304 atoms. A 2x2x2 supercell therefore has 2,432 atoms. The crystalline
supercell must be assembled and evolved by the source engine, preserving
periodic image interactions; copying the CHO105 matrix is not a substitute.
Replicated HNS sizes would remain one chemistry root, not independent systems.
This was metadata/source inspection only; no HNS payload was saved to disk or
executed in this pilot.

Official pinned source references inspected on 9 September 2026:

- [HNS benchmark README](https://raw.githubusercontent.com/lammps/lammps/stable_22Jul2025_update4/examples/reaxff/HNS/README.txt)
- [HNS benchmark input](https://raw.githubusercontent.com/lammps/lammps/stable_22Jul2025_update4/examples/reaxff/HNS/in.reaxff.hns)
- [HNS structure header](https://raw.githubusercontent.com/lammps/lammps/stable_22Jul2025_update4/examples/reaxff/HNS/data.hns-equil)

The existing exporter targets LAMMPS commit
`c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf`, whereas these inspected benchmark
links are pinned to `stable_22Jul2025_update4`. Compatibility and exact source
selection need validation before generating a new dataset. Exporter v1 is
serial, full-group, assembled-matrix, and excludes electric fields and dual CG.

## Reproduction

`python -B research_question_20260909/workload_pilot/pilot.py` executes the
bounded analysis. It exclusively creates `pilot_results_v1.json`, so it
intentionally fails rather than overwriting an existing result. For a fresh
replication, make a separately versioned script/output destination and retain
the original. No observed result in this pilot is a conference-acceptance claim.
