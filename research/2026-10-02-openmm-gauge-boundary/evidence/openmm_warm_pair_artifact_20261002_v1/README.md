# Small nonzero-bias stopping-contract reproducer

This is a standalone public-API check, not a new charge solver. The four files
`reproduce.py`, `contracts.py`, `test_contracts.py` and `requirements.txt` are
enough with Python and OpenMM. No project source tree, compiler, repaired binary,
native residual reader, NumPy usage in this code, VM or MD trajectory is needed.
OpenMM may bring its own Python dependencies.

The package does not install anything. In an environment where OpenMM 8.6.1 is
already installed, run:

```text
python -B test_contracts.py
python -B reproduce.py --output new-n100.json
python -B reproduce.py --n 96 --output new-n96.json
```

`--site PATH` can point to an existing extracted wheel. Output paths must not
already exist. The process disables automatic plugin loading and explicitly
uses built-in Reference; do not unblock a CPU/GPU plugin to run this audit.
The standalone script has no OS-level memory or timeout guard. Our local
qualification applies a 180-second per-process limit and a 4 GiB job limit.
Runtime and memory depend on the host; the local result is not a general bound.

## What runs

Two stationary Gaussian electrode planes have 20000 particles by default
(`n=100`) or 18432 with `--n 96`. The half-bias is approximately 1 V, the total
charge is constrained to zero, and only the target potentials change between
two charge solves. Their half-potential increment is `8e-4 kJ/mol/e`, eight
times the unchanged default CG tolerance. Each invocation creates three
Contexts and performs five charge solves: warm PCG twice, warm CG twice and a
cold PCG control at the second target. The integrator is never stepped.

For the tested OpenMM 8.6.1 Reference implementation, the expected `n=100`
PCG result is `proven_inconsistent_pair`: the complete nonzero charge vectors
are word-identical despite a projected target difference of eight tolerances.
Both cannot have residual RMS within one tolerance, by the triangle inequality.
This proof needs no electrostatic oracle and does not identify which member
is invalid. The represented targets are compared with exact rational arithmetic.

The expected `n=96` PCG and both CG labels are
`not_applicable_different_charges`. They are negative witness controls, **not
certificates that those solutions pass the residual contract**. The additional
charge-agreement checks are also limited comparisons, not independent exact
electrostatics. The complete arrays, hashes, settings and labels are retained
in each JSON output. Process exit zero means the audit completed, not that
every solver output was correct.

## Scope

The source-derived boundary was registered before the two sizes were executed;
three separate process repetitions at each size matched it. This compact
package is then qualified separately on the same host, which is not external
or fresh-machine reproduction. A future fixed implementation need not retain
the failing result; a missing witness alone does not prove a general fix.

The behavior concerns tiny static increments around a nonzero bias in ideal
vacuum planes. It does not measure electrolyte capacitance, MD impact,
published-chemistry errors, optimized-platform behavior or a new PCG theorem.
The broader evidence contains a different common-potential-shift failure in
unpreconditioned CG, so disabling preconditioning is not a universal remedy.

Primary references: [pinned API contract](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/openmmapi/include/openmm/ConstantPotentialForce.h),
[pinned Reference solver](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp).
