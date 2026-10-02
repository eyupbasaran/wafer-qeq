# Small disordered electrode false convergence reproducer

This standalone official-API example reproduces a cold-start default-tolerance violation without an exactly regular electrode lattice. Python's standard library and an existing OpenMM 8.6.1 installation are sufficient; no compiler, source tree, native derivative reader or large raw archive is needed.

Run in an existing environment:

```text
python -B test_witness.py
python -B reproduce.py --output new-cold-zero.json
```

`--seed 91357` and `--seed 271828` select the other two preserved geometries. `--site PATH` selects an already extracted wheel; the script installs nothing. Output files must be new. Automatic plugin loading is disabled and built-in Reference is explicit; do not unblock a CPU/GPU plugin to run this example. The standalone script has no operating-system timeout or memory guard. Our local qualification supplies a 180-second per-process and 4 GiB job limit; those are not general host performance guarantees.

The script constructs 20,000 Gaussian electrode particles, jitters each position coordinate by up to 3% of the spacing with a fixed seed, and requires the represented geometry to match its saved hash before running. Each invocation performs three cold charge calls in three fresh Contexts: PCG and CG at a half-potential of 0.0008 kJ/mol/e, then PCG at 0.008. All use the unchanged default tolerance 0.0001 kJ/mol/e and zero total charge. No fixed charges or external field are present. The integrator is never stepped.

The expected small-PCG result for the tested 8.6.1 Reference wheel is `proven_violation`: every returned charge equals zero. At q=0 the quadratic interaction gradient vanishes, so the projected residual is minus the target potential and its RMS is exactly eight tolerances. The proof does not depend on a second electrostatic implementation. The two nonzero controls are expected to be `not_applicable_nonzero_charge`; that does **not** certify their residual accuracy. The complete vectors, hashes, geometry identity, units, version and decisions are saved in the output JSON.

The earlier prospective 1 V retained-history test on these geometries did not reproduce its identical-vector witness and failed five of six charge-comparison gates. This cold-start study was registered after that negative result. It uses the same exposed geometries and a much smaller absolute bias, about 8.29 microvolts per plate. It is not a held-out rescue of the failed prediction, a chemistry result, a universal fix or an optimized-platform observation. A fixed future implementation need not return the expected bad result; a missing witness is not by itself a general correctness certificate.

Reference sources: [documented tolerance](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/openmmapi/include/openmm/ConstantPotentialForce.h), [tested Reference solver](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp). Same-host artifact qualification, when present, is distinct from external reproduction.
