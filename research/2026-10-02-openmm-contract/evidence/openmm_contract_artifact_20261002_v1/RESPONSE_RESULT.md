# Static response result and independent readback

Snapshot: 2 October 2026, after the complete full-vector analysis at 04:26 UTC.
This is a numerical software-verification result, not an MD or materials study.

## The observed consequence

In the exposed ideal two-plane geometry, the unmodified Reference PCG solver
can retain the previous charge at a changed potential even when its requested
RMS error is exceeded. At 32,768 electrode particles, a nine-point up/down
static sweep around opposite potentials of minus/plus 1 V shows either zero
response throughout the smaller sweep or alternating zero and approximately
twice the correct response in the larger sweep. Cold starts, unpreconditioned
CG, and an isolated source repair are separately retained as controls.

The larger sweep has half-potential steps of eight times the default tolerance,
`tau=1e-4 kJ/mol/e`; each full plate-to-plate voltage step is approximately
16.5828 microvolts. The allowed normalized secant error from two individually
tolerance-valid endpoints is 0.25. All eight original warm-PCG secants in this
sequence lie outside that envelope. Relative derivative error alone would not
be decisive for the smaller, two-tolerance steps, whose envelope is one.

The measured absolute charge error remains small: the largest mean-mode error
against the qualified native Matrix curvature is about `3.4591e-7 e` per
electrode particle, or `8.2916e-6` relative to the 1 V charge amplitude.
This is not evidence of a large chemical effect. The quantity is an ideal
vacuum static charge susceptibility, not electrolyte differential capacitance.

## Cohort and results

The prospective cohort contains 36 nine-point sequences (324 endpoints),
three sizes, two step sizes, original PCG / repaired PCG / original CG,
and fresh versus retained charge histories. All 180 native Contexts completed;
the integrator step count remained zero. This is a single deterministic
cohort, not independent experimental replication or a speed benchmark.

| Arm | Endpoints | Direct-model residual passes | Direct-model violations |
|---|---:|---:|---:|
| Original PCG, warm | 54 | 39 | 15 |
| Original PCG, cold | 54 | 54 | 0 |
| Repaired PCG, warm and cold | 108 | 108 | 0 |
| Original CG, warm and cold | 108 | 108 | 0 |

The original warm-PCG violations comprise four endpoints at 8,192 particles
with two-tolerance steps, seven at 32,768 with two-tolerance steps, and four
at 32,768 with eight-tolerance steps. The maximum full direct-Ewald RMS is
8.2112 times tau. The corresponding maximum over every repaired endpoint is
0.81014 times tau; the maximum CG value is 0.79512 times tau.

## Why the conclusion does not depend solely on an electrostatic oracle

The exact checker verifies 29 pairs with word-identical full charge vectors
at different targets; 20 remain more than 1% beyond the two-tolerance
separation boundary. Those 20 pairs occur in two original-PCG sequences at
32,768 particles (18 pairs in the smaller sweep, two in the larger sweep).
They overlap: this is **not 20 independent experiments**. The strongest
separation is approximately eight times tau, four times the two-endpoint
radius. For each such pair, at least one claimed solution must violate the
native residual contract, regardless of the PME implementation. This proof
does not identify the faulty member by itself.

## A preserved qualification failure and its resolution

The first analysis required uniform charges within each plane before using a
scalar mode oracle. Ten of 36 sequences failed that strict prerequisite,
including some repaired and CG controls. Their original records are retained;
the condition was not loosened or retrospectively treated as passed.

A separate full-vector direct-Ewald operator then evaluated every saved charge,
with no new OpenMM call. It uses two-by-two Fourier blocks for the periodic
two-plane lattice and includes nonuniform modes. Two reciprocal truncations
agree within the registered `1e-10` relative condition for all four sizes
(including the small qualification size). A separate explicit Cartesian
phase sum agrees for two nonuniform neutral qualification vectors to about
`1.2e-15` relative. The uniform-mode curvature agrees with the earlier
independent Ewald result to `4e-15` relative and with native Matrix to
`2.19e-7` relative. All ten previously unqualified sequences are now evaluated
using their full vectors under this **separate** analysis.

This full operator is a converged direct-Ewald model, not an interval
certificate of native PME. Its small model difference produces a baseline
of about `0.2111*tau` at 1 V even for otherwise accurate native solutions.
The 309 direct-model passes and 15 violations must retain that limitation.
The exact identical-charge contradiction is the stronger native-contract
claim because it does not use that model comparison.

## Artifacts and remaining gaps

The adjacent studies preserve `response.cpp`, both original/repaired native
binaries and libraries, all 324 complete charge vectors, per-child bounds and
receipts, the original uniform-mode analysis, and the separate full-vector
oracle with its frozen protocol. The source repair removes the erroneous
small-search-direction successful exit; it does not relax the tolerance.

All measurements are Reference-platform, same-host and static. The optimized
CPU plugin did not run because Windows Application Control rejected it; no
workaround was used. Other platforms, production solvent trajectories,
long-time thermodynamics, external replication and upstream acceptance remain
unestablished. Existing OpenMM parallel-plate, parameter-update and finite-
difference tests predate this work; the test concepts and PCG mathematics are
not claimed as new. The candidate contribution is the specific failure
mechanism, its native size/history consequences, and a causally isolated repair.
