# Size and history dependent false convergence in constant potential charges

This checkpoint establishes a reproducible stopping-contract defect in the
**OpenMM 8.6.1 Reference platform**, an isolated native repair, and a static
charge-response consequence. It does not establish a faster solver, production
MD harm, cross-platform prevalence, or publication readiness. The generic PCG,
residual and consistency-test ideas are established methods.

The strongest result is not a comparison with our own chosen FP32 gate.
Unmodified current-library calls can return charges that cannot satisfy the
library's documented RMS potential-gradient tolerance. Some witnesses are
provable without an electrostatic oracle. This supplies a concrete external
contract that the older exact-FP32 research direction had not established.

## Start here

The [small reproducer](evidence/openmm_contract_artifact_20261002_v1/README.md)
runs three static official-OpenMM Reference cases without compilation, NumPy,
plugin loading or MD. Its [same-host qualification](evidence/openmm_contract_artifact_20261002_v1/QUALIFICATION.json)
passes ten unit tests and three native cases. The separate [mechanism derivation](evidence/openmm_contract_artifact_20261002_v1/THEORY.md)
explains the size law and one-sided exact witnesses. The [static response report](evidence/openmm_contract_artifact_20261002_v1/RESPONSE_RESULT.md)
contains the consequence, negative controls and readback qualifications.

For a critical review, use [CLAIM_DECISION.md](CLAIM_DECISION.md). Do not infer
scientific validity from the archive or hash counts below.

## The causal mechanism

Pinned source: `b399af4725573963b46d6c1083fdcf7a37615857`. The official wheel and
our original native Reference build were separately compared before interpreting
the repair. The [API](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/openmmapi/include/openmm/ConstantPotentialForce.h)
defines a projected RMS electrode potential-error tolerance. The
[Reference implementation](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp)
also has a secondary successful exit when the image of the search direction
is small, even if the current gradient did not pass that tolerance.

For identical electrode diagonal terms, its normalized preconditioner is
`I/N`. For an ideal planar neutral mode with curvature `lambda`, the erroneous
cold exit is predicted when `tau < |u| <= N*tau/lambda`. The normalization
should not change exact PCG iterates, but changes this direction-based exit.
Warm starts replace `u` by the remaining potential residual, allowing retention
of old charges around a nonzero operating bias. These are implementation-specific
deductions from standard mathematics, not new general theorems.

The [isolated patch](evidence/openmm_reference_repair_20261002_v1/guarded-exit.patch)
removes that successful exit, preserves the actual gradient checks, and treats
degenerate/nonfinite directions as unsuccessful. It is an experimental causal
repair, not a universally qualified production patch. No upstream issue or PR
has been submitted.

## Evidence ladder

| Study | Complete scope | Supported finding |
|---|---|---|
| Two-particle stress discovery | 96 official contexts: 32 Matrix, 32 CG, 32 PCG | 13 exact zero-charge failures among the 64 iterative arms; deliberately overlapping Gaussian stress modes |
| Original build and isolated repair | 132 matched original/repaired cases | Original qualified against official wheel; 13 failures corrected, 119 other endpoint numeric words unchanged, including 36 strong modern controls |
| Planar size test | 132 native contexts, three ideal geometries, five sizes | Three non-overlap default-tolerance false zeros in original PCG; repair removes them; all 60 original zero/nonzero outcomes follow the source-based prediction |
| Official planar replication | 54 official Reference contexts, three geometries, two width factors | Six false zeros, including unequal Gaussian widths; all 27 homogeneous cases agree with native original build |
| Static retained-history response | 36 sequences, 324 endpoints, 180 contexts | 15 full direct-model violations, all original warm PCG; cold PCG, repaired PCG and CG controls pass that separate model check |
| Portable exact artifact | Ten unit tests and three official native cases | Small all-zero witness works on this host without compilation; arbitrary nonzero correctness is intentionally not certified |

These are nested/exposed deterministic fixtures, not independent chemical
samples or statistical failure rates. The width variation and size expansion
are controlled verification tests, not new material families. All execution
used the Reference platform and zero integrator steps.

Detailed preserved results: [discovery](evidence/openmm_cg_exit_probe_20261002_v1),
[build qualification](evidence/openmm_reference_repair_20261002_v1/ORIGINAL_QUALIFICATION.json),
[repair](evidence/openmm_reference_repair_20261002_v1/RESULTS.json),
[planar test](evidence/openmm_planar_scaling_20261002_v1),
[official replication](evidence/openmm_official_reference_20261002_v2/RESULTS.json),
[initial response analysis](evidence/openmm_static_response_20261002_v1/RESULTS.json),
and [full-vector readback](evidence/openmm_full_lattice_oracle_20261002_v1/RESULTS.json).

## Static response at an ordinary bias

At 32,768 electrode particles and opposite plate potentials around minus/plus
1 V, the original warm PCG response to small potential increments alternates
between zero and about twice the correct charge response. For the larger step,
the full plate-to-plate increment is 16.5828 microvolts. All eight normalized
secants fall outside the 0.25 error envelope allowed by two tolerance-valid
endpoints. Smaller probes require a wider envelope and are not used to inflate
the derivative claim.

Twenty word-identical charge pairs lie more than 1% beyond the two-tolerance
target-separation boundary. They occur in only two sequences and overlap.
For each pair, the same charges at sufficiently different targets cannot both
satisfy the RMS contract; this is an operator-free contradiction. It proves
at least one false acceptance per pair, not twenty independent defects.

The maximum mean-mode charge error is only about `3.46e-7 e` per electrode
particle (`8.30e-6` relative at 1 V). Thus a large relative static derivative
error is demonstrated, but large absolute physical damage is not. There is
no solvent response, thermodynamic capacitance, long-time trajectory or
macroscopic hysteresis result here.

## Independent readback and retained failures

Ten response sequences did not meet the initial strict within-plane uniformity
prerequisite. That failure remains in the original analysis. A separately
registered full-vector block-circulant direct-Ewald operator then evaluated
all 324 saved charges, including nonuniform components, without rerunning the
solver. Two cutoffs and a separate small explicit phase-sum qualification pass.

The resulting 309 passes and 15 violations concern the direct-Ewald model,
not an interval-certified native PME gradient. A `2.19e-7` relative curvature
difference contributes about `0.2111*tau` at 1 V. Exact zero and identical-charge
witnesses do not have that model limitation. All repaired endpoints pass the
full direct model, with maximum `0.81014*tau`; CG's maximum is `0.79512*tau`.

Initial driver compilation failed due to an omitted header include; the
failed attempt and narrowly corrected driver are preserved. One planar launch
failed its label guard before any science ran; its corrected version is explicit.
An attempted optimized CPU plugin load was rejected by Windows Application
Control error 4551, before any CPU Context. The [terminal scope](evidence/openmm_official_platforms_20261002_v1/TERMINAL_SCOPE.json)
preserves that outcome. No policy change, alternative build of the blocked
plugin, or bypass was attempted.

## Why the platform limitation matters

OpenMM describes Reference as an implementation reference, rarely used for
production because it is slow. It also uses Reference results in cross-platform
validation. A Reference defect is therefore relevant to software correctness,
but does not by itself establish production-platform or published-science
impact. This distinction is central to the possible contribution.
[Platform purpose](https://docs.openmm.org/latest/userguide/library/01_introduction.html#platforms),
[validation documentation](https://docs.openmm.org/latest/userguide/library/07_testing_validation.html).

Existing upstream tests already cover parallel planes, parameter updates,
finite-difference forces and other validation topics. We do not claim to have
introduced those techniques. The [prior-art scope](evidence/openmm_contract_artifact_20261002_v1/PRIOR_ART_SCOPE.md)
also separates standard numerical ideas from the specific implementation result.

## Complete evidence and small readable access

The [readable manifest](READABLE_MANIFEST.json) indexes 1,120 selected files
(9,597,724 bytes). It excludes large raw charge logs, binaries, compiler caches
and source trees. This Git subset is **not all raw evidence**.

The [complete private Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/openmm-stopping-contract-20261002-v1)
contains a content-addressed ZIP for every regular file in the eight completed
study directories: 13,731 logical files, 1,355,492,410 original bytes, 7,660 unique
payloads. All unique payloads were decompressed and SHA-256 checked locally.
The ZIP is 237,090,177 bytes with SHA-256
`0185bee5584bd6ac5d85a2b7b47cc9774a5f6b96fa9bee2a878cf40e3d7bbb20`.
The [archive receipt](ARCHIVE_RECEIPT.json) defines the exact scope. Remote
publication is established only by its separate publication receipt.

The original official wheel and compiler toolchain are dependencies preserved
in the [prior complete native-static Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1),
whose archive SHA-256 is
`cd847a4698e0de901a7d1c51c097bafe0dea8fa22d3b688a9f739426df5601be`.
Use each Release's `restore.py` with its manifest and ZIP. Windows and the
installed Python runtime are not bundled. Same-host byte verification is not
fresh-machine execution or independent external reproduction.

## Decision

This is a stronger research lead than the earlier self-defined FP32 acceptance
or unsuccessful speedup directions: it has an external API contract, a
counterexample, a causal source intervention and a measured state-history
consequence. It is ready for a focused technical review and regression artifact.
A publishable software-verification case study is a **candidate**, not a
guaranteed outcome. External reproduction, maintained-platform scope, literature
positioning and upstream review remain decisive gaps. Earlier QEq speed claims
are not revived by this finding; all old branches and failed studies remain.
