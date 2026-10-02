# Reproducing a constant potential convergence defect

This small artifact demonstrates a one-sided stopping-contract violation in
the unmodified OpenMM 8.6.1 **Reference** implementation. It is intended for
source review and regression testing, not as a new charge solver. The broader
study preserves the original wheel, pinned source, isolated repair, all failed
attempts, and independent electrostatic checks separately.

## Run the small example

Use a Python environment in which OpenMM is already available. The script
does not install packages or download anything.

```text
python -B test_contracts.py
python -B reproduce.py --output new-result.json
```

The optional `--site PATH` argument points at an existing extracted wheel
site directory. Output must be a new file. Only the built-in Reference
platform is used; automatic plugin loading is disabled. Do not enable or
unblock a plugin to run this example.

Three fresh static contexts are evaluated: a 32-particle Matrix control,
an 8,192-particle unpreconditioned CG control, and the same 8,192-particle
PCG fixture. No integrator step, geometry minimization, GPU, CPU plugin,
compiler or NumPy is needed. The tested local runner provides a 180-second
native limit and 4 GiB memory cap; the standalone script does not install
its own OS-level resource guard.

The expected unmodified 8.6.1 PCG result is `proven_violation`. The other
two examples return `not_applicable_nonzero_charge`: the small exact
checker cannot certify arbitrary nonzero solutions. A fixed implementation
also may return that inconclusive label rather than a violation. Do not
turn an absence of a detected violation into a correctness guarantee.

## Why the zero result proves a violation

The fixture has only two Gaussian electrode planes, zero initial charges,
no fixed solution charges, no applied field, and a zero total-charge
constraint. Opposite targets are `(-u,+u)`. At exactly zero returned
charges, all quadratic electrostatic contributions have zero gradient.
The projected potential-gradient RMS is therefore exactly `abs(u)`,
regardless of the PME approximation or the Matrix solver.

Here `u=2e-4 kJ/mol/e` and `tolerance=1e-4 kJ/mol/e`. Returning all-zero
charges violates the documented tolerance by a factor of two. The checker
compares exact rational squares of the represented binary floating-point
inputs; it needs no square root and no electrostatic oracle.

The planes have lateral spacing 0.288 nm, separation 0.288 nm, and Gaussian
width 0.08 nm. Unlike the earlier two-particle stress witness, this example
does not require nearly coincident Gaussian centers. It remains an ideal
vacuum electrode array at a microvolt target, not a validated material,
electrolyte or production simulation.

## A second operator free consistency check

`identical_charge_pair_witness` accepts two word-identical full charge
vectors at different target potentials for the same fixed operator,
fixed charges and charge constraint. The projected residual difference
is exactly minus the projected target difference. If its RMS exceeds
twice the requested tolerance, both endpoints cannot be valid, by the
triangle inequality. The result establishes **at least one** violation;
it does not identify which endpoint is wrong.

This check is inapplicable if the charge vectors differ, the geometry or
electrostatic operator changed, or the constraints differ. Its ten unit
tests include valid boundaries, gauge shifts, nonzero/inconclusive
outputs, subnormals, and deliberate inconsistent pairs. These simple
mathematical facts and exact rational arithmetic are not claimed as new.

## Cause and repair scope

The [pinned Reference source](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/platforms/reference/src/SimTKReference/ReferenceConstantPotential.cpp)
has a secondary successful exit when the search-direction image `A*p`
is small, even though the current projected gradient has not passed the
requested threshold. A separate isolated repair retains the actual
gradient tests and rejects degenerate or nonfinite steps rather than
marking them converged. The [pinned API contract](https://github.com/openmm/openmm/blob/b399af4725573963b46d6c1083fdcf7a37615857/openmmapi/include/openmm/ConstantPotentialForce.h)
defines the tolerance in terms of RMS electrode potential error.

That repair is not silently applied by this reproducer. Reference source
builds were separately qualified against the official wheel. Similar
branches in other implementations are source observations only. The
optimized CPU DLL was blocked by Windows Application Control before any
CPU Context ran; no policy change or workaround was attempted.

## What remains unproved

This artifact does not establish production MD impact, errors in published
chemistry, optimized CPU/GPU behavior, a faster algorithm, or publication
novelty. Same-host qualification is not an external reproduction. No issue
or pull request has been sent upstream. The primary value here is a small,
inspectable counterexample and a causal implementation diagnosis.
