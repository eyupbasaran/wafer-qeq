# Draft OpenMM Reference stopping tolerance report

This is a private draft for the project owner's review. It has not been posted, sent to maintainers or submitted as a pull request. Please review the reproduction, wording and release policy before using it externally.

## Proposed issue title

Reference ConstantPotentialForce can return zero charges above the requested CG tolerance

## Summary for maintainers

Using the unmodified official OpenMM 8.6.1 wheel on one Windows host, I can obtain a successful `ConstantPotentialForce.getCharges()` return in which every one of 20,000 electrode charges is exactly zero, despite a constrained potential-gradient RMS of eight times the requested default tolerance. The fixture uses two displaced electrode sheets, zero fixed charges, zero applied field, total charge constrained to zero, and opposing potentials of ±0.0008 kJ/mol/e. No integration step is performed.

At q = 0 with no fixed charges or field, all charge-dependent electrostatic terms vanish. For two equally sized electrodes with opposing targets, the projected gradient RMS is exactly 0.0008 kJ/mol/e. The requested tolerance is 0.0001 kJ/mol/e. This is a restricted exact witness: it does not depend on another electrostatic implementation or a charge-solution comparison. It also concerns a tiny potential difference; no production trajectory or chemical effect is claimed.

The API describes the CG tolerance in terms of RMS electrode-potential error. Under the active total-charge constraint, the source uses the gradient after removal of its common mode. [API documentation](https://docs.openmm.org/latest/api-c++/generated/ConstantPotentialForce.html).

## Reproduction package

The private review package is `openmm-disordered-zero-minimal-v1.zip`, 6,228 bytes, SHA-256 `091f9fcf01e81b12d9f7bb207d91af68beba4b4c66735e520a400762a6fdc6d2`. It uses an existing OpenMM environment and ordinary Python, not a compiler, native patch or MD trajectory. The private link will not be accessible to an outside maintainer unless the owner separately arranges access or approves a public attachment.

Run `python -B reproduce.py --output a-new-result.json`. An optional seed selects one of three frozen perturbed geometries. The script records the installed version, Reference platform, exact position hash, actual tolerance, mesh, complete charge vectors and their hashes. It explicitly disables extra plugin loading, never installs dependencies, never overwrites the output file and never steps the integrator. On the tested host it uses three fresh Contexts for one seed. A future environment that produces nonzero small-PCG charges does not, by itself, prove tolerance acceptance or establish a fix.

Observed on the three preserved seeds:

| Arm | Outcome |
| --- | --- |
| PCG at half-potential 0.0008 kJ/mol/e | Every charge exactly zero in all three cases; exact RMS/tolerance = 8 |
| CG at the same target | Nonzero charges in all three cases; not residual-certified here |
| PCG at half-potential 0.008 kJ/mol/e | Nonzero charges in all three cases; not residual-certified here |

The second Gaussian width differs from the first by one percent. Each atom is independently displaced in three coordinates from its ideal sheet location by up to 0.00864 nm. Exact planar symmetry is therefore unnecessary for this cold-zero failure. These are synthetic fixtures on one host, not three independent external reproductions.

## Source hypothesis and supporting evidence

The tested source is commit `b399af4725573963b46d6c1083fdcf7a37615857`. Its Reference solver normalizes the diagonal preconditioner and can mark convergence when `||A p||² <= N tau²`, before applying a charge update. A small image of a search direction does not imply that the current projected gradient satisfies the requested tolerance. The exact explanatory model shows why this decision can depend on arbitrary scalar direction normalization while the exact CG charge trajectory is unchanged. [Pinned solver source](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp).

Additional preserved evidence is available for review, but it is not necessary to run the smallest witness: native-PME readback of 504 distinct static response endpoints identifies 44 violations; a source-derived boundary predicts outcomes at two new sizes; and common-potential offsets expose failures in unpreconditioned CG as well. There are important negative and failed controls: the disordered 1 V retained-history identical-vector prediction failed for all three geometries, five of six charge-comparison gates failed, and one gauge replay missed its frozen correspondence gate. The complete records retain these results.

## Repair caution and questions

An isolated Reference intervention and selected static tests support the secondary exit as a causal mechanism. They are not a safe all-platform patch. The [original review discussion](https://github.com/openmm/openmm/pull/4870#issuecomment-3058939014) explains that this guard was kept to prevent rare breakdowns and NaN charges, with lower precision more susceptible. Removing it without a tested breakdown policy would discard that motivation.

Useful maintainer questions are whether an above-tolerance successful return is intended, how breakdown should be represented to callers, and what explicit residual/restart or failure policy fits the supported platforms. A finite positive small curvature is not equivalent to satisfying a residual contract. Source similarities in CPU/Common are not runtime evidence; optimized CPU was blocked on this host before a Context, and no workaround or GPU experiment was performed.

The current head was read but not executed. A saved audit found the solver body unchanged there at 05:58 UTC on 2 October 2026. The report makes no priority, security-vulnerability or production-damage claim. A human should independently run the artifact and review the numerical argument before sending this draft.
