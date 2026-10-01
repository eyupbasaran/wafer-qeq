# E1: application need for the existing represented-FP32 gate

Decision recorded on 2 October 2026 Istanbul. The existing gate has **not passed
E1**. This is a scoped negative result, not proof that no suitable consumer
exists. E2 and the proposed new full solver campaign are not admitted.

## What the reviewed consumers establish

- Our preserved `lattice_solver_integration_20261001_v1/campaign.py` saves the
  returned `q` in trace evidence and in that policy's last-four history. Its
  loader receives a frozen frame and `n`, not returned charges.
  `io_contract.py` supplies fixed H/chi. This is not a coupled MD consumer.
- The reviewed LAMMPS QEq/ReaxFF implementation uses double-precision charge
  assembly and a relative CG residual test. Its initial group-charge warning
  uses `QSUMSMALL = 0.00001`, not our represented-FP32 scaled-neutrality gate.
- PACMAN-charge is a real charge-output consumer: the reviewed path distributes
  excess charge by subtracting the mean, rounds to decimal output digits and
  writes CIF charges. That is a different output contract, not evidence that
  our exact FP32 predicate is required.
- CONP/ME has a concrete downstream branch: the reviewed
  `POST2ND_localGA_neutrality` returns without the correction when
  `fabs(qsum_totalGA) < 5e-14`; otherwise it modifies electrode charges and
  potential-related state. Its arithmetic and threshold are double precision
  and absolute, not our FP32 relative contract. No wrong decision, physical
  consequence or cost advantage has been demonstrated there.
- The reviewed CHARMM CHEQ documentation describes charge-conserving groups and
  charge-force normalization. Documentation alone does not establish the
  particular exact decision contract used in our experiment.

The necessary missing observation is an independently specified consumer of
the existing FP32 gate for which a differing decision has a meaningful
consequence. Exact arithmetic and synthetic boundary examples alone do not
supply that observation.

## Separate, explicitly authorized lead

After the scoped E1 result, the user approved a **separate, at-most-two-hour,
local-only CONP/ME feasibility investigation**. This does not pass E1, change
the old threshold, or authorize VM/MD work. Its protocol and any findings live
under `conp_neutrality_feasibility_20261002_v1/`. Existing FP32 evidence remains
unchanged. A potential CONP finding must distinguish represented-double
summation effects from solver/model error and from a documented need for an
exact mathematical threshold.

## Reviewed primary sources and scope

- LAMMPS documentation: https://docs.lammps.org/fix_qeq_reaxff.html
- LAMMPS pinned implementation:
  https://github.com/lammps/lammps/blob/c4fe7a5bcf91f6b1ee634b1f79c55d671fa0badf/src/REAXFF/fix_qeq_reaxff.cpp
  (`QSUMSMALL`, CG condition, `calculate_Q`; not every accelerated variant).
- PACMAN-charge pinned implementation:
  https://github.com/Chung-Research-Group/PACMAN-charge/blob/509e4069fe4aeb7a818a1d25fe0f535b9c3f9b8d/package/PACMANCharge/pmcharge.py
  (charge neutralization, rounding and CIF-writing paths).
- CONP/ME pinned implementation:
  https://github.com/kylincaster/LAMMPS_conp-ME/blob/551b0a9c96a9fbd529795da3b2c82b4c7cbe103a/src_mod/fix_conp_ME.cpp
  (`POST2ND_charge` and `POST2ND_localGA_neutrality`; not a production execution).
- CHARMM CHEQ documentation: https://www.charmm-gui.org/charmmdoc/cheq.html
  (NORM/extended-Lagrangian description; not a source implementation audit).

The existing mathematical checks, restoration evidence and engineering results
are retained. This note does not claim a publication-quality contribution or
complete the research goal.
