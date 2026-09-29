# QEq tolerance: comparator scope

Checked against primary LAMMPS documentation and source on 23 September 2026. This is a reference note; no experiment or threshold was changed.

The LAMMPS QEq documentation uses 1e-6 in examples and describes it as a usual choice for point, shielded and Slater variants. For CTIP, it explicitly recommends checking tolerance together with timestep and energy conservation. This supports studying small solver tolerances, but does not establish a physical need for our exact endpoint gates. [LAMMPS QEq documentation](https://docs.lammps.org/fix_qeq.html).

The inspected development implementation solves two auxiliary systems, then combines their solutions to enforce neutrality. Its CG stopping quantity is sqrt(r-transpose-M-inverse-r)/norm(b). It also extrapolates the two initial guesses from prior solutions. These differ from our direct projected residual gate and cold-start control. The same numerical tolerance therefore does not imply the same acceptance test, trajectory or work. [LAMMPS source, CG and initialization](https://github.com/lammps/lammps/blob/develop/src/REAXFF/fix_qeq_reaxff.cpp#L606-L762).

For our comparisons, preserve the prospectively fixed independent residual, maximum-charge and scaled-neutrality gates. Describe them as the experiment's algebraic accuracy requirements. Claims about force accuracy, energy conservation or trajectory quality require separate evidence. Warm-started auxiliary solves remain an important production comparator. The mutable development link above is contextual reference, not a pinned source for a measured benchmark.
