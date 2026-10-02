# Native constant-potential verification checkpoint

Snapshot: 2 October 2026, approximately 03:20 UTC. This is an additive
research checkpoint, not a paper submission or a claim of publication readiness.
The separately authorized local research window ends at 09:00 UTC / 12:00
Europe/Istanbul. No VM, dynamic MD, resource purchase, or physical WSE run is
part of this checkpoint.

## Main finding

There is now native evidence for implementation defects, not merely a
floating-point summation hypothesis. The strongest completed causal result is
a missing bonded-force contribution in the pinned older CONP/ME plugin's
static `run 0` setup. A separate new result in unmodified OpenMM 8.6.1
demonstrates a false-success CG exit on explicitly synthetic overlapping
Gaussian electrodes. Neither result establishes production trajectory error,
a new numerical algorithm, or a generally faster charge solver.

The defensible research direction is a **contract-based verification study of
constant-potential solvers**, using physical symmetries, equivalent
preconditioner scaling, exact endpoint witnesses, force decomposition and
independent electrostatics. These testing ideas are established prior art;
their combination, generality and scientific usefulness still need a convincing
contribution argument. Counting more runs is not a substitute for that argument.

## Results and limits

| Study | Observed result | What it does not establish |
|---|---|---|
| Native CONP/ME post-neutrality epsilon mutation | Compiled/extracted and independent arithmetic evidence confirms the source-level ordering issue; an all-charge epsilon shift is bounded and tiny | Unbounded drift or material chemistry error |
| Legacy `REL_B` PCG state | The source uses an uninitialized `qtmp`; native charged cases remain finite, while the one-expression repair fails the unchanged endpoint gate | The extracted dense-operator NaNs are not a claim about native charged LAMMPS, and the one-line repair is not a complete solver fix |
| Preconditioner-scale test | Across 20 original stopping-policy arms, 8 fail the unchanged native endpoint check; all 20 raw-residual RMS counterparts pass. Shared initial trajectories are qualified | Raw RMS is a known control, not a novel method. Physical force differences from early stopping are small |
| Two held-out upstream static cells | Fresh fixed-charge PPPM readback confirms all 20 scale-policy endpoint verdicts and rejects deliberate charge mutants | Readback shares the PPPM family; it is not wholly independent electrostatics |
| Missing bonded forces in `run 0` | Original forces equal the nonbonded component. A narrowly scoped setup repair restores full bond/angle forces on a minimal witness and both supplied cells, preserving every charge and electrostatic-energy word | No dynamic MD, SHAKE, dihedral/improper coverage, or attribution to current LAMMPS ELECTRODE |
| Modern accurate control | 36 OpenMM 8.6.1 Reference contexts pass the fixed controls and a separately refined independent direct-Ewald oracle | One geometry with two charge variants is not 36 independent physical systems; matrix/CG and gauge invariance are established controls |
| Native CONP gauge tests | 48 attempts agree with exact gate replay; all constrained endpoints are gauge invariant, while the unconstrained control changes as expected | This is a negative result: no new gauge defect was found |
| Modern CG secondary exit | In 96 unmodified OpenMM contexts, CG has 6 and PCG 7 exact zero-charge false-success witnesses, with RMS residual 2–100 times the requested tolerance | Overlapping Gaussian stress geometry and microvolt-or-smaller targets; no production materiality or native repair qualification yet |

## Best causal result: static force assembly

The pinned legacy `FixConpGA::setup()` clears the forces assembled by the
ordinary Verlet setup, then recomputes the pair/electrostatic terms without
restoring the molecular bonded terms. The isolated patch restores those terms
in a separate source copy. It does not alter charges, tolerance, electrostatics
or the endpoint gate.

Seven preregistered runs pass. On the minimal deformed three-site molecule,
the original endpoint omits a force component as large as
105.91671258547832 kcal/mol/angstrom; the repaired and full fixed-charge
reference forces agree exactly. A separately written five-point derivative
of the bonded energy agrees within 1.63e-9 kcal/mol/angstrom. The two supplied
cells agree with their qualified full references to scaled errors below 8.2e-14.
The nonbonded-only control is word-identical. These are static setup results,
not a measurement of trajectories or thermodynamics.

Read the [repair protocol](evidence/conp_setup_force_repair_20261002_v1/protocol.json),
[results](evidence/conp_setup_force_repair_20261002_v1/RESULTS.json), and
[independent release audit](evidence/conp_setup_force_repair_20261002_v1/RELEASE_AUDIT.json).

## Current OpenMM stopping-contract witness

Two electrode particles carry Gaussian widths of 0.1 nm, opposite targets
`(-u,+u)`, zero initial charges and a zero total-charge constraint. With no
other charges, fields or interactions, a returned `(0,0)` charge vector has
projected potential-gradient RMS exactly `abs(u)`. This witness is independent
of PME truncation or the direct solver.

For example, separation 0.0005 nm and `u=1e-4 kJ/mol/e` return zero charge in
both CG arms despite `tolerance=1e-6 kJ/mol/e`. The Matrix solution is about
`(-0.02165539,+0.02165539)e`. The absolute target is only about 1.04 microvolt
per electrode, and the overlap is deliberately extreme. All 32 direct/matrix
curvature comparisons pass their frozen qualification thresholds. No nonzero
endpoint in this grid is classified as a qualified tolerance violation.

The [exact pinned API](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/openmmapi/include/openmm/ConstantPotentialForce.h)
documents the RMS potential-gradient tolerance. The
[Reference implementation](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp)
has a second exit based on `A*qStep`, rather than the current projected
gradient. Causal source-build qualification and a guarded repair are underway
in a separate namespace and are **not included or claimed complete here**.

The entire [96-run probe](evidence/openmm_cg_exit_probe_20261002_v1/protocol.json),
[analysis](evidence/openmm_cg_exit_probe_20261002_v1/analyze.py),
[results](evidence/openmm_cg_exit_probe_20261002_v1/RESULTS.json), logs and inputs
are in Git. No upstream issue or pull request has been submitted.

## Negative results and retained failures

- The original neutrality epsilon effect has no demonstrated application
  significance. It is not the principal publication argument.
- The largest held-out stopping-related solution-force relative difference is
  about 1.12e-6; the unscaled rejected slit endpoint is about 4.58e-9. This does
  not show a material physical failure.
- Native `REL_B` and the extracted dense-operator reproduction behave
  differently. Both are preserved, and the negative native repair result is
  not hidden.
- The first held-out readback qualification failed because the CONP Ewald
  parameter was not printed at full precision. A distinct v2 observer closes
  that qualification; the failed v1 remains intact.
- The first direct-Ewald cutoff-pair qualification failed its unchanged
  1e-10 convergence threshold. A separate larger-cutoff v2 passes; the original
  `all_passed=false` result remains unchanged.
- The 48 gauge tests found no gauge-invariance defect.
- The original QEq/Cerebras custom full-size speedup is still unestablished;
  the accurate SDK-derived two-H control remains faster. Historical CHO105
  5.8279% cycle savings are case-specific and do not rescue the broader claim.

## Evidence access and completeness

The [complete raw Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1)
is the intended distribution point for `conp-native-static-complete-v1.zip`.
Its [local verified receipt](ARCHIVE_RECEIPT.json) records:

- 64,248 logical files, 3,579,688,527 uncompressed bytes;
- 35,121 distinct SHA-256-addressed payloads, all decompressed and hash-checked;
- 809,085,703 compressed bytes;
- SHA-256 `cd847a4698e0de901a7d1c51c097bafe0dea8fa22d3b688a9f739426df5601be`.

Every regular file in the 14 named completed study directories is included:
sources, downloaded source archives, toolchains, caches, failed builds, native
binaries, raw logs, positive/negative outcomes and validation failures. The
Windows OS and installed host Python runtime are not bundled. The subsequent
96-context exit probe is included in full directly in Git, not silently
attributed to the earlier archive. Later active studies are not part of this
checkpoint. Prior experiments remain in their original branches and Releases.

[READABLE_MANIFEST.json](READABLE_MANIFEST.json) identifies the selected
Git-browsable subset and its hashes. It is not represented as all raw evidence.
[restore.py](restore.py) verifies the content-addressed archive and optionally
restores every original relative path into a **new** directory without
overwriting files. Archive-byte verification does not establish a fresh-machine
rerun or external scientific replication. Remote upload verification is
recorded separately after publication.

## Remaining publication gates

1. Establish what is new beyond known residual norms, metamorphic testing,
   force finite differences and ordinary implementation bug fixing.
2. Complete and qualify the current-library causal repair without weakening
   acceptance, and test whether the issue extends beyond pathological overlap.
3. Demonstrate a useful, portable verification artifact with positive and
   negative controls, not merely a collection of implementation anecdotes.
4. Obtain independent or fresh-environment replication and assess realistic
   downstream significance under an explicitly justified scope.
5. Keep performance and chemistry claims separate: neither a generic speedup
   nor altered production observables is established.

The present work supports a credible software-correctness lead and reproducible
engineering findings. Whether those support a publishable methods or software
verification contribution remains an open research judgment.
