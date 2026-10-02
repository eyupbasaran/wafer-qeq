# Recovery of a unit comparison in the cold zero test

The first driver ended at 07:12:21 UTC on 2 October with return code 1. Its first worker called the charge solver once, then failed at a comparison of OpenMM's unit-bearing `getCGErrorTolerance()` return against a plain float. It serialized no charge vector; its endpoint is missing and is not treated as zero, a pass or a failure of the numerical contract. All original code and failure receipts remain in `openmm_disordered_zero_20261002_v1`.

The pinned Python wrapper constructs a Quantity in kJ/mol/e. A separate no-Context, no-solver check returned `Quantity 0.0001 kJ/(mol e) 0.0001`. Process inspection after that check found no remaining Python/native-readback/OpenMM process. The failure is known and terminal, not an uncertain launch.

This separately named recovery converts that returned Quantity to the documented units and checks its value before the charge call. It does not change the tolerance, target amplitudes, seeds, positions, widths, source library, platform or any decision gate. All nine planned groups are rerun in fresh Contexts because no valid endpoint from the first attempt was saved. The initial lost charge call remains part of the execution history, but not part of the completed nine-endpoint cohort.

The failed attempt is retained in the admission input hashes. Only one such harness recovery is admitted. No outcome-driven seed or amplitude replacement, security-policy bypass, or repeated uncertain launch is permitted.
