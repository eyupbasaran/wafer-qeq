# Official CHO 105-atom export

This experiment captures the exact assembled `fix qeq/reaxff` systems from
the official CHO example at the LAMMPS commit pinned by this repository.

- `in.single` is the runtime smoke test and emits one frame at timestep 0.
- `in.trajectory` deterministically equilibrates for 100 steps with the
  upstream fix, then emits 16 production frames at timesteps 0 through 15.
- The type-to-element mapping is explicit: `1:H`, `2:C`, `3:O`.
- QEq uses the parameters exposed by `pair_style reaxff`; `param.qeq` is not
  used, avoiding a second parameter source.

The exporter is an evidence generator, not a LAMMPS performance benchmark:
its post-solve file I/O is deliberately outside the scientific timing claim.
The force field and `data.CHO` remain in the pinned LAMMPS checkout and are not
redistributed here.

Measured validation, determinism, non-perturbation, conversion hashes, and the
claim boundary are recorded in [RESULTS.md](RESULTS.md).
