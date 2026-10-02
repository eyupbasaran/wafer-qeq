# Comparing the two strongest contract failures

The current OpenMM result is not the project's only concrete implementation finding. An earlier compiled legacy CONP/ME study also demonstrated missing bonded-force contributions during static setup, with a causally isolated repair. That result should be considered when judging the research contribution, without relabeling it as a current LAMMPS defect or a production trajectory result.

This is a synthesis of existing evidence, not a new experiment. Neither result proves that the overall project is publication ready. The narrower OpenMM manuscript remains an unchanged review draft; the alternative two-case framing below is a proposal for critical evaluation, not a substituted success criterion.

## Evidence comparison

| Question | Current OpenMM stopping case | Legacy CONP/ME force assembly case |
| --- | --- | --- |
| Tested implementation | Official OpenMM 8.6.1 Reference wheel, plus isolated source builds | CONP/ME commit `551b0a9c96a9fbd529795da3b2c82b4c7cbe103a`, integrated with LAMMPS `stable_29Sep2021_update3`, commit `6fd8b2b1772cd1f9cb0addd956df03401d35d193` |
| Contract under test | A successful charge solve meets the requested projected potential-gradient RMS tolerance | Static returned forces include the bonded components of the active force field |
| Direct finding | 44 violations in 504 native-PME response endpoints; separate exact cold-zero witnesses | Original minimal forces equal the nonbonded-only reference and omit a bonded component as large as 105.91671258547832 kcal/mol/angstrom |
| Mechanism | Secondary success from a small search-direction image instead of the current residual | Setup clears previously assembled forces, then restores pair/electrostatic terms without the molecular bonded terms |
| Causal isolation | Guarded secondary-exit intervention and native/static qualification, with finite safety limits | One source file changed to restore bonded computations; charges, positions and electrostatic-energy words unchanged |
| Strongest check independent of the compared force output | Exact restricted charge-vector witnesses | Separately written five-point derivative of the harmonic bonded energy, discrepancy below 1.63e-9 kcal/mol/angstrom |
| Scope limitation | One host, Reference, small absolute charge effects, failed disordered warm extension and one failed replay gate | Older plugin and compatibility integration, serial `run 0`, no MD/SHAKE or current LAMMPS ELECTRODE attribution |

The two cohorts must not be pooled. Seven legacy native calls are not seven distinct application systems, and 504 OpenMM endpoints are not 504 independent chemical samples. The large static force component is an observable output error in a deliberately deformed bonded test molecule; it is not measured thermodynamic damage or long-time trajectory divergence.

## What the legacy force study actually established

The preregistered minimal fixture has 32 electrode particles and a three-site bonded neutral molecule, for 35 atoms in total. It deliberately places the molecule away from its harmonic bond/angle equilibrium. The unchanged native charge gate is 1e-8. Original and force-repaired inverse-solver runs preserve every charge, coordinate and electrostatic-energy word. Repaired minimal forces match the full fixed-charge reference exactly; original minimal forces match the zero-bond/angle-stiffness component reference exactly. Analytic bonded recomposition and separate energy finite differences explain the omitted component.

The repaired build also matches qualified full references in the supplied slit and nanochannel cells with maximum scaled force discrepancies of about 3.89e-15 and 8.17e-14. A no-bonds control is word-identical. All seven registered native calls returned successfully and the preserved release audit passes within this scope. The patch includes calls for bond, angle, dihedral and improper force objects, but the data qualify bond/angle behavior; they do not demonstrate dihedral or improper coverage.

The original baseline includes explicitly preserved compiler/API compatibility work and serial integration. It must not be described as an unmodified released LAMMPS executable. The plugin is a separate older CONP/ME project, not the current LAMMPS ELECTRODE package. The original PCG initialization defect was not repaired in this force-only study. These distinctions are reasons to keep this as a separate case, not reasons to omit the finding.

## Possible research framing

One coherent question is whether apparently successful electronic substeps preserve the contracts of the complete constant-potential calculation. The two cases then probe different layers: a successful charge return can violate its own residual contract, while preserved correct charge/electrostatic output can coexist with incorrectly assembled molecular forces. The second case supplies a concrete static output consequence missing from an account limited to small OpenMM charge errors.

This framing would be a **two-case verification study**, not a new solver or a generic bug-finding theorem. Its value would depend on whether the witnesses, source explanations and repair tests offer reusable insight beyond ordinary implementation debugging. Metamorphic tests, exact residual reasoning, force decomposition and energy finite differences are all established. Combining two bugs does not automatically create a novel methodology.

There is also a cost: mixing a current official library with a legacy compatibility build can weaken focus and portability. My provisional preference is to keep the current OpenMM case as the main concise report and provide the legacy force case as a separately auditable companion. An external reviewer could instead prefer the cross-layer study, but should justify the unifying contribution and assess the legacy-build limitation explicitly. No second full manuscript or new campaign has been launched just to increase the case count.

## Additional question for Pro

After reading the main compact packet, compare two possible papers: a narrow maintained-library stopping-contract case study, and a two-case constant-potential verification study including this force-assembly result. Does the second provide a coherent and sufficiently new contribution, or merely bundle unrelated defects? Which single independent check would discriminate the two choices? Do not treat the 105.9 kcal/mol/angstrom static fixture error as demonstrated MD or production damage, and do not attribute it to present-day LAMMPS ELECTRODE.

## Primary saved evidence

The byte-bound source paths and identities are in `EVIDENCE.json`. The existing private repository exposes the [legacy checkpoint](https://github.com/eyupbasaran/wafer-qeq/tree/main/research/2026-10-02-native-conp), including the force-repair protocol, patch, results and separate release audit. Its full sources and native outputs remain in the [complete native Release](https://github.com/eyupbasaran/wafer-qeq/releases/tag/conp-native-static-20261002-v1). The [OpenMM experimental checkpoint](https://github.com/eyupbasaran/wafer-qeq/tree/main/research/2026-10-02-openmm-disorder-and-repair) and [compact review checkpoint](https://github.com/eyupbasaran/wafer-qeq/tree/main/research/2026-10-02-openmm-review-handoff) retain the other case and all stated limitations.

No new solve, compilation, MD, external reproduction or public contact accompanies this comparison. It is not an authorization to extend the noon research window.
